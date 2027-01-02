"""Release queue poster: Flow videos GitHub Release 'queue' mein hoti hain.
Roz US time par ek video nikaal kar YouTube/Facebook/Instagram/TikTok post karta hai.
Jo post ho jaye ledger mein likh jata hai, dobara nahi hoti."""
import json, os, re, shutil, subprocess, sys, datetime
import requests

REPO = "Muqi-dev/satisfying-shorts-bot1"
LEDGER = "queue_ledger.json"

def gh():
    h = {"Accept": "application/vnd.github+json"}
    t = os.environ.get("GITHUB_TOKEN", "")
    if t: h["Authorization"] = "Bearer " + t
    return h

def telegram(msg):
    tok=os.environ.get("TELEGRAM_BOT_TOKEN",""); chat=os.environ.get("TELEGRAM_CHAT_ID","")
    if not tok or not chat: print("Telegram secrets nahi, report skip"); return
    try:
        requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", json={"chat_id":chat,"text":msg}, timeout=30)
        print("Telegram report bhej di")
    except Exception as e: print("Telegram fail:", e)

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
    fruit = re.sub(r"^\d+[-_ ]*", "", name.replace(".mp4", "")).replace("_", " ").replace("-", " ").title()
    emoji = {"Apple":"🍎","Pomegranate":"🍎","Watermelon":"🍉","Mango":"🥭","Strawberry":"🍓","Kiwi":"🥝","Orange":"🍊","Pineapple":"🍍","Lemon":"🍋","Avocado":"🥑","Coconut":"🥥","Cherry":"🍒","Plum":"🍑","Raspberry":"🍓","Peach":"🍑","Red Pear":"🍐","Fig":"🫐","Nectarine":"🍑","Blackberry":"🫐","Pear":"🍐","Grape":"🍇","Blueberry":"🫐"}.get(fruit, "💎")
    hooks = ["Most Satisfying Ever!", "Wait for the Cut 😍", "Perfect Slice ✨", "Oddly Satisfying 💎", "Watch Till the End 👀"]
    hook = hooks[sum(ord(c) for c in name) % len(hooks)]
    title = f"Satisfying Glass Fruit Cutting ASMR {emoji} {fruit} Crystal Fruit | {hook} #shorts #aiasmr"
    os.makedirs("generated", exist_ok=True)
    dl = requests.get(a["url"], headers={**gh(), "Accept": "application/octet-stream"}, timeout=300)
    dl.raise_for_status()
    open("generated/final.mp4", "wb").write(dl.content)
    open("generated/info.txt", "w").write("TITLE:\n" + title + "\n")
    print("Video:", name, "| Title:", title)
    # Quality: 1080x1920 upscale + loudnorm, fail ho to asal video hi chalegi
    try:
        subprocess.run(["ffmpeg","-y","-i","generated/final.mp4","-vf","scale=1080:1920:flags=lanczos,unsharp=5:5:0.6","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-c:v","libx264","-preset","medium","-crf","18","-c:a","aac","-b:a","192k","generated/final_hq.mp4"],check=True,capture_output=True,timeout=300)
        if os.path.getsize("generated/final_hq.mp4")>100000:
            shutil.move("generated/final_hq.mp4","generated/final.mp4"); print("HQ 1080p + loudnorm ho gaya")
    except Exception as e:
        print("HQ skip, asal video chalegi:", e)
    if len(todo)<=2:
        telegram(f"SatisfyingLab queue kam reh gayi hai: sirf {len(todo)} videos baqi hain")

    import daily_run
    desc = ("🔊 Earbuds ON for maximum satisfaction\n" f"Satisfying glass fruit cutting ASMR — crystal {fruit.lower()} slicing with crisp glass cutting sounds, no talking. Oddly satisfying crystal fruit ASMR for sleep and relaxation. "
            "Which one should we cut next?\n#glassfruit #crystalfruit #aiasmr #satisfying #asmr #shorts\nAI-generated video.")
    tags = ["satisfying video","satisfying videos asmr","satisfying asmr","satisfying asmr sounds","oddly satisfying","oddly satisfying video","glass fruit cutting asmr","crystal fruit cutting asmr","glass fruit cutting satisfying video","glass fruit cutting sound","crystal fruit asmr","crystal fruit cutting","satisfying glass fruit","satisfying crystal fruit","asmr cutting glass","cutting asmr","cutting asmr no talking","asmr cutting","satisfying video shorts","glass fruit","crystal fruit","glass cutting","ai asmr","no talking asmr","asmr for sleep","relaxing asmr",f"glass {fruit.lower()}",f"crystal {fruit.lower()}",f"{fruit.lower()} asmr",f"{fruit.lower()} cutting asmr"]
    # YouTube tags limit ~500 chars total; trim safely
    trimmed, total = [], 0
    for t in tags:
        if total + len(t) + 2 > 480: break
        trimmed.append(t); total += len(t) + 2
    tags = trimmed
    state_file="queue_state.json"
    state=json.load(open(state_file)) if os.path.exists(state_file) else {}
    yt=state.get(name+"_yt")
    if yt:
        print("YouTube pehle ho chuka, skip:", yt)
    else:
        yt = daily_run.upload_to_youtube("generated/final.mp4", title, desc, "public", tags)
        print("YouTube:", yt)
        state[name+"_yt"]=yt; json.dump(state, open(state_file,"w"), indent=1)

    import social_post
    caption = (f"Satisfying Glass Fruit Cutting ASMR {emoji} {fruit} Crystal Fruit | {hook}\n"
               f"Oddly satisfying crystal {fruit.lower()} cutting ASMR with relaxing ASMR sounds — so satisfying to watch, perfect clean slice.\n"
               "Which one should we cut next? 👇\n\n"
               "#glassfruit #crystalfruit #aiasmr #glasscutting #satisfying #asmr #oddlysatisfying #cuttingasmr #asmrsounds #relaxing #reels #viralreels #fyp\n\nAI-generated video.")
    done_platforms=set(state.get(name,[]))
    results={p:"✅" for p in done_platforms}
    for label, fn in [("Facebook", lambda: social_post.post_facebook(caption)),
                      ("Instagram", lambda: social_post.post_instagram(caption)),
                      ("TikTok", lambda: social_post.post_tiktok(caption, False))]:
        if label in done_platforms:
            print(label, "pehle ho chuka, skip"); continue
        try:
            results[label]="✅"; print(label, "OK:", fn()); done_platforms.add(label)
        except Exception as e:
            results[label]="❌"; print(label, "FAIL:", e)
    state[name]=sorted(done_platforms); json.dump(state, open(state_file,"w"), indent=1)
    telegram(f"SatisfyingLab post ho gayi\n{title}\nYouTube ✅ https://youtube.com/shorts/{yt}\nFacebook {results.get('Facebook','?')}\nInstagram {results.get('Instagram','?')}\nTikTok {results.get('TikTok','?')} (Buffer)")
    if len(done_platforms)>=3:
        done.append(name); json.dump(done, open(LEDGER, "w"), indent=1)
        print("Ledger update:", name)
    else:
        print("Kuch platform fail, agli run mein sirf wahi retry hoga:", name)

if __name__ == "__main__":
    main()
