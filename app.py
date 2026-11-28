import os, re, tempfile, shutil
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.background import BackgroundTask
from pydantic import BaseModel
import yt_dlp

app = FastAPI(title='AudioDrop')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['*'], allow_headers=['*'])
BASE = Path(__file__).parent

class ConvertRequest(BaseModel):
    url: str
    bitrate: str = '192'

def valid_youtube_url(raw):
    try:
        u = urlparse(raw.strip())
        host = (u.hostname or '').lower()
        if host not in {'youtube.com','www.youtube.com','m.youtube.com','youtu.be','www.youtube-nocookie.com'}:
            return False
        if host == 'youtu.be': return bool(u.path.strip('/'))
        if u.path == '/watch': return bool(parse_qs(u.query).get('v'))
        return bool(re.match(r'^/(shorts|live|embed)/[^/]+', u.path))
    except Exception:
        return False

import subprocess

@app.get('/api/health')
def health():
    result = subprocess.run(
        ['ffmpeg', '-version'],
        capture_output=True,
        text=True
    )
    return {
        'ok': True,
        'yt_dlp_version': yt_dlp.version.__version__,
        'ffmpeg_available': result.returncode == 0,
        'ffmpeg_version': result.stdout.splitlines()[0] if result.returncode == 0 else result.stderr[:200]
    }

@app.post('/api/convert-link')
def convert_link(req: ConvertRequest):
    url = req.url.strip()
    if not valid_youtube_url(url):
        raise HTTPException(400, 'Wklej prawidłowy link do filmu YouTube.')
    bitrate = req.bitrate if req.bitrate in {'128','192','320'} else '192'
    work = Path(tempfile.mkdtemp(prefix='audiodrop_'))
    try:
        opts = {
            'format': 'bestaudio/best', 'outtmpl': str(work / 'source.%(ext)s'),
            'noplaylist': True, 'quiet': True, 'no_warnings': True,
            'socket_timeout': 25, 'retries': 2, 'max_filesize': 250 * 1024 * 1024,
            'postprocessors': [{'key':'FFmpegExtractAudio','preferredcodec':'mp3','preferredquality':bitrate}],
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        files = list(work.glob('*.mp3'))
        if not files: raise RuntimeError('Nie udało się utworzyć pliku MP3.')
        out = files[0]
        return FileResponse(out, media_type='audio/mpeg', filename='audiodrop.mp3', background=BackgroundTask(shutil.rmtree, work, ignore_errors=True))
    except Exception as e:
        shutil.rmtree(work, ignore_errors=True)
        msg = str(e)
        if 'Sign in' in msg or 'bot' in msg.lower():
            msg = 'YouTube zablokował pobieranie tego filmu. Spróbuj ponownie później.'
        raise HTTPException(502, 'Nie udało się pobrać audio z YouTube: ' + msg[:350])

@app.get('/')
def index(): return FileResponse(BASE / 'static' / 'index.html')
@app.get('/manifest.webmanifest')
def manifest(): return FileResponse(BASE / 'static' / 'manifest.webmanifest', media_type='application/manifest+json')
@app.get('/sw.js')
def sw(): return FileResponse(BASE / 'static' / 'sw.js', media_type='application/javascript')

@app.get('/api/diagnose')
def diagnose(url: str):
    if not valid_youtube_url(url):
        raise HTTPException(400, 'Nieprawidłowy link YouTube.')

    opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
        'socket_timeout': 25,
        'retries': 1,
    }

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)

        formats = info.get('formats', [])
        audio_formats = [
            f for f in formats
            if f.get('acodec') not in (None, 'none')
        ]

        return {
            'ok': True,
            'title': info.get('title'),
            'extractor': info.get('extractor'),
            'formats_count': len(formats),
            'audio_formats_count': len(audio_formats),
        }

    except Exception as e:
        return {
            'ok': False,
            'error': str(e)[:500],
        }
