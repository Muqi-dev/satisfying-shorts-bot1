
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
INPUT = ROOT / "input"
OUTPUT = ROOT / "output"
SOUNDS = ROOT / "sounds"
HISTORY = ROOT / "history.json"

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm"}


def run_command(command):
    subprocess.run(command, check=True)


def get_video_info(video):
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video)
        ],
        capture_output=True,
        text=True,
        check=True
    )
    return float(result.stdout.strip())


def has_audio(video):
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=index",
            "-of", "csv=p=0",
            str(video)
        ],
        capture_output=True,
        text=True
    )
    return bool(result.stdout.strip())


def process_video(video, output, sound=None):
    duration = get_video_info(video)

    video_filter = (
        "[0:v:0]"
        "scale=720:1280:force_original_aspect_ratio=increase,"
        "crop=720:1280,"
        "fps=30,setsar=1[v]"
    )

    command = ["ffmpeg", "-y", "-i", str(video)]

    if sound:
        command += ["-stream_loop", "-1", "-i", str(sound)]

        if has_audio(video):
            audio_filter = (
                "[0:a:0]volume=0.30[a0];"
                "[1:a:0]volume=0.85[a1];"
                "[a0][a1]amix=inputs=2:duration=longest[a]"
            )
            command += [
                "-filter_complex", video_filter + ";" + audio_filter,
                "-map", "[v]", "-map", "[a]"
            ]
        else:
            command += [
                "-filter_complex", video_filter,
                "-map", "[v]", "-map", "1:a:0"
            ]
    else:
        command += [
            "-vf",
            "scale=720:1280:force_original_aspect_ratio=increase,"
            "crop=720:1280,fps=30,setsar=1",
            "-map", "0:v:0", "-map", "0:a?"
        ]

    command += [
        "-t", str(duration),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(output)
    ]

    run_command(command)


def load_history():
    if not HISTORY.exists():
        return []

    try:
        return json.loads(HISTORY.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def main():
    INPUT.mkdir(exist_ok=True)
    OUTPUT.mkdir(exist_ok=True)
    SOUNDS.mkdir(exist_ok=True)

    videos = sorted(
        [
            p for p in INPUT.iterdir()
            if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS
        ],
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )

    if not videos:
        print("No input video found. Add a video to input/ first.")
        return

    video = videos[0]
    video_hash = hashlib.sha256(video.read_bytes()).hexdigest()

    history = load_history()

    if any(item.get("hash") == video_hash for item in history):
        print("This video has already been processed.")
        return

    sounds = sorted(
        p for p in SOUNDS.iterdir()
        if p.is_file()
        and p.suffix.lower() in {".mp3", ".wav", ".m4a", ".aac"}
    )

    sound = sounds[0] if sounds else None

    date = datetime.now(timezone.utc).strftime("%Y%m%d")
    output = OUTPUT / f"satisfying_{date}.mp4"

    print(f"Processing: {video.name}")

    if sound:
        print(f"Adding ASMR sound: {sound.name}")
    else:
        print("No external ASMR sound found. Keeping original audio.")

    process_video(video, output, sound)

    if not output.exists() or output.stat().st_size == 0:
        raise RuntimeError("Video rendering failed.")

    history.append({
        "hash": video_hash,
        "source": video.name,
        "output": output.name,
        "processed_at": datetime.now(timezone.utc).isoformat()
    })

    HISTORY.write_text(
        json.dumps(history, indent=2),
        encoding="utf-8"
    )

    print(f"SUCCESS: {output}")
    print("Video processing completed.")


if __name__ == "__main__":
    main()
