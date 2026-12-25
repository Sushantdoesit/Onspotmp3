# OnSpotMP3

Local Flask web app that looks up YouTube video metadata and converts audio to MP3 (`128`, `192`, or `320` kbps) using `yt-dlp`, Deno, and FFmpeg.

## Stack
- Python / Flask
- `yt-dlp`
- Deno (JS runtime for YouTube challenge solving)
- FFmpeg (audio extraction and MP3 encoding)

## Setup (Windows)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
