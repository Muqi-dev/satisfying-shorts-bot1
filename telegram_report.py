import os
import re

import requests

LOG_PIPELINE = "generated/pipeline_log.txt"
LOG_SOCIAL = "generated/social_log.txt"
VIDEO = "generated/final.mp4"
INFO = "generated/info.txt"

ICONS = {"ok": "✅", "fail": "❌", "skip": "⏭️", "unknown": "⚠️"}


def env_text(name):
    return os.environ.get(name, "").strip()


def read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except Exception:
        return ""


def short(text, limit=250):
    return " ".join(str(text).split())[:limit]


def find_line(log, marker):
    for line in log.splitlines():
        if marker in line:
            return line
    return None


def after(line, marker):
    if marker in line:
        return line.split(marker, 1)[1].strip()
    return line.strip()


def read_info():
    info = read_text(INFO)
    title = ""
    material = ""
    match = re.search(r"TITLE:\n(.*?)\n", info)
    if match:
        title = match.group(1).strip()
    match = re.search(r"MATERIAL:\n(.*?)\n", info)
    if match:
        material = match.group(1).strip()
    return title, material


def last_line(log):
    lines = [line.strip() for line in log.splitlines() if line.strip()]
    if not lines:
        return "log khali hai, shayad run shuru hone se pehle hi fail hui"
    return lines[-1]


def youtube_status(pipe_log, has_video):
    line = find_line(pipe_log, "YouTube upload ho gayi.")
    if line:
        match = re.search(r"Video ID:\s*(\S+)\s+Privacy:\s*(\S+)", line)
        if match:
            return "ok", "https://youtube.com/shorts/" + match.group(1) + " (" + match.group(2) + ")"
        return "ok", "upload ho gayi"
    line = find_line(pipe_log, "YouTube upload fail hui:")
    if line:
        return "fail", short(after(line, "YouTube upload fail hui:"))
    if find_line(pipe_log, "YouTube secrets nahi mile"):
        return "skip", "YouTube secrets nahi mile"
    if not has_video:
        return "skip", "video nahi bani"
    return "unknown", "upload ka nateeja log mein nahi mila"


def social_status(log, ok_marker, fail_marker, skip_marker):
    if not log.strip():
        return "skip", "social step nahi chali (video nahi thi ya test run)"
    line = find_line(log, ok_marker)
    if line:
        return "ok", short(line)
    line = find_line(log, fail_marker)
    if line:
        return "fail", short(after(line, fail_marker))
    if skip_marker and find_line(log, skip_marker):
        return "skip", "secrets/key set nahi hain"
    if find_line(log, "TEST MODE"):
        return "skip", "test mode (Facebook/Instagram par post nahi hoti)"
    return "unknown", "log mein nateeja nahi mila"


def telegram_call(method, token, data, files=None):
    url = "https://api.telegram.org/bot" + token + "/" + method
    try:
        response = requests.post(url, data=data, files=files, timeout=180)
        if response.status_code != 200:
            print("Telegram HTTP", response.status_code, response.text[:200])
            return False
        return True
    except Exception as error:
        print("Telegram bhejne mein masla:", type(error).__name__)
        return False


def main():
    token = env_text("TELEGRAM_BOT_TOKEN")
    chat_id = env_text("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("TELEGRAM_BOT_TOKEN ya TELEGRAM_CHAT_ID nahi mila, report skip.")
        return

    pipe_log = read_text(LOG_PIPELINE)
    social_log = read_text(LOG_SOCIAL)
    has_video = os.path.exists(VIDEO)
    title, material = read_info()
    dry_run = "DRY RUN" in pipe_log

    lines = []
    header = "📊 Satisfying Shorts report"
    if dry_run:
        header = "🧪 TEST (dry run) - Satisfying Shorts report"
    lines.append(header)
    if title:
        lines.append("Title: " + title)
    if material:
        lines.append("Material: " + material)
    lines.append("")

    if not has_video:
        lines.append("❌ Video generation fail: " + short(last_line(pipe_log)))
        lines.append("")

    yt_state, yt_detail = youtube_status(pipe_log, has_video)
    lines.append(ICONS[yt_state] + " YouTube: " + yt_detail)

    fb_state, fb_detail = social_status(
        social_log, "Facebook Reel submit ho gayi", "Facebook par posting fail hui:", "Facebook secrets nahi mile"
    )
    lines.append(ICONS[fb_state] + " Facebook: " + fb_detail)

    ig_state, ig_detail = social_status(
        social_log, "Instagram Reel publish ho gayi", "Instagram par posting fail hui:", "Instagram secrets nahi mile"
    )
    lines.append(ICONS[ig_state] + " Instagram: " + ig_detail)

    tt_state, tt_detail = social_status(
        social_log, "TikTok post Buffer mein ban gayi", "TikTok par posting fail hui:", "BUFFER_API_KEY nahi mili"
    )
    if tt_state == "ok" and "(notification)" in social_log:
        tt_detail = "Buffer mein ban gayi, lekin NOTIFICATION mode: Buffer mobile app se khud publish karni hogi"
    elif tt_state == "ok" and find_line(social_log, "TEST MODE"):
        tt_detail = "sirf DRAFT bana (test)"
    lines.append(ICONS[tt_state] + " TikTok (Buffer): " + tt_detail)

    server = env_text("GITHUB_SERVER_URL")
    repo = env_text("GITHUB_REPOSITORY")
    run_id = env_text("GITHUB_RUN_ID")
    if server and repo and run_id:
        lines.append("")
        lines.append("Run: " + server + "/" + repo + "/actions/runs/" + run_id)

    message = "\n".join(lines)

    if has_video:
        caption = short((title or "Satisfying video") + ((" | " + material) if material else ""), 200)
        with open(VIDEO, "rb") as video_file:
            sent = telegram_call(
                "sendVideo",
                token,
                {"chat_id": chat_id, "caption": caption, "supports_streaming": "true"},
                {"video": video_file},
            )
        print("Telegram video:", "bhej di" if sent else "nahi gayi")

    sent = telegram_call("sendMessage", token, {"chat_id": chat_id, "text": message[:4000]})
    print("Telegram report:", "bhej di" if sent else "nahi gayi")


main()
