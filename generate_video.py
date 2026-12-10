import datetime
import os
import shutil
import sys

from gradio_client import Client

SPACE = "Lightricks/LTX-2.5"

PROMPTS = [
    "A highly realistic macro ASMR video of a human hand slowly slicing one thin slice from a block of translucent blue crystal-clear soap with a sharp knife. Extremely detailed material texture, realistic reflections, fixed close-up camera, professional studio lighting, photorealistic footage, natural synchronized crisp slicing sound, no music, no talking, vertical 9:16.",
    "A highly realistic macro ASMR video of a human hand slowly cutting a block of pink kinetic sand in half with a sharp knife, the sand crumbling softly along the cut. Extremely detailed texture, fixed close-up camera, soft studio lighting, photorealistic footage, natural synchronized soft cutting sound, no music, no talking, vertical 9:16.",
    "A highly realistic macro ASMR video of a human hand slowly slicing a glossy green slime block with a sharp knife, the slime stretching slightly at the cut. Extremely detailed texture, realistic reflections, fixed close-up camera, professional studio lighting, photorealistic footage, natural synchronized squishy slicing sound, no music, no talking, vertical 9:16.",
    "A highly realistic macro ASMR video of a human hand slowly slicing a pastel purple soap cube into thin layers with a sharp knife. Extremely detailed texture, fixed close-up camera, bright studio lighting, photorealistic footage, natural synchronized crisp slicing sound, no music, no talking, vertical 9:16.",
    "A highly realistic macro ASMR video of a human hand slowly cutting a block of orange crystal-clear jelly-like soap in half with a sharp knife. Extremely detailed material texture, realistic reflections, fixed close-up camera, professional studio lighting, photorealistic footage, natural synchronized slicing sound, no music, no talking, vertical 9:16.",
    "A highly realistic macro ASMR video of a human hand slowly slicing a block of white kinetic sand with a sharp knife, tiny grains falling softly. Extremely detailed texture, fixed close-up camera, soft studio lighting, photorealistic footage, natural synchronized crunchy cutting sound, no music, no talking, vertical 9:16.",
]

prompt = os.environ.get("CUSTOM_PROMPT", "").strip()
if not prompt:
    day = datetime.date.today().timetuple().tm_yday
    prompt = PROMPTS[day % len(PROMPTS)]

token = os.environ.get("HF_TOKEN") or None

print("Prompt:", prompt)

try:
    try:
        client = Client(SPACE, token=token)
    except TypeError:
        client = Client(SPACE, hf_token=token)

    result = client.predict(
        prompt=prompt,
        image_path=None,
        height=1472,
        width=832,
        duration_s=4,
        seed=42,
        decoder="conv",
        auto_len=False,
        randomize_seed=True,
        do_enhance=True,
        api_name="/run",
    )
except Exception as error:
    print("Video generate nahi hui. Error:")
    print(error)
    sys.exit(1)

print("Result:", result)

video = result[0]
if isinstance(video, dict):
    video = video.get("video") or video.get("path")

if not video or not os.path.exists(str(video)):
    print("Video file nahi mili.")
    sys.exit(1)

os.makedirs("generated", exist_ok=True)
shutil.copy(str(video), "generated/video.mp4")

with open("generated/prompt.txt", "w", encoding="utf-8") as f:
    f.write(prompt)

print("Video save ho gayi: generated/video.mp4")
