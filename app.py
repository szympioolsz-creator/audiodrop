from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from fastapi.staticfiles import StaticFiles
import tempfile, subprocess, uuid, os, shutil

BASE = Path(__file__).resolve().parent
STATIC = BASE / "static"
MAX_BYTES = 250 * 1024 * 1024
ALLOWED = {
    ".mp4", ".mov", ".mkv", ".webm", ".avi", ".mp3", ".wav",
    ".m4a", ".aac", ".ogg", ".flac", ".opus", ".wma"
}
BITRATES = {"128", "192", "320"}

app = FastAPI(title="Audio Converter PWA")

@app.get("/api/health")
def health():
    return {"ok": True}

@app.post("/api/convert")
async def convert(file: UploadFile = File(...), bitrate: str = Form("192")):
    if bitrate not in BITRATES:
        raise HTTPException(400, "Nieprawidłowa jakość MP3.")
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(415, "Nieobsługiwany format pliku.")
    work = Path(tempfile.mkdtemp(prefix="audio-convert-"))
    source = work / ("input" + suffix)
    output = work / "converted.mp3"
    try:
        size = 0
        with source.open("wb") as dest:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(413, "Plik jest większy niż 250 MB.")
                dest.write(chunk)

        command = [
            "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
            "-y", "-i", str(source), "-vn", "-codec:a", "libmp3lame",
            "-b:a", f"{bitrate}k", "-ar", "44100", "-map_metadata", "0",
            str(output)
        ]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=900)
        except FileNotFoundError:
            raise HTTPException(500, "Nie znaleziono FFmpeg. Zainstaluj FFmpeg na serwerze.")
        except subprocess.TimeoutExpired:
            raise HTTPException(408, "Konwersja trwała zbyt długo.")
        if result.returncode != 0 or not output.exists() or output.stat().st_size == 0:
            detail = (result.stderr or "Nie udało się przekonwertować pliku.")[-1200:]
            raise HTTPException(422, detail)

        download_name = Path(file.filename or "audio").stem
        safe_name = "".join(c for c in download_name if c.isalnum() or c in " ._-")[:80].strip() or "audio"
        return FileResponse(
            output, media_type="audio/mpeg",
            filename=f"{safe_name}.mp3",
            background=BackgroundTask(shutil.rmtree, work, ignore_errors=True)
        )
    finally:
        await file.close()
        # Successful responses clean up after streaming via BackgroundTask.
        # If an exception occurs before FileResponse is returned, clean now.
        if not output.exists():
            shutil.rmtree(work, ignore_errors=True)

# Serve the PWA
app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
