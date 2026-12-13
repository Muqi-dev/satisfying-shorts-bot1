import datetime
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import time

import requests

SPACE = "Lightricks/LTX-2.5"
HISTORY_FILE = "prompt_history.json"
OUT_DIR = "generated"

ITEMS = [
    {"key": "blue_soap", "title": "Blue Soap Cube Cutting", "subject": "a perfect translucent blue soap cube with sharp straight edges and flat glossy faces", "surface": "a clean white surface", "action": "slowly slices one thin slice off the cube, the slice peeling away cleanly", "texture": "Visible light refractions inside the soap, realistic reflections", "sound": "crisp slicing"},
    {"key": "purple_soap", "title": "Purple Soap Slicing", "subject": "a pastel purple soap cube with sharp straight edges", "surface": "a clean white surface", "action": "slowly slices a thin layer off the top, the shaving curling away", "texture": "Fine surface texture, soft sheen", "sound": "crisp slicing"},
    {"key": "jelly_soap", "title": "Crystal Clear Jelly Soap Cutting", "subject": "a perfect orange crystal-clear jelly soap cube with sharp straight edges", "surface": "a clean white surface", "action": "slowly cuts the cube cleanly in half, the two halves wobbling slightly", "texture": "Glassy transparent look, realistic reflections", "sound": "soft jelly slicing"},
    {"key": "green_soap", "title": "Green Soap Block Cutting", "subject": "a glossy emerald green soap block with sharp straight edges", "surface": "a light gray surface", "action": "slowly slices off a thin smooth slice", "texture": "Smooth glossy surface, tiny air bubbles inside", "sound": "crisp slicing"},
    {"key": "pink_sand", "title": "Pink Kinetic Sand Cutting", "subject": "a pink kinetic sand block with sharp straight edges and flat faces", "surface": "a clean light surface", "action": "slowly presses down and cuts the block in half, the sand crumbling softly along the cut", "texture": "Fine grain texture clearly visible", "sound": "soft sandy cutting"},
    {"key": "white_sand", "title": "White Kinetic Sand Slicing", "subject": "a clean white kinetic sand block with sharp straight edges", "surface": "a dark surface", "action": "slowly slices through it, tiny grains falling softly", "texture": "Fine grain texture clearly visible", "sound": "crunchy sandy cutting"},
    {"key": "blue_sand", "title": "Blue Kinetic Sand Cutting", "subject": "a bright blue kinetic sand cube with sharp edges", "surface": "a white surface", "action": "slowly cuts a clean slice, the slice sliding away intact", "texture": "Soft grainy texture", "sound": "soft sandy cutting"},
    {"key": "green_slime", "title": "Green Slime Block Slicing", "subject": "a thick rectangular block of glossy green slime with straight edges", "surface": "a clean white surface", "action": "slowly slices through it, the slime stretching slightly at the cut", "texture": "Wet shiny texture, realistic reflections", "sound": "squishy slicing"},
    {"key": "clear_slime", "title": "Clear Slime Cutting", "subject": "a thick block of transparent glossy slime with tiny bubbles", "surface": "a clean white surface", "action": "slowly cuts through the block, the slime stretching into thin strands at the cut", "texture": "Glass-like transparency, realistic reflections", "sound": "squishy stretchy slicing"},
    {"key": "purple_slime", "title": "Glitter Slime Slicing", "subject": "a thick block of purple glitter slime with straight edges", "surface": "a dark surface", "action": "slowly slices through it, glitter sparkling along the cut", "texture": "Shiny sparkling texture", "sound": "squishy slicing"},
    {"key": "watermelon", "title": "Watermelon Cutting", "subject": "a thick cube of ripe juicy red watermelon", "surface": "a wooden cutting board", "action": "slowly cuts it in half, juice glistening on the red flesh", "texture": "Wet juicy texture with black seeds visible", "sound": "juicy crisp cutting"},
    {"key": "kiwi", "title": "Kiwi Slicing", "subject": "a whole ripe green kiwi", "surface": "a wooden cutting board", "action": "slowly slices it in half, revealing the bright green flesh and tiny black seeds", "texture": "Juicy fibrous texture", "sound": "soft juicy cutting"},
    {"key": "dragon_fruit", "title": "Dragon Fruit Cutting", "subject": "a whole bright pink dragon fruit", "surface": "a white marble surface", "action": "slowly cuts it in half, revealing the white flesh with black seeds", "texture": "Vivid color contrast, juicy texture", "sound": "soft juicy cutting"},
    {"key": "mango", "title": "Mango Cube Cutting", "subject": "a thick ripe golden mango slab", "surface": "a wooden cutting board", "action": "slowly slices it into neat pieces, juice glistening", "texture": "Smooth juicy golden flesh", "sound": "soft juicy cutting"},
    {"key": "pineapple", "title": "Pineapple Slicing", "subject": "a thick fresh pineapple slab with golden flesh", "surface": "a wooden cutting board", "action": "slowly slices it into clean pieces, juice dripping", "texture": "Juicy fibrous texture", "sound": "crisp juicy cutting"},
    {"key": "lemon", "title": "Lemon Cutting", "subject": "a whole bright yellow lemon", "surface": "a white surface", "action": "slowly slices it in half, juice spraying slightly", "texture": "Glistening citrus flesh", "sound": "fresh juicy cutting"},
    {"key": "apple", "title": "Apple Slicing", "subject": "a crisp red apple", "surface": "a wooden cutting board", "action": "slowly slices through it, revealing the white crisp flesh", "texture": "Crisp fresh texture", "sound": "crunchy crisp cutting"},
    {"key": "cucumber", "title": "Cucumber Slicing", "subject": "a fresh green cucumber", "surface": "a white surface", "action": "slowly slices off thin even rounds", "texture": "Fresh watery texture", "sound": "crisp crunchy slicing"},
    {"key": "strawberry", "title": "Strawberry Slicing", "subject": "a large ripe red strawberry", "surface": "a white marble surface", "action": "slowly slices it in half, revealing the juicy red inside", "texture": "Glossy juicy texture", "sound": "soft juicy cutting"},
    {"key": "chocolate", "title": "Chocolate Block Cutting", "subject": "a thick dark chocolate block with sharp edges", "surface": "a dark surface", "action": "slowly slices off a thin piece, the chocolate shaving curling away", "texture": "Smooth glossy chocolate texture", "sound": "crisp snapping slicing"},
    {"key": "butter", "title": "Butter Block Slicing", "subject": "a smooth block of pale yellow butter", "surface": "a white surface", "action": "slowly slices through it with a clean smooth cut", "texture": "Smooth creamy texture", "sound": "soft smooth slicing"},
    {"key": "cheese", "title": "Cheese Block Slicing", "subject": "a golden cheddar cheese block with sharp edges", "surface": "a wooden cutting board", "action": "slowly slices off a thin even slice", "texture": "Smooth firm texture", "sound": "soft crisp slicing"},
    {"key": "clay", "title": "Soft Clay Cutting", "subject": "a block of soft pastel pink polymer clay", "surface": "a clean white surface", "action": "slowly slices through it, revealing the smooth inside", "texture": "Smooth matte texture", "sound": "soft dense slicing"},
    {"key": "wax", "title": "Wax Block Cutting", "subject": "a colorful smooth candle wax block", "surface": "a clean white surface", "action": "slowly shaves a thin curl off the top", "texture": "Smooth waxy texture", "sound": "soft waxy shaving"},
    {"key": "ice", "title": "Clear Ice Block Cutting", "subject": "a perfectly clear ice block with sharp edges", "surface": "a dark surface", "action": "slowly cuts into it, small ice shavings falling", "texture": "Crystal clear with tiny bubbles, wet glistening surface", "sound": "crunchy icy scraping"},
    {"key": "agar", "title": "Colorful Jelly Cube Cutting", "subject": "a bright rainbow-colored layered jelly cube", "surface": "a clean white plate", "action": "slowly cuts it in half, the layers wobbling", "texture": "Translucent glossy layers", "sound": "soft jelly cutting"},
    {"key": "bread", "title": "Crispy Bread Cutting", "subject": "a freshly baked golden bread loaf with a crispy crust", "surface": "a wooden cutting board", "action": "slowly slices through the crust, crumbs falling", "texture": "Crispy crust and soft airy inside", "sound": "crunchy crusty slicing"},
    {"key": "foam", "title": "Colorful Foam Block Cutting", "subject": "a soft pastel blue foam block with sharp edges", "surface": "a white surface", "action": "slowly slices through it with a clean cut", "texture": "Fine soft porous texture", "sound": "soft squeaky slicing"},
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


def pick_item(history):
    recent = [entry.get("material") for entry in history[-8:]]
    choices = [item for item in ITEMS if item["key"] not in recent]
    if not choices:
        choices = ITEMS
    return random.choice(choices)


def build_prompt(item):
    return (
        "Extreme macro close-up, the camera is very close and "
        + item["subject"]
        + " fills most of the frame, resting on "
        + item["surface"]
        + ". A sharp steel knife "
        + item["action"]
        + ". "
        + item["texture"]
        + ", fixed locked camera, soft studio lighting, photorealistic footage, natural synchronized "
        + item["sound"]
        + " sound, no music, no talking, vertical 9:16."
    )


def build_title(item):
    return ("Satisfying " + item["title"] + " ASMR")[:90]


def parse_json_text(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Jawab mein JSON nahi mila.")
    return json.loads(text[start:end + 1])


def ask_gemini(item, recent_titles):
    key = env_text("GEMINI_API_KEY")
    if not key:
        print("GEMINI_API_KEY nahi mili, built-in prompt use hoga.")
        return None

    models = [env_text("GEMINI_MODEL", "gemini-3.5-flash-lite"), "gemini-flash-latest"]
    unique_models = []
    for model_name in models:
        if model_name not in unique_models:
            unique_models.append(model_name)

    avoid = "; ".join(recent_titles) if recent_titles else "none"

    instruction = (
        "You write prompts for an AI text-to-video model that also generates synchronized audio. "
        "Write ONE new prompt for a realistic ASMR satisfying cutting video. "
        "Today's object: " + item["subject"] + ". "
        "Suggested cut: a sharp knife " + item["action"] + ". "
        "Rules: start with 'Extreme macro close-up, the camera is very close and'. "
        "The object must be clearly visible and fill most of the frame. "
        "ONE slow clean cut with a sharp knife only. "
        "Mention fixed locked camera, studio lighting, photorealistic footage, "
        "a natural synchronized sound of the cut, no music, no talking, and end with 'vertical 9:16'. "
        "Vary the surface, background color and lighting from other days. "
        "Recent titles to avoid repeating: " + avoid + ". "
        "Reply ONLY with JSON in this format: "
        '{"title": "catchy English YouTube title under 60 characters that names the object, no hashtags", "prompt": "the full prompt"}'
    )

    last_error = "koi jawab nahi mila"

    for model in unique_models:
        url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent"

        for attempt in range(3):
            try:
                response = requests.post(
                    url,
                    headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                    json={
                        "contents": [{"parts": [{"text": instruction}]}],
                        "generationConfig": {
                            "temperature": 1.0,
                            "responseMimeType": "application/json",
                        },
                    },
                    timeout=60,
                )
            except Exception as error:
                last_error = model + ": " + str(error)
                time.sleep(15)
                continue

            if response.status_code in (429, 500, 503, 504):
                last_error = model + " HTTP " + str(response.status_code)
                print(last_error, "- intezar kar ke dobara try hoga.")
                time.sleep(20 * (attempt + 1))
                continue

            if response.status_code != 200:
                last_error = model + " HTTP " + str(response.status_code) + ": " + response.text[:200]
                break

            try:
                body = response.json()
                parts = body["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
                data = parse_json_text(text)
                title = str(data.get("title", "")).strip()[:90]
                prompt = str(data.get("prompt", "")).strip()
                if len(prompt) >= 80 and title:
                    return title, prompt
                last_error = model + ": title ya prompt theek nahi tha"
            except Exception as error:
                last_error = model + ": jawab samajh nahi aya (" + str(error) + ")"
            break

    raise ValueError(last_error)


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


def generate_with_space(prompt):
    width = env_number("VIDEO_WIDTH", 576)
    height = env_number("VIDEO_HEIGHT", 1024)
    start_duration = int(env_number("VIDEO_DURATION", 8))
    min_duration = int(env_number("MIN_DURATION", 4))
    enhance = env_text("DO_ENHANCE", "true").lower() != "false"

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
            next_time = call_time + datetime.timedelta(hours=24, minutes=30)
            pk_time = next_time + datetime.timedelta(hours=5)
            print("GPU use shuru hone ka waqt (UTC):", call_time.strftime("%H:%M"))
            print("Is waqt se pehle agli run mat chalayein. Safe waqt (Pakistan):", pk_time.strftime("%H:%M"))
            return result, duration
        except Exception as error:
            last_error = error
            message = str(error)
            lowered = message.lower()
            numbers = re.search(r"\((\d+)s requested vs\. (\d+)s left\)", message)
            wait_match = re.search(r"Try again in (\d+):(\d+):(\d+)", message)

            if "quota" in lowered:
                if numbers:
                    requested = int(numbers.group(1))
                    left = int(numbers.group(2))
                    print("Quota:", requested, "second maange gaye, sirf", left, "second bache hain.")
                    new_duration = int(duration * left / max(requested, 1) * 0.85)
                    if min_duration <= new_duration < duration:
                        duration = new_duration
                        continue
                    print("Bache hue quota se", min_duration, "second ki clip bhi nahi banti.")
                if wait_match and not waited:
                    wait = int(wait_match.group(1)) * 3600 + int(wait_match.group(2)) * 60 + int(wait_match.group(3))
                    if wait <= 1500:
                        print("Quota reset mein", wait, "second baqi hain. Intezar kar ke dobara try hoga.")
                        waited = True
                        time.sleep(wait + 30)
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
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-stream_loop", str(loops - 1),
            "-i", source,
            "-vf", "scale=720:1280:flags=lanczos,fps=30",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart",
            target,
        ],
        check=True,
    )


def upload_to_youtube(path, title, description, privacy):
    client_id = env_text("YT_CLIENT_ID")
    client_secret = env_text("YT_CLIENT_SECRET")
    refresh_token = env_text("YT_REFRESH_TOKEN")

    if not (client_id and client_secret and refresh_token):
        print("YouTube secrets nahi mile, upload skip ho gaya.")
        return None

    if not client_id.endswith(".apps.googleusercontent.com"):
        print("WARNING: YT_CLIENT_ID ke end mein .apps.googleusercontent.com nahi hai. Shayad galat value paste hui hai.")
    if not client_secret.startswith("GOCSPX-"):
        print("WARNING: YT_CLIENT_SECRET aam taur par GOCSPX- se shuru hota hai. Shayad shuru ke letters reh gaye hain.")
    if not refresh_token.startswith("1//"):
        print("WARNING: YT_REFRESH_TOKEN aam taur par 1// se shuru hota hai. Shayad galat value paste hui hai.")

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
                "tags": ["shorts", "asmr", "satisfying", "oddlysatisfying"],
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
        print("Note: YouTube Studio mein jaa kar 'altered content' (AI) wala option khud on karein.")

    return response.get("id")


def main():
    dry_run = env_true("DRY_RUN")
    privacy = "private" if dry_run else env_text("YT_PRIVACY", "private")

    os.makedirs(OUT_DIR, exist_ok=True)

    history = load_history()
    recent_titles = [entry.get("title", "") for entry in history[-10:]]

    item = pick_item(history)
    print("Aaj ka material:", item["key"])

    chosen = None
    try:
        chosen = ask_gemini(item, recent_titles)
    except Exception as error:
        print("Gemini se prompt nahi bana, built-in prompt use hoga. Wajah:", error)

    if chosen:
        title, prompt = chosen
        print("Prompt Gemini ne banaya.")
    else:
        title = build_title(item)
        prompt = build_prompt(item)
        print("Built-in prompt use ho raha hai.")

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
        result, used_duration = generate_with_space(prompt)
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

    clip_length = video_length(raw_path)
    forced_loops = env_text("LOOP_COUNT")
    if forced_loops:
        loops = int(float(forced_loops))
    else:
        target = env_number("TARGET_SECONDS", 15)
        loops = max(1, int(round(target / clip_length))) if clip_length > 0 else 1
    print("Clip ki lambai:", clip_length, "second. Loops:", loops)

    process_video(raw_path, final_path, loops)

    with open(os.path.join(OUT_DIR, "info.txt"), "w", encoding="utf-8") as f:
        f.write(
            "TITLE:\n" + title
            + "\n\nMATERIAL:\n" + item["key"]
            + "\n\nDURATION MANGI GAYI: " + str(used_duration)
            + "\n\nMERA PROMPT:\n" + prompt
            + "\n\nMODEL KO GAYA HUA PROMPT:\n" + sent_prompt + "\n"
        )

    if not dry_run:
        history.append(
            {
                "date": datetime.date.today().isoformat(),
                "material": item["key"],
                "title": title,
                "prompt": prompt,
            }
        )
        save_history(history)

    description = title + "\n\n#shorts #asmr #satisfying #oddlysatisfying\n\nAI-generated video."

    try:
        video_id = upload_to_youtube(final_path, title, description, privacy)
        if video_id:
            print("YouTube upload ho gayi. Video ID:", video_id, "Privacy:", privacy)
    except Exception as error:
        print("YouTube upload fail hui:", error)
        print("Video artifact mein save hai, wahan se download kar sakte hain.")
        sys.exit(1)


main()
