import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time

import requests

SPACE = "Lightricks/LTX-2.5"
HISTORY_FILE = "prompt_history.json"
OUT_DIR = "generated"

MATERIALS = [
    "translucent blue soap cube",
    "pink kinetic sand block",
    "glossy green slime block",
    "pastel purple soap cube",
    "orange crystal-clear jelly soap cube",
    "white kinetic sand block",
]

FALLBACK = [
    (
        "Satisfying Blue Soap Cube Cutting ASMR",
        "Extreme macro close-up, the camera is very close and a perfect translucent blue soap cube with sharp straight edges and flat glossy faces fills most of the frame, resting on a clean white surface. A sharp steel knife blade enters from the top and slowly slices one thin slice off the cube, the slice peeling away cleanly. Visible light refractions inside the soap, realistic reflections, fixed locked camera, soft studio lighting, photorealistic footage, natural synchronized crisp slicing sound, no music, no talking, vertical 9:16.",
    ),
    (
        "Pink Kinetic Sand Cutting ASMR",
        "Extreme macro close-up, the camera is very close and a perfect pink kinetic sand block with sharp straight edges and flat faces fills most of the frame, resting on a clean light surface. A sharp steel knife slowly presses down and cuts the block in half, the sand crumbling softly along the cut. Fine grain texture clearly visible, fixed locked camera, soft studio lighting, photorealistic footage, natural synchronized soft cutting sound, no music, no talking, vertical 9:16.",
    ),
    (
        "Green Slime Block Slicing ASMR",
        "Extreme macro close-up, the camera is very close and a thick rectangular block of glossy green slime with straight edges fills most of the frame, resting on a clean white surface. A sharp steel knife slowly slices through it, the slime stretching slightly at the cut. Wet shiny texture, realistic reflections, fixed locked camera, bright studio lighting, photorealistic footage, natural synchronized squishy slicing sound, no music, no talking, vertical 9:16.",
    ),
    (
        "Purple Soap Cube Slicing ASMR",
        "Extreme macro close-up, the camera is very close and a pastel purple soap cube with sharp straight edges fills most of the frame, resting on a clean white surface. A sharp steel knife slowly slices a thin layer off the top, the shaving curling away. Fine surface texture, fixed locked camera, bright studio lighting, photorealistic footage, natural synchronized crisp slicing sound, no music, no talking, vertical 9:16.",
    ),
    (
        "Crystal Clear Jelly Soap Cut in Half",
        "Extreme macro close-up, the camera is very close and a perfect orange crystal-clear jelly soap cube with sharp straight edges fills most of the frame, resting on a clean white surface. A sharp steel knife slowly cuts the cube cleanly in half, the two halves wobbling slightly. Glassy transparent look, realistic reflections, fixed locked camera, professional studio lighting, photorealistic footage, natural synchronized slicing sound, no music, no talking, vertical 9:16.",
    ),
    (
        "White Kinetic Sand Slicing ASMR",
        "Extreme macro close-up, the camera is very close and a clean white kinetic sand block with sharp straight edges fills most of the frame, resting on a dark surface. A sharp steel knife slowly slices through it, tiny grains falling softly. Fine grain texture clearly visible, fixed locked camera, soft studio lighting, photorealistic footage, natural synchronized crunchy cutting sound, no music, no talking, vertical 9:16.",
    ),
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


def parse_json_text(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Jawab mein JSON nahi mila.")
    return json.loads(text[start:end + 1])


def ask_gemini(material, recent_titles):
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
        "Today's object: " + material + ". "
        "Rules: start with 'Extreme macro close-up, the camera is very close and'. "
        "The object must be a clearly visible block or cube with sharp straight edges that fills most of the frame. "
        "ONE slow clean cut with a sharp knife only. "
        "Mention fixed locked camera, studio lighting, photorealistic footage, "
        "a natural synchronized sound of the cut, no music, no talking, and end with 'vertical 9:16'. "
        "Vary the surface, background color and lighting from other days. "
        "Recent titles to avoid repeating: " + avoid + ". "
        "Reply ONLY with JSON in this format: "
        '{"title": "catchy English YouTube title under 60 characters, no hashtags", "prompt": "the full prompt"}'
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
    duration = env_number("VIDEO_DURATION", 3)
    enhance = env_text("DO_ENHANCE", "true").lower() != "false"

    print("Size:", width, "x", height, "Duration:", duration, "Enhance:", enhance)

    for attempt in range(2):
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
            return result
        except Exception as error:
            message = str(error)
            match = re.search(r"Try again in (\d+):(\d+):(\d+)", message)
            if "quota" in message.lower() and match and attempt == 0:
                wait = int(match.group(1)) * 3600 + int(match.group(2)) * 60 + int(match.group(3))
                if wait <= 1500:
                    print("Quota reset mein", wait, "second baqi hain. Intezar kar ke dobara try hoga.")
                    time.sleep(wait + 30)
                    continue
            raise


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
    loops = env_number("LOOP_COUNT", 3)

    os.makedirs(OUT_DIR, exist_ok=True)

    day = datetime.date.today().timetuple().tm_yday
    index = day % len(MATERIALS)
    material = MATERIALS[index]

    history = load_history()
    recent_titles = [item.get("title", "") for item in history[-10:]]

    chosen = None
    try:
        chosen = ask_gemini(material, recent_titles)
    except Exception as error:
        print("Gemini se prompt nahi bana, built-in prompt use hoga. Wajah:", error)

    if chosen:
        title, prompt = chosen
        print("Prompt Gemini ne banaya.")
    else:
        title, prompt = FALLBACK[index]
        print("Built-in prompt use ho raha hai.")

    print("Title:", title)
    print("Prompt:", prompt)

    raw_path = os.path.join(OUT_DIR, "raw.mp4")
    final_path = os.path.join(OUT_DIR, "final.mp4")
    sent_prompt = ""

    if dry_run:
        print("DRY RUN: HF GPU quota use nahi hoga, test video ban rahi hai.")
        make_test_video(raw_path)
        title = "TEST - delete me"
    else:
        result = generate_with_space(prompt)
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

    process_video(raw_path, final_path, loops)

    with open(os.path.join(OUT_DIR, "info.txt"), "w", encoding="utf-8") as f:
        f.write("TITLE:\n" + title + "\n\nMERA PROMPT:\n" + prompt + "\n\nMODEL KO GAYA HUA PROMPT:\n" + sent_prompt + "\n")

    if not dry_run:
        history.append(
            {
                "date": datetime.date.today().isoformat(),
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
