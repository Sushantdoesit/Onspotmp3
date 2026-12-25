import os
import re
import uuid
from pathlib import Path
from flask import Flask, jsonify, render_template, request, send_file
import yt_dlp

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DOWNLOAD_DIR = BASE_DIR / "downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)

DEFAULT_FFMPEG_BIN = (
    r"C:\Users\dell\AppData\Local\Microsoft\WinGet\Packages"
    r"\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full-build\bin"
)
FFMPEG_BIN = os.environ.get("FFMPEG_BIN") or (
    DEFAULT_FFMPEG_BIN if Path(DEFAULT_FFMPEG_BIN).exists() else None
)

YOUTUBE_URL_RE = re.compile(
    r"^https?://(www\.)?(youtube\.com/(watch\?v=|shorts/)|youtu\.be/)[\w\-]+",
    re.IGNORECASE,
)


def is_valid_youtube_url(url: str) -> bool:
    return bool(YOUTUBE_URL_RE.match(url.strip()))


def clean_error(exc: Exception) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", str(exc)).strip()


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/health")
def health():
    return jsonify({"status": "ok", "app": "OnSpotMP3"})


@app.post("/api/formats")
def formats():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not is_valid_youtube_url(url):
        return jsonify({"error": "Please paste a valid YouTube video, Shorts, or share link."}), 400

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "js_runtimes": {"deno": {}},
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        return jsonify({"error": f"Could not read video info: {clean_error(exc)}"}), 400

    return jsonify({
        "title": info.get("title") or "Untitled Audio",
        "duration": info.get("duration"),
        "uploader": info.get("uploader"),
        "bitrates": ["128", "192", "320"],
    })


@app.post("/api/download")
def download_mp3():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    bitrate = str(data.get("bitrate") or "192")
    if bitrate not in {"128", "192", "320"}:
        bitrate = "192"

    if not is_valid_youtube_url(url):
        return jsonify({"error": "Please paste a valid YouTube URL first."}), 400

    job_id = uuid.uuid4().hex[:10]
    out_template = str(DOWNLOAD_DIR / f"{job_id}.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": out_template,
        "quiet": True,
        "no_warnings": True,
        "js_runtimes": {"deno": {}},
        "remote_components": ["ejs:github"],
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": bitrate,
            }
        ],
    }
    if FFMPEG_BIN:
        ydl_opts["ffmpeg_location"] = FFMPEG_BIN

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except Exception as exc:
        for leftover in DOWNLOAD_DIR.glob(f"{job_id}.*"):
            leftover.unlink(missing_ok=True)
        return jsonify({"error": f"Conversion failed: {clean_error(exc)}"}), 500

    mp3_path = DOWNLOAD_DIR / f"{job_id}.mp3"
    if not mp3_path.exists():
        return jsonify({"error": "MP3 file was not created."}), 500

    safe_title = re.sub(r'[\\/:*?"<>|]+', "_", (info.get("title") or "audio")).strip()
    download_name = f"{safe_title or 'audio'}-{bitrate}kbps.mp3"
    return send_file(mp3_path, as_attachment=True, download_name=download_name)


if __name__ == "__main__":
    app.run(debug=True, port=5000)