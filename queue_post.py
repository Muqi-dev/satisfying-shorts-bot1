"""Release queue poster: Flow videos GitHub Release 'queue' mein hoti hain.
Roz US time par ek video nikaal kar YouTube/Facebook/Instagram/TikTok post karta hai.
Jo post ho jaye ledger mein likh jata hai, dobara nahi hoti."""
import json, os, shutil, sys
import requests

REPO = "Muqi-dev/satisfying-shorts-bot1"
LEDGER = "queue_ledger.json"

def gh():
    h = {"Accept": "application/vnd.github+json"}
    t = os.environ.get("GITHUB_TOKEN", "")
    if t: h["Authorization"] = "Bearer " + t
    return h

def main():
    r = requests.get(f"https://api.github.com/repos/{REPO}/releases/tags/queue", headers=gh(), timeout=60)
    if r.status_code != 200:
        print("Queue release nahi mili:", r.status_code); return
    assets = [a for a in r.json().get("assets", []) if a["name"].lower().endswith(".mp4")]
    assets.sort(key=lambda a: a["name"])
    done = []
    if os.path.exists(LEDGER):
        done = json.load(open(LEDGER))
    todo = [a for a in assets if a["name"] not in done]
    print("Queue mein kul", len(assets), "videos, baqi", len(todo))
    if not todo:
        print("Queue khaali hai, kuch post nahi hoga."); return
    a = todo[0]
    name = a["name"]
    fruit = name.replace(".mp4", "").replace("_", " ").replace("-", " ").title()
    title = f"Wait for the Cut | Satisfying Crystal {fruit} Cutting ASMR #shorts"
    os.makedirs("generated", exist_ok=True)
    dl = requests.get(a["url"], headers={**gh(), "Accept": "application/octet-stream"}, timeout=300)
    dl.raise_for_status()
    open("generated/final.mp4", "wb").write(dl.content)
    open("generated/info.txt", "w").write("TITLE:\n" + title + "\n")
    print("Video:", name, "| Title:", title)

    import daily_run
    desc = (f"Oddly satisfying crystal {fruit.lower()} cutting ASMR with relaxing glass sounds. "
            "Which one should we cut next?\n#glassfruit #crystalfruit #aiasmr #satisfying #asmr #shorts\nAI-generated video.")
    tags = ["glass fruit", "crystal fruit", "ai asmr", "satisfying", "asmr", "cutting asmr", fruit.lower()]
    yt = daily_run.upload_to_youtube("generated/final.mp4", title, desc, "public", tags)
    print("YouTube:", yt)

    import social_post
    caption = (f"Wait for the cut 😍 Crystal {fruit} Cutting ASMR\n"
               f"Oddly satisfying crystal {fruit.lower()} cutting ASMR with relaxing ASMR sounds — so satisfying to watch, perfect clean slice.\n"
               "Which one should we cut next? 👇\n\n"
               "#glassfruit #crystalfruit #aiasmr #glasscutting #satisfying #asmr #oddlysatisfying #cuttingasmr #asmrsounds #relaxing #reels #viralreels #fyp\n\nAI-generated video.")
    for label, fn in [("Facebook", lambda: social_post.post_facebook(caption)),
                      ("Instagram", lambda: social_post.post_instagram(caption)),
                      ("TikTok", lambda: social_post.post_tiktok(caption, False))]:
        try:
            print(label, "OK:", fn())
        except Exception as e:
            print(label, "FAIL:", e)
    done.append(name)
    json.dump(done, open(LEDGER, "w"), indent=1)
    print("Ledger update:", name)

if __name__ == "__main__":
    main()
