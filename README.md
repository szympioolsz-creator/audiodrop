# Audio Converter PWA

Lekka aplikacja PWA do konwersji **wgranych plików audio/wideo** na MP3.
Konwersja odbywa się na serwerze przez FFmpeg, więc telefon wykonuje tylko
obsługę interfejsu i wysyłanie pliku.

> Aplikacja nie pobiera ani nie wyodrębnia audio z YouTube. Używaj jej do
> materiałów, do których masz prawa lub zgodę na konwersję.

## Wymagania
- Python 3.10+
- FFmpeg zainstalowany i dostępny w `PATH`
- Przeglądarka mobilna obsługująca PWA

## Uruchomienie lokalne

```bash
# Linux / macOS
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000

# Windows PowerShell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

Otwórz `http://localhost:8000`. Na telefonie w tej samej sieci Wi-Fi otwórz
`http://ADRES_IP_KOMPUTERA:8000`. Aby instalować PWA i korzystać z niej poza
localhost, wdroż ją pod adresem HTTPS.

## Instalacja FFmpeg
- Windows: `winget install Gyan.FFmpeg`
- macOS: `brew install ffmpeg`
- Debian/Ubuntu: `sudo apt install ffmpeg`

## Wdrożenie
Wdrożenie publiczne powinno używać HTTPS, limitów żądań i uwierzytelniania.
Nie wystawiaj serwera bezpośrednio do internetu bez dodatkowej ochrony.
Wersja demonstracyjna ogranicza upload do 250 MB, sprawdza rozszerzenie
i usuwa pliki tymczasowe po konwersji.

## Struktura
- `app.py` – API i konwersja FFmpeg
- `static/` – PWA (HTML/CSS/JS, manifest, service worker)
