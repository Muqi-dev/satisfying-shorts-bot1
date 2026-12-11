import os
import sys
import time

import requests

API = "https://graph.facebook.com/v26.0"
VIDEO = "generated/final.mp4"
INFO = "generated/info.txt"


def env_text(name):
    return os.environ.get(name, "").strip()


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
        raise RuntimeError(step + " fail hua: HTTP " + str(response.status_code) + " " + response.text[:300])
    return response.json()


def post_facebook(caption):
    page_id = env_text("FB_PAGE_ID")
    token = env_text("FB_PAGE_TOKEN")
    if not page_id or not token:
        print("Facebook secrets nahi mile, skip.")
        return

    start = check(
        requests.post(
            API + "/" + page_id + "/video_reels",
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
            API + "/" + page_id + "/video_reels",
            json={
                "access_token": token,
                "video_id": video_id,
                "upload_phase": "finish",
                "video_state": "PUBLISHED",
                "description": caption,
            },
            timeout=60,
        ),
        "Facebook finish",
    )
    print("Facebook Reel submit ho gayi:", finish)


def post_instagram(caption):
    ig_id = env_text("IG_USER_ID")
    token = env_text("FB_PAGE_TOKEN")
    if not ig_id or not token:
        print("Instagram secrets nahi mile, skip.")
        return

    auth = {"Authorization": "Bearer " + token}

    create = check(
        requests.post(
            API + "/" + ig_id + "/media",
            headers=auth,
            json={"media_type": "REELS", "upload_type": "resumable", "caption": caption},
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
                API + "/" + container,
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
            API + "/" + ig_id + "/media_publish",
            headers=auth,
            json={"creation_id": container},
            timeout=60,
        ),
        "Instagram publish",
    )
    print("Instagram Reel publish ho gayi:", published)


def main():
    if not os.path.exists(VIDEO):
        print("Video nahi mili, social posting skip.")
        return

    caption = read_title() + "\n\n#satisfying #asmr #oddlysatisfying #reels\n\nAI-generated video."
    failed = False

    for name, func in (("Facebook", post_facebook), ("Instagram", post_instagram)):
        try:
            func(caption)
        except Exception as error:
            failed = True
            print(name, "par posting fail hui:", error)

    if failed:
        sys.exit(1)


main()
