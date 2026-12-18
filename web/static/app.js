const byId = id => document.getElementById(id);
let recording;
let playerUrl;
let version = 0;

async function showResult() {
  if (!recording) return;
  const current = ++version;
  const query = new URLSearchParams({start: byId('start').value, mode: byId('mode').value});
  if (byId('stop').value) query.set('stop', byId('stop').value);
  byId('run').disabled = true;
  byId('status').textContent = 'Идёт расчёт…';
  byId('peaks').hidden = true;
  byId('chart').hidden = true;
  try {
    const response = await fetch('/analyze?' + query, {method: 'POST', body: recording});
    const result = await response.json();
    if (current !== version) return;
    if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Проверьте параметры фрагмента.');
    byId('status').textContent = result.duration.toLocaleString('ru') + ' с · ' + result.rate.toLocaleString('ru') + ' Гц';
    byId('chart').src = 'data:image/png;base64,' + result.image;
    byId('chart').hidden = false;
    if (query.get('mode') === 'spectrum') {
      byId('peaks').textContent = result.peaks.length
        ? 'Пики, Гц: ' + result.peaks.map(f => f.toLocaleString('ru', {maximumFractionDigits: 1})).join(' · ')
        : 'Выраженных пиков нет.';
      byId('peaks').hidden = false;
    }
  } catch (error) {
    if (current === version) byId('status').textContent = error.message;
  } finally {
    if (current === version) byId('run').disabled = false;
  }
}

function openRecording(blob, name) {
  recording = blob;
  if (playerUrl) URL.revokeObjectURL(playerUrl);
  playerUrl = URL.createObjectURL(blob);
  byId('name').textContent = name;
  byId('player').src = playerUrl;
  byId('start').value = '0';
  byId('stop').value = '';
  showResult();
}

async function openDemo() {
  const current = ++version;
  try {
    const response = await fetch('/demo.wav');
    if (!response.ok) throw new Error('Не удалось загрузить пример.');
    const blob = await response.blob();
    if (current !== version) return;
    byId('file').value = '';
    openRecording(blob, 'Две ноты');
  } catch (error) {
    if (current === version) {
      byId('status').textContent = error.message;
      byId('run').disabled = false;
    }
  }
}

byId('file').onchange = event => {
  const file = event.target.files[0];
  if (file) openRecording(file, file.name);
};
byId('demo').onclick = openDemo;
byId('controls').onsubmit = event => {
  event.preventDefault();
  showResult();
};
openDemo();
