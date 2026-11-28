const input = document.getElementById('fileInput');
const fileName = document.getElementById('fileName');
const button = document.getElementById('convertBtn');
const quality = document.getElementById('quality');
const message = document.getElementById('message');
const progressWrap = document.getElementById('progressWrap');
const progressBar = document.getElementById('progressBar');
const progressPct = document.getElementById('progressPct');
const progressText = document.getElementById('progressText');
const dropzone = document.getElementById('dropzone');
let selectedFile = null;

function setMessage(text, kind='') {
  message.textContent = text;
  message.className = `message ${kind}`;
}
function selectFile(file) {
  selectedFile = file || null;
  fileName.textContent = selectedFile ? `${selectedFile.name} (${(selectedFile.size/1024/1024).toFixed(1)} MB)` : 'Nie wybrano pliku';
  button.disabled = !selectedFile;
  setMessage('');
}
input.addEventListener('change', () => selectFile(input.files[0]));
['dragenter','dragover'].forEach(type => dropzone.addEventListener(type, e => {e.preventDefault();dropzone.style.borderColor='#a6f36b'}));
['dragleave','drop'].forEach(type => dropzone.addEventListener(type, e => {e.preventDefault();dropzone.style.borderColor=''}));
dropzone.addEventListener('drop', e => selectFile(e.dataTransfer.files[0]));

button.addEventListener('click', async () => {
  if (!selectedFile) return;
  button.disabled = true;
  progressWrap.hidden = false;
  progressBar.style.width = '0%';
  progressPct.textContent = '0%';
  progressText.textContent = 'Przesyłanie i konwersja…';
  setMessage('Nie zamykaj tej karty do zakończenia konwersji.');
  const data = new FormData();
  data.append('file', selectedFile);
  data.append('bitrate', quality.value);

  // XMLHttpRequest reports upload progress. The server-side conversion phase
  // is indeterminate, so the indicator pauses at 90% until the MP3 is ready.
  const xhr = new XMLHttpRequest();
  xhr.open('POST', '/api/convert');
  xhr.responseType = 'blob';
  xhr.upload.onprogress = e => {
    if (e.lengthComputable) {
      const pct = Math.min(90, Math.round(e.loaded/e.total*90));
      progressBar.style.width = `${pct}%`;
      progressPct.textContent = `${pct}%`;
      progressText.textContent = 'Przesyłanie pliku…';
    }
  };
  xhr.onload = () => {
    if (xhr.status >= 200 && xhr.status < 300) {
      progressBar.style.width = '100%';
      progressPct.textContent = '100%';
      progressText.textContent = 'Gotowe!';
      const disposition = xhr.getResponseHeader('Content-Disposition') || '';
      const match = disposition.match(/filename="?([^"]+)"?/i);
      const name = match ? match[1] : `${selectedFile.name.replace(/\.[^.]+$/, '')}.mp3`;
      const url = URL.createObjectURL(xhr.response);
      const a = document.createElement('a');
      a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
      setMessage('Plik MP3 został przygotowany i pobrany.', 'success');
    } else {
      xhr.response.text().then(t => {
        let detail = t;
        try { detail = JSON.parse(t).detail || t; } catch {}
        setMessage(detail || 'Wystąpił błąd konwersji.', 'error');
      });
      progressText.textContent = 'Nie udało się';
    }
    button.disabled = !selectedFile;
  };
  xhr.onerror = () => { setMessage('Błąd połączenia z serwerem.', 'error'); button.disabled = !selectedFile; };
  xhr.send(data);
});

if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => navigator.serviceWorker.register('/sw.js').catch(()=>{}));
}
