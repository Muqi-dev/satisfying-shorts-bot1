import datetime
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time

SPACE = "Lightricks/LTX-2.5"
HISTORY_FILE = "prompt_history.json"
OUT_DIR = "generated"

# (key, title, subject, surface, sound)
ITEMS = [
    ("blue_soap", "Blue Soap Cube", "a translucent blue soap cube with sharp straight edges and glossy faces", "a clean white table", "crisp soap slicing"),
    ("purple_soap", "Purple Soap Bar", "a pastel purple soap bar with sharp straight edges", "a white marble surface", "crisp soap slicing"),
    ("green_soap", "Green Soap Block", "a glossy emerald green soap block with sharp straight edges", "a light gray table", "crisp soap slicing"),
    ("pink_soap", "Pink Glitter Soap", "a pink soap cube with tiny glitter inside and sharp edges", "a white table", "crisp soap slicing"),
    ("pink_sand", "Pink Kinetic Sand", "a pink kinetic sand block with sharp straight edges", "a clean light table", "soft sandy cutting"),
    ("white_sand", "White Kinetic Sand", "a white kinetic sand block with sharp edges", "a dark slate surface", "crunchy sandy cutting"),
    ("blue_sand", "Blue Kinetic Sand", "a bright blue kinetic sand cube with sharp edges", "a white table", "soft sandy cutting"),
    ("green_slime", "Green Slime Block", "a firm thick block of glossy green slime with straight edges that holds its shape", "a clean white table", "squishy slicing"),
    ("clear_slime", "Clear Slime Block", "a firm thick block of transparent glossy slime with straight edges that holds its shape", "a white table", "squishy stretchy slicing"),
    ("purple_slime", "Glitter Slime Block", "a firm thick block of purple glitter slime with straight edges that holds its shape", "a dark table", "squishy slicing"),
    ("orange_jelly", "Orange Jelly Cube", "a firm orange jelly cube with straight edges that holds its shape", "a clean white plate", "soft jelly slicing"),
    ("rainbow_jelly", "Rainbow Jelly Block", "a firm layered rainbow jelly block with straight edges that holds its shape", "a white plate", "soft jelly slicing"),
    ("blue_foam", "Hard Foam Block", "a dense hard blue foam block with sharp straight edges", "a white table", "squeaky foam slicing"),
    ("yellow_foam", "Yellow Foam Cube", "a dense firm yellow foam cube with sharp edges", "a light gray table", "squeaky foam slicing"),
    ("wax", "Candle Wax Block", "a smooth colorful candle wax block with straight edges", "a clean white table", "soft waxy slicing"),
    ("clay", "Clay Block", "a firm pastel pink modeling clay block with sharp edges", "a white table", "soft dense slicing"),
    ("ice", "Clear Ice Block", "a large clear ice block with sharp edges", "a dark slate surface", "crunchy icy cutting"),
    ("chocolate", "Chocolate Block", "a thick dark chocolate block with sharp edges", "a dark table", "crisp snapping slicing"),
    ("butter", "Butter Block", "a firm block of pale yellow butter", "a white table", "soft smooth slicing"),
    ("cheese", "Cheddar Cheese Block", "a golden cheddar cheese block with sharp edges", "a wooden cutting board", "soft crisp slicing"),
    ("bread", "Crusty Bread", "a freshly baked golden crusty bread loaf", "a wooden cutting board", "crunchy crusty slicing"),
    ("watermelon", "Watermelon", "a large ripe green watermelon", "a wooden cutting board", "juicy crisp cutting"),
    ("kiwi", "Kiwi", "a whole ripe kiwi", "a wooden cutting board", "soft juicy cutting"),
    ("dragon_fruit", "Dragon Fruit", "a whole bright pink dragon fruit", "a white marble surface", "soft juicy cutting"),
    ("mango", "Mango", "a ripe golden mango", "a wooden cutting board", "soft juicy cutting"),
    ("pineapple", "Pineapple", "a whole fresh pineapple", "a wooden cutting board", "crisp juicy cutting"),
    ("lemon", "Lemon", "a bright yellow lemon", "a white table", "fresh juicy cutting"),
    ("apple", "Red Apple", "a crisp red apple", "a wooden cutting board", "crunchy crisp cutting"),
    ("cucumber", "Cucumber", "a fresh green cucumber", "a white table", "crisp crunchy slicing"),
    ("strawberry", "Strawberry", "a large ripe red strawberry", "a white marble surface", "soft juicy cutting"),
    ("orange", "Orange", "a ripe orange", "a wooden cutting board", "fresh juicy cutting"),
    ("coconut", "Coconut", "a whole brown hairy coconut", "a wooden cutting board", "hard cracking cutting"),
    ("pumpkin", "Pumpkin", "a small orange pumpkin", "a wooden cutting board", "dense crunchy cutting"),
    ("pomegranate", "Pomegranate", "a ripe red pomegranate", "a white table", "juicy crisp cutting"),
    ("cabbage", "Red Cabbage", "a whole red cabbage", "a wooden cutting board", "crisp crunchy cutting"),
    ("tomato", "Tomato", "a ripe red tomato", "a white table", "soft juicy cutting"),
    ("avocado", "Avocado", "a ripe green avocado", "a wooden cutting board", "soft smooth cutting"),
    ("onion", "Red Onion", "a whole red onion", "a wooden cutting board", "crisp crunchy cutting"),
    ("glass_apple", "Glass Apple", "a crystal-clear glass apple with a glossy red tint and sharp reflections", "a dark slate surface", "crisp glass cracking slicing"),
    ("glass_strawberry", "Glass Strawberry", "a glossy crystal glass strawberry with tiny seed dimples and sharp reflections", "a white marble surface", "crisp glass cracking slicing"),
    ("rainbow_soap", "Rainbow Soap Layers", "a rainbow layered soap block with sharp straight edges and glossy faces", "a clean white table", "crisp soap slicing"),
    ("honeycomb", "Honeycomb", "a thick golden honeycomb block dripping with glossy honey", "a wooden board", "sticky honeycomb slicing"),
    ("aloe_vera", "Aloe Vera Leaf", "a thick glossy green aloe vera leaf with clear gel inside", "a white table", "soft gel slicing"),
    ("watermelon_jelly", "Watermelon Jelly", "a firm red watermelon jelly block with tiny black seeds and straight edges that holds its shape", "a clean white plate", "soft jelly slicing"),
]

ACTIONS = [
    "slices cleanly all the way through the center of it, cutting it into two equal halves that fall apart left and right along the cut",
    "slices straight down through the middle of it, and the two halves tip away from each other along the center cut line",
    "slices it cleanly into two pieces through the center, and the left and right pieces move apart from each other",
]

ANGLES = [
    "shot from the front at table height",
    "shot from a slightly high three-quarter angle",
    "shot from the front at a slight low angle",
]


def env_text(name, default=""):
    value = os.environ.get(name, "").strip()
    return value if value else default


def env_true(name):
    return os.environ.get(name, "").strip().lower() == "true"


def env_number(name, default):
    value = os.environ.get(name, "").strip()
    if not value:
        return default
    try:
        return float(value)
    except ValueError:
        print(name, "ki value number nahi hai, default use ho raha hai:", default)
        return default


def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
    except Exception:
        pass
    return []


def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-60:], f, indent=2, ensure_ascii=False)


# Asal views se seekha gaya weight (2026-12-20 check): YouTube par khana aur
# blue soap 1.2k-2.9k gaye, clay/slime/dragon fruit 6-8 par ruk gaye, lekin
# TikTok par wahi clay/slime 129-177 gaye, is liye kuch remove nahi kiya,
# sirf jeetne walon ko zyada mauqa milta hai.
ITEM_WEIGHTS = {
    # Crystal fruit priority (competitor views: red/popular fruits sab se zyada)
    "strawberry": 6, "glass_strawberry": 6, "apple": 6, "glass_apple": 6,
    "pomegranate": 6, "watermelon": 5, "mango": 5, "dragon_fruit": 5,
    "kiwi": 5, "pineapple": 5, "orange": 5, "lemon": 4, "tomato": 4,
    "coconut": 4, "avocado": 4, "bread": 3, "honeycomb": 3, "cucumber": 3,
    "pumpkin": 3, "blue_soap": 2, "rainbow_soap": 2, "orange_jelly": 2,
    "watermelon_jelly": 2, "ice": 2, "butter": 2, "cheese": 2, "chocolate": 2,
    "aloe_vera": 2,
}


def pick_item(history):
    recent = [entry.get("material") for entry in history[-8:]]
    FRUITS = {'strawberry','glass_strawberry','apple','glass_apple','pomegranate','watermelon','mango','dragon_fruit','kiwi','pineapple','orange','lemon','coconut','avocado','tomato'}
    choices = [item for item in ITEMS if item[0] in FRUITS and item[0] not in recent]
    if not choices:
        choices = ITEMS
    weights = [ITEM_WEIGHTS.get(item[0], 1) for item in choices]
    return random.choices(choices, weights=weights, k=1)[0]


def build_prompt(item, action, angle):
    # Crystal style (Muqeet, 2026-12-26): har cheez poori crystal material ki,
    # andar bahar ek hi rang/material; andar ki asal banawat (beej, layers)
    # crystal mein hi show ho. Camera hamesha ek hi jagah fix.
    return (
        "Close-up macro shot, fixed camera on a tripod, shot from the front at a slight high angle, "
        "the whole scene clearly visible, dark black studio background, dark slate board, strong backlight behind the object so the crystal glows and sparkles. "
        + "A crystal version of this object: " + item[2]
        + ", but made entirely of solid transparent crystal glass, crystal-clear and glossy with bright sparkles and light refraction, never cloudy, never jelly-like, never frosted, "
        + "sits in the center of the frame on the dark slate board, large and close, filling most of the frame width. "
        + "The whole object is crystal through and through: the inside is the exact same crystal "
        + "material and the exact same colour as the outside, never soft, never a different colour. "
        + "Its real inner structure is carved in the crystal itself, so after the cut the inside "
        + "shows what the real thing contains, such as seeds, core and layers, all made of the same crystal. "
        + "One human hand with neat manicured nails gently holds the object steady, and the other hand holds a large sharp steel chef knife with a wide shiny blade, the whole blade clearly visible spanning most of the frame width, never thin or wire-like. "
        + "The video shows exactly ONE cut and nothing else happens. "
        + "The object fills the center of the frame, large and close, with little empty space above or below it. "
        + "The knife starts directly above the top center of the untouched object, blade pointing straight down, "
        + "and immediately " + action
        + " in one single smooth straight downward motion through the middle of the object, "
        + "with no sawing back and forth, no lifting the knife to cut again, and no second cut anywhere in the video. "
        + "Real cutting physics: the knife cuts top to bottom through the center, so the two pieces separate "
        + "exactly along that same center cut line, the left piece falling to the left and the right piece "
        + "falling to the right, like a real knife splitting it in half. The knife never enters from the side, "
        + "never slides in horizontally, and the pieces never separate in a different direction from the cut. "
        + "As soon as the blade passes all the way through, the cut pieces physically separate with a clear visible gap between them, and the freshly cut inside faces are clearly visible. "
        + "The knife then lifts away and the two cut faces tilt slightly toward the camera so the crystal inside, seeds and core are clearly shown, and the video ends holding on the fully separated pieces, which stay apart and do not join back together. "
        + "Bright even studio lighting, photorealistic footage, sharp focus throughout, no blur, no morphing, "
        + "the object keeps the same shape and colour from start to finish. "
        + "Loud clear close-microphone natural synchronized crisp crystal glass slicing"
        + " ASMR sound is the main audio, only during the single cut and then quiet, no music, no talking, vertical 9:16."
    )


TITLE_HOOKS = [
    "Wait for the Cut",
    "So Satisfying",
    "Perfect Slice",
    "Oddly Satisfying",
    "Watch Till the End",
    "Crisp and Clean Cut",
]


def build_title(item, history):
    hook = TITLE_HOOKS[len(history) % len(TITLE_HOOKS)]
    return (hook + " | Satisfying Crystal " + item[1] + " Cutting ASMR #shorts")[:90]


def build_tags(item):
    name = item[1].lower()
    return [
        "shorts", "asmr", "satisfying", "oddlysatisfying", "satisfying video",
        "cutting asmr", "asmr sounds", "relaxing sounds", "sleep asmr",
        name + " cutting", name + " asmr", "satisfying cuts", "zen slice",
    ]


def make_test_video(path):
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "testsrc=size=576x1024:rate=30:duration=3",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", path,
        ],
        check=True,
    )


def connect_space():
    from gradio_client import Client

    token = env_text("HF_TOKEN") or None
    try:
        return Client(SPACE, token=token)
    except TypeError:
        return Client(SPACE, hf_token=token)


def generate_with_space(prompt, enhance):
    width = env_number("VIDEO_WIDTH", 576)
    height = env_number("VIDEO_HEIGHT", 1024)
    # 6 second target: cut + separation + end hold ko poora waqt mile.
    # Workflow abhi 4 bhejta hai, is liye jo bara ho wahi target hai.
    # Generator ka max 5s hai (6s reject hota hai, 2026-12-21 run mein confirm),
    # is liye target 5s rakha hai taake quota fallback 4s par na gire.
    start_duration = min(5, max(5, int(env_number("VIDEO_DURATION", 5))))
    min_duration = int(env_number("MIN_DURATION", 4))
    max_wait = int(env_number("MAX_WAIT_MINUTES", 150)) * 60

    duration = start_duration
    waited = False
    fallback_used = False
    last_error = None

    for attempt in range(6):
        print("Koshish", attempt + 1, "- Size:", width, "x", height, "Duration:", duration, "Enhance:", enhance)
        call_time = datetime.datetime.now(datetime.timezone.utc)
        try:
            client = connect_space()
            result = client.predict(
                prompt=prompt,
                image_path=None,
                height=height,
                width=width,
                duration_s=duration,
                seed=42,
                decoder="conv",
                auto_len=False,
                randomize_seed=True,
                do_enhance=enhance,
                api_name="/run",
            )
            print("GPU use shuru hone ka waqt (UTC):", call_time.strftime("%Y-%m-%d %H:%M"))
            return result, duration
        except Exception as error:
            last_error = error
            message = str(error)
            lowered = message.lower()
            numbers = re.search(r"\((\d+)s requested vs\. (\d+)s left\)", message)
            wait_match = re.search(r"Try again in (\d+):(\d+):(\d+)", message)

            if "quota" in lowered:
                if numbers:
                    print("Quota:", numbers.group(1), "second maange gaye, sirf", numbers.group(2), "second bache hain.")
                    # Pehle chhoti clip bana lo taake post time par jaye;
                    # ghanton intezar sirf tab jab 4 second bhi na bane.
                    requested = int(numbers.group(1))
                    left = int(numbers.group(2))
                    new_duration = int(duration * left / max(requested, 1) * 0.85)
                    if min_duration <= new_duration < duration:
                        print("Quota kam hai, duration", duration, "se", new_duration, "second kar ke abhi bana rahe hain.")
                        duration = new_duration
                        continue
                    print("Bache hue quota se", min_duration, "second ki clip nahi banti.")

                if wait_match and not waited:
                    wait = int(wait_match.group(1)) * 3600 + int(wait_match.group(2)) * 60 + int(wait_match.group(3))
                    if wait <= max_wait:
                        print("Quota reset mein", wait, "second baqi hain. Intezar kar ke dobara try hoga.")
                        waited = True
                        time.sleep(wait + 60)
                        duration = start_duration
                        continue
                    print("Quota reset mein", wait, "second baqi hain, bohat lamba intezar hai.")
                raise

            print("Error (pehle 400 characters):", message[:400])
            if not fallback_used and duration > 4:
                print("4 second se dobara try ho raha hai.")
                fallback_used = True
                duration = 4
                continue
            raise

    raise last_error


def video_length(path):
    try:
        out = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                path,
            ],
            capture_output=True,
            text=True,
        )
        return float(out.stdout.strip())
    except Exception:
        return 0.0


def process_video(source, target, loops):
    loops = max(1, int(loops))
    # Audio stream hai to loudness normalize karo (har video ki awaz barabar);
    # ye processing hai, koi QC gate nahi, video rukti nahi.
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=index", "-of", "csv=p=0", source],
        capture_output=True, text=True,
    )
    has_audio = bool(probe.stdout.strip())
    command = [
        "ffmpeg", "-y",
        "-stream_loop", str(loops - 1),
        "-i", source,
        "-vf", "scale=1080:1920:flags=lanczos,unsharp=5:5:0.8:5:5:0.0,fps=30",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p",
    ]
    if has_audio:
        command += ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k"]
    command += ["-movflags", "+faststart", target]
    subprocess.run(command, check=True)


def upload_to_youtube(path, title, description, privacy, tags):
    client_id = env_text("YT_CLIENT_ID")
    client_secret = env_text("YT_CLIENT_SECRET")
    refresh_token = env_text("YT_REFRESH_TOKEN")

    if not (client_id and client_secret and refresh_token):
        print("YouTube secrets nahi mile, upload skip ho gaya.")
        return None

    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)

    def do_upload(with_ai_flag):
        status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
        if with_ai_flag:
            status["containsSyntheticMedia"] = True
        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": tags,
                "categoryId": "24",
            },
            "status": status,
        }
        media = MediaFileUpload(path, mimetype="video/mp4", chunksize=-1, resumable=True)
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
        response = None
        while response is None:
            _, response = request.next_chunk()
        return response

    try:
        response = do_upload(True)
    except Exception as error:
        if "invalid_client" in str(error) or "invalid_grant" in str(error):
            raise
        print("AI-flag ke saath upload fail hua, bina flag ke dobara try:", error)
        response = do_upload(False)
        print("Note: YouTube Studio mein 'altered content' (AI) wala option khud on karein.")

    return response.get("id")


def main():
    if os.path.exists("STOPPED.txt"):
        print("System roka hua hai (STOPPED.txt). Dobara chalane ke liye ye file delete karein.")
        return
    dry_run = env_true("DRY_RUN")
    privacy = "private" if dry_run else env_text("YT_PRIVACY", "private")
    loops = int(env_number("LOOP_COUNT", 1))

    os.makedirs(OUT_DIR, exist_ok=True)

    history = load_history()
    # DO_ENHANCE A/B test: ek run ON, agla OFF, taake pata chale enhancer
    # locked one-cut prompt ko behtar karta hai ya bigaarta hai.
    enhance = len(history) % 2 == 0
    print("Enhance A/B is run mein:", "ON" if enhance else "OFF")
    item = pick_item(history)
    action = random.choice(ACTIONS)
    angle = random.choice(ANGLES)

    title = build_title(item, history)
    prompt = build_prompt(item, action, angle)

    print("Aaj ka material:", item[0])
    print("Title:", title)
    print("Prompt:", prompt)

    raw_path = os.path.join(OUT_DIR, "raw.mp4")
    final_path = os.path.join(OUT_DIR, "final.mp4")
    sent_prompt = ""
    used_duration = 0

    if dry_run:
        print("DRY RUN: HF GPU quota use nahi hoga, test video ban rahi hai.")
        make_test_video(raw_path)
        title = "TEST - delete me"
    else:
        result, used_duration = generate_with_space(prompt, enhance)
        print("Result:", result)
        video = result[0]
        if isinstance(video, dict):
            video = video.get("video") or video.get("path")
        if not video or not os.path.exists(str(video)):
            print("Video file nahi mili.")
            sys.exit(1)
        shutil.copy(str(video), raw_path)
        try:
            sent_prompt = str(result[1])
        except Exception:
            pass

    print("Clip ki lambai:", video_length(raw_path), "second. Loops:", loops)
    process_video(raw_path, final_path, loops)

    with open(os.path.join(OUT_DIR, "info.txt"), "w", encoding="utf-8") as f:
        f.write(
            "TITLE:\n" + title
            + "\n\nMATERIAL:\n" + item[0]
            + "\n\nDURATION MANGI GAYI: " + str(used_duration)
            + "\n\nENHANCE: " + ("ON" if enhance else "OFF")
            + "\n\nMERA PROMPT:\n" + prompt
            + "\n\nMODEL KO GAYA HUA PROMPT:\n" + sent_prompt + "\n"
        )

    if not dry_run:
        history.append(
            {
                "date": datetime.date.today().isoformat(),
                "material": item[0],
                "title": title,
                "prompt": prompt,
                "enhance": enhance,
                "duration": used_duration,
                "platforms": {},
            }
        )
        save_history(history)

    description = (
        title
        + "\n\nOddly satisfying " + item[1].lower() + " cutting ASMR. "
        + "Crisp relaxing cutting sounds, no talking. Headphones recommended."
        + "\n\nNew satisfying cut every day. Follow ZenSlice for daily ASMR."
        + "\n\n#shorts #asmr #satisfying #oddlysatisfying #satisfyingvideo #cuttingasmr"
        + "\n\nAI-generated video."
    )

    try:
        video_id = upload_to_youtube(final_path, title, description, privacy, build_tags(item))
        if video_id:
            print("YouTube upload ho gayi. Video ID:", video_id, "Privacy:", privacy)
        if not dry_run and history:
            history[-1].setdefault("platforms", {})["youtube"] = video_id or "skipped"
            save_history(history)
    except Exception as error:
        print("YouTube upload fail hui:", error)
        if not dry_run and history:
            history[-1].setdefault("platforms", {})["youtube"] = "FAILED: " + str(error)[:200]
            save_history(history)
        print("Video artifact mein save hai, wahan se download kar sakte hain.")
        sys.exit(1)


main()
