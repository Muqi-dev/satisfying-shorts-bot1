import base64
import datetime
import json
import os
import sys
import time

import requests

FB_API = "https://graph.facebook.com/v26.0"
BUFFER_API = "https://api.buffer.com"
BUFFER_UPLOADS = "https://uploads.buffer.com/uploads"
VIDEO = "generated/final.mp4"
INFO = "generated/info.txt"


def env_text(name):
    return os.environ.get(name, "").strip()


def env_true(name):
    return os.environ.get(name, "").strip().lower() == "true"


def read_title():
    try:
        with open(INFO, "r", encoding="utf-8") as f:
            lines = f.read().split("\n")
        if len(lines) > 1 and lines[0].strip() == "TITLE:":
            return lines[1].strip()
    except Exception:
        pass
    return "Satisfying ASMR"


def check(response, step):
    if response.status_code >= 400:
        text = response.text[:300]
        hint = ""
        if '"code":190' in response.text:
            hint = " | HINT: Meta token kharab/expire hai, naya FB_PAGE_TOKEN banayein."
        if '"code":200' in response.text:
            hint = (
                " | HINT: Token ko is Facebook Page par video post karne ki permission nahi hai. "
                "Meta Business Settings mein System User ko yehi Page assign karein (Create content permission), "
                "token pages_manage_posts + pages_read_engagement + pages_show_list ke saath dobara banayein, "
                "aur naya token GitHub secret FB_PAGE_TOKEN mein daalein (chat mein na bhejein). "
                "FB_PAGE_ID bhi yehi Page ki numeric ID honi chahiye."
            )
        raise RuntimeError(step + " fail hua: HTTP " + str(response.status_code) + " " + text + hint)
    return response.json()


# ---------------- Facebook ----------------

def resolve_page_token(page_id, token):
    # Facebook video_reels ko Page access token chahiye hota hai. Instagram
    # user/system token se bhi chal jata hai, is liye IG theek aur FB par
    # (#200) permission error aa sakta hai. Yahan asal token se isi Page ka
    # Page token nikaal kar sirf Facebook ke liye use karte hain.
    try:
        me = requests.get(
            FB_API + "/me",
            params={"fields": "id,name", "access_token": token},
            timeout=60,
        )
        if me.status_code < 400 and str(me.json().get("id")) == str(page_id):
            print("Facebook token pehle se isi Page ka Page token hai.")
            return token
    except Exception:
        pass

    try:
        page = requests.get(
            FB_API + "/" + page_id,
            params={"fields": "id,name,access_token", "access_token": token},
            timeout=60,
        )
        if page.status_code < 400 and page.json().get("access_token"):
            print("Facebook Page token mil gaya, wahi use ho raha hai.")
            return page.json()["access_token"]
    except Exception:
        pass

    try:
        accounts = requests.get(
            FB_API + "/me/accounts",
            params={"fields": "id,name,access_token", "limit": 100, "access_token": token},
            timeout=60,
        )
        if accounts.status_code < 400:
            for page in accounts.json().get("data", []):
                if str(page.get("id")) == str(page_id) and page.get("access_token"):
                    print("Facebook Page token /me/accounts se mil gaya, wahi use ho raha hai.")
                    return page["access_token"]
    except Exception:
        pass

    print(
        "WARNING: Is token se Facebook Page token nahi mila, asal token se try ho raha hai. "
        "Agar (#200) permission error aaye to System User ko yehi Page assign karke "
        "pages_manage_posts + pages_read_engagement + pages_show_list wala token dobara banayein "
        "aur GitHub secret FB_PAGE_TOKEN update karein."
    )
    return token


def post_facebook(caption):
    page_id = env_text("FB_PAGE_ID")
    token = env_text("FB_PAGE_TOKEN")
    if not page_id or not token:
        print("Facebook secrets nahi mile, skip.")
        return
    token = resolve_page_token(page_id, token)

    start = check(
        requests.post(
            FB_API + "/" + page_id + "/video_reels",
            json={"upload_phase": "start", "access_token": token},
            timeout=60,
        ),
        "Facebook start",
    )
    video_id = start["video_id"]
    upload_url = start["upload_url"]
    size = os.path.getsize(VIDEO)

    with open(VIDEO, "rb") as f:
        check(
            requests.post(
                upload_url,
                headers={
                    "Authorization": "OAuth " + token,
                    "offset": "0",
                    "file_size": str(size),
                },
                data=f,
                timeout=600,
            ),
            "Facebook upload",
        )

    finish = check(
        requests.post(
            FB_API + "/" + page_id + "/video_reels",
            json={
                "access_token": token,
                "video_id": video_id,
                "upload_phase": "finish",
                "video_state": "PUBLISHED",
                "description": caption,
                "is_ai_generated": True,
            },
            timeout=60,
        ),
        "Facebook finish",
    )
    print("Facebook Reel submit ho gayi (AI label ke saath):", finish)
    return finish


# ---------------- Instagram ----------------

def post_instagram(caption):
    ig_id = env_text("IG_USER_ID")
    token = env_text("FB_PAGE_TOKEN")
    if not ig_id or not token:
        print("Instagram secrets nahi mile, skip.")
        return

    auth = {"Authorization": "Bearer " + token}

    create = check(
        requests.post(
            FB_API + "/" + ig_id + "/media",
            headers=auth,
            json={
                "media_type": "REELS",
                "upload_type": "resumable",
                "caption": caption,
                "is_ai_generated": True,
            },
            timeout=60,
        ),
        "Instagram container",
    )
    container = create["id"]
    size = os.path.getsize(VIDEO)

    with open(VIDEO, "rb") as f:
        check(
            requests.post(
                "https://rupload.facebook.com/ig-api-upload/v26.0/" + container,
                headers={
                    "Authorization": "OAuth " + token,
                    "offset": "0",
                    "file_size": str(size),
                },
                data=f,
                timeout=600,
            ),
            "Instagram upload",
        )

    finished = False
    for _ in range(30):
        status = check(
            requests.get(
                FB_API + "/" + container,
                headers=auth,
                params={"fields": "status_code"},
                timeout=60,
            ),
            "Instagram status",
        )
        code = status.get("status_code")
        print("Instagram status:", code)
        if code == "FINISHED":
            finished = True
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError("Instagram processing fail: " + str(status))
        time.sleep(10)

    if not finished:
        raise RuntimeError("Instagram processing waqt par khatam nahi hui.")

    published = check(
        requests.post(
            FB_API + "/" + ig_id + "/media_publish",
            headers=auth,
            json={"creation_id": container},
            timeout=60,
        ),
        "Instagram publish",
    )
    print("Instagram Reel publish ho gayi (AI label ke saath):", published)
    return published


# ---------------- TikTok (Buffer) ----------------

def b64(text):
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def buffer_graphql(query, key):
    response = requests.post(
        BUFFER_API,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        json={"query": query},
        timeout=60,
    )
    if response.status_code != 200:
        raise RuntimeError("Buffer API HTTP " + str(response.status_code) + ": " + response.text[:300])
    body = response.json()
    if body.get("errors"):
        raise RuntimeError("Buffer API error: " + json.dumps(body["errors"])[:500])
    return body["data"]


def buffer_org_id(key):
    forced = env_text("BUFFER_ORG_ID")
    if forced:
        return forced
    data = buffer_graphql("query { account { organizations { id name } } }", key)
    orgs = data["account"]["organizations"]
    if not orgs:
        raise RuntimeError("Buffer account mein koi organization nahi mili.")
    return orgs[0]["id"]


def buffer_channel_id(key, org_id):
    forced = env_text("BUFFER_CHANNEL_ID")
    if forced:
        return forced
    data = buffer_graphql(
        'query { channels(input: { organizationId: "' + org_id + '" }) { id name service } }',
        key,
    )
    tiktok = [c for c in data["channels"] if c.get("service") == "tiktok"]
    if len(tiktok) == 1:
        return tiktok[0]["id"]
    if not tiktok:
        raise RuntimeError("Buffer mein TikTok channel nahi mila.")
    names = ", ".join(str(c.get("name")) for c in tiktok)
    raise RuntimeError(
        "Buffer mein kai TikTok channel hain (" + names + "). "
        "BUFFER_CHANNEL_ID secret set karein, warna ghalat account par post ho sakti hai."
    )


def buffer_upload(key, org_id):
    size = os.path.getsize(VIDEO)
    metadata = "filename " + b64("final.mp4") + ",organizationId " + b64(org_id)

    with open(VIDEO, "rb") as f:
        response = requests.post(
            BUFFER_UPLOADS,
            headers={
                "Authorization": "Bearer " + key,
                "Tus-Resumable": "1.0.0",
                "Content-Type": "application/offset+octet-stream",
                "Upload-Length": str(size),
                "Upload-Metadata": metadata,
            },
            data=f,
            timeout=600,
        )

    if response.status_code not in (200, 201):
        raise RuntimeError("Buffer upload fail: HTTP " + str(response.status_code) + " " + response.text[:300])

    asset = response.json()
    asset_id = asset["id"]
    status = asset.get("status")
    wait = 5

    for _ in range(8):
        if status == "ready":
            return asset_id
        if status == "failed":
            raise RuntimeError("Buffer ne video process nahi ki.")
        time.sleep(wait)
        wait = min(wait * 2, 60)
        data = buffer_graphql(
            'query { assets(input: { organizationId: "' + org_id + '", ids: ["' + asset_id + '"] }) { edges { node { id status type } } } }',
            key,
        )
        edges = data["assets"]["edges"]
        if edges:
            status = edges[0]["node"]["status"]

    raise RuntimeError("Buffer asset ready nahi hui.")


def buffer_create_post(key, channel_id, asset_id, caption, scheduling_type, as_draft):
    due_time = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=15)
    due = due_time.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    draft_part = "saveToDraft: true, " if as_draft else ""

    query = (
        "mutation { createPost(input: { "
        + "text: " + json.dumps(caption) + ", "
        + 'channelId: "' + channel_id + '", '
        + "schedulingType: " + scheduling_type + ", "
        + "mode: customScheduled, "
        + 'dueAt: "' + due + '", '
        + draft_part
        + 'assets: [ { video: { id: "' + asset_id + '" } } ] '
        + "}) { ... on PostActionSuccess { post { id dueAt } } ... on MutationError { message } } }"
    )

    data = buffer_graphql(query, key)
    result = data["createPost"]
    if result.get("post"):
        return result["post"]
    raise RuntimeError(str(result.get("message") or result))


def post_tiktok(caption, as_draft):
    key = env_text("BUFFER_API_KEY")
    if not key:
        print("BUFFER_API_KEY nahi mili, TikTok skip.")
        return

    org_id = buffer_org_id(key)
    channel_id = buffer_channel_id(key, org_id)
    asset_id = buffer_upload(key, org_id)
    print("Video Buffer par upload ho gayi.")

    try:
        post = buffer_create_post(key, channel_id, asset_id, caption, "automatic", as_draft)
        print("TikTok post Buffer mein ban gayi (automatic):", post)
        return post
    except RuntimeError as first_error:
        print("Automatic post nahi bani:", first_error)
        print("Notification mode try ho raha hai (Buffer mobile app par reminder aayega).")
        post = buffer_create_post(key, channel_id, asset_id, caption, "notification", as_draft)
        print("TikTok post Buffer mein ban gayi (notification):", post)
        return post


# ---------------- Main ----------------

def main():
    import os
    if os.path.exists("STOPPED.txt"):
        print("System roka hua hai, kuch post nahi hoga.")
        return
    if not os.path.exists(VIDEO):
        print("Video nahi mili, social posting skip.")
        return

    test_mode = env_true("SOCIAL_TEST_MODE")
    title = read_title()
    hooks = [
        "Wait for the cut",
        "So satisfying to watch",
        "Perfect clean slice",
        "Oddly satisfying ASMR",
    ]
    hook = hooks[datetime.date.today().toordinal() % len(hooks)]
    clean_title = title.replace(" #shorts", "")
    material_words = clean_title.replace("Satisfying ", "").replace(" Cutting ASMR", "")
    meta_caption = (
        hook + " 😍 " + clean_title
        + "\nOddly satisfying " + material_words.lower() + " cutting ASMR with"
        + " relaxing ASMR sounds — so satisfying to watch, perfect clean slice."
        + "\nWhich one should we cut next? 👇"
        + "\n\n#glassfruit #crystalfruit #aiasmr #glasscutting #satisfying #asmr #oddlysatisfying #cuttingasmr"
        + " #asmrsounds #relaxing #reels #viralreels #fyp"
        + "\n\nAI-generated video."
    )
    # TikTok SEO: pehli line mein search keywords (TikTok caption ko search
    # index mein leta hai), material ka naam title se, phir niche + bade
    # hashtags ka mix. Hook pehle 2 second mein rokne ke liye.
    material_words = clean_title.replace("Satisfying ", "").replace(" Cutting ASMR", "")
    tiktok_caption = (
        hook + " 😍 " + clean_title
        + "\nOddly satisfying " + material_words.lower() + " cutting ASMR with"
        + " relaxing ASMR sounds — so satisfying to watch, perfect clean slice."
        + "\nWhich one should we cut next? 👇"
        + "\n\n#glassfruit #crystalfruit #aiasmr #glasscutting #satisfying #asmr #oddlysatisfying #cuttingasmr"
        + " #asmrsounds #relaxing #satisfyingtiktok #fyp #foryou #viral"
        + "\n\nAI-generated video."
    )

    if test_mode:
        print("TEST MODE: Facebook/Instagram skip, TikTok (Buffer) mein sirf DRAFT banega.")
        jobs = [("TikTok", lambda: post_tiktok(tiktok_caption, True))]
    else:
        jobs = [
            ("Facebook", lambda: post_facebook(meta_caption)),
            ("Instagram", lambda: post_instagram(meta_caption)),
            ("TikTok", lambda: post_tiktok(tiktok_caption, False)),
        ]

    # Per-platform ledger prompt_history.json ki aakhri entry mein likha jata
    # hai; workflow us file ko social step ke baad commit karta hai, is liye
    # har platform ka asal status/ID hamesha record mein rehta hai.
    def record(name, status, detail):
        try:
            with open("prompt_history.json", "r", encoding="utf-8") as f:
                history = json.load(f)
            if isinstance(history, list) and history:
                history[-1].setdefault("platforms", {})[name.lower()] = status + ": " + str(detail)[:200]
                with open("prompt_history.json", "w", encoding="utf-8") as f:
                    json.dump(history[-60:], f, indent=2, ensure_ascii=False)
        except Exception as error:
            print("Ledger likhne mein masla (posting par asar nahi):", error)

    def attempt(name, func):
        try:
            result = func()
            if result is None:
                print(name, "skip hua (secrets nahi mile).")
                record(name, "skipped", "secrets nahi mile")
                return True
            record(name, "OK", result)
            return True
        except Exception as error:
            print(name, "par posting fail hui:", error)
            record(name, "FAILED", error)
            # Permission/token wali ghalti retry se theek nahi hoti,
            # lekin fail phir bhi fail hai, report mein nazar aayegi.
            if '"code":200' in str(error) or '"code":190' in str(error):
                return "permanent"
            return False

    retry_jobs = []
    still_failed = []
    for name, func in jobs:
        result = attempt(name, func)
        if result == "permanent":
            still_failed.append(name)
        elif not result:
            retry_jobs.append((name, func))

    # Sirf fail hone wala platform ek dafa dobara; jo post ho gaya wo repeat nahi hoga.
    for name, func in retry_jobs:
        print(name, "dobara try ho raha hai (sirf yehi platform)...")
        time.sleep(20)
        if attempt(name, func) is not True:
            still_failed.append(name)

    if still_failed:
        print("Aakhir mein fail platforms:", ", ".join(still_failed))
        sys.exit(1)


main()
