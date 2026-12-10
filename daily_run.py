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

    model = env_text("GEMINI_MODEL", "gemini-3.5-flash-lite")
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

    url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent"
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

    if response.status_code != 200:
        raise ValueError("Gemini HTTP " + str(response.status_code) + ": " + response.text[:300])

    body = response.json()
    candidates = body.get("candidates") or []
    if not candidates:
        raise ValueError("Gemini ne koi jawab nahi diya: " + str(body)[:300])

    parts = candidates[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    if not text.strip():
        raise ValueError("Gemini ka jawab khali tha: " + str(body)[:300])

    try:
        data = parse_json_text(text)
    except Exception:
        raise ValueError("Gemini ka jawab JSON nahi tha. Jawab ka shuru: " + text[:300])

    title = str(data.get("title", "")).strip()[:90]
    prompt = str(data.get("prompt", "")).strip()
    if len(prompt) < 80 or not title:
        raise ValueError("Gemini ka title ya prompt theek nahi tha: " + text[:300])
    return title, prompt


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
            "-vf", "scale=720:1280:flags=lancz
