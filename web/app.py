import base64
import math
import struct
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from matplotlib.figure import Figure
from starlette.concurrency import run_in_threadpool

from acoustics import peak_indices, read_wav, spectrum, time_spectrum
from acoustics.plots import draw_spectrogram, draw_spectrum


folder = Path(__file__).resolve().parent

app = FastAPI(docs_url=None, redoc_url=None)
app.mount('/static', StaticFiles(directory=folder / 'static'), name='static')

max_bytes = 8 * 1024 * 1024


@app.get('/')
def index():
    return FileResponse(folder / 'index.html')


@app.get('/demo.wav')
def demo():
    return FileResponse(folder.parent / 'examples' / 'two_notes.wav', media_type='audio/wav')


def render(figure):
    image = BytesIO()
    figure.savefig(image, format='png', dpi=110)

    return base64.b64encode(image.getvalue()).decode('ascii')


def analyze(data, start, stop, mode):
    try:
        rate, samples = read_wav(BytesIO(data))
    except (ValueError, EOFError, OSError, struct.error, IndexError, ZeroDivisionError) as error:
        raise HTTPException(422, 'Не удалось прочитать WAV-файл.') from error

    duration = len(samples) / rate

    if stop is None:
        stop = duration

    if not (0 <= start < stop <= duration):
        raise HTTPException(422, 'Проверьте начало и конец фрагмента.')
    
    first, last = round(start * rate), round(stop * rate)
    part = samples[first:last]

    if len(part) < 4:
        raise HTTPException(422, 'Выберите более длинный фрагмент.')
    if len(part) > 2_000_000:
        raise HTTPException(422, 'Фрагмент слишком длинный. Укажите более короткий интервал.')

    figure = Figure(figsize=(8, 4.7), layout='constrained')
    wave, result = figure.subplots(2, 1)

    step = math.ceil(len(samples) / 1400)
    blocks = samples[:len(samples) // step * step].reshape(-1, step)
    times = [i * step / rate for i in range(len(blocks))]

    low, high = blocks.min(axis=1).tolist(), blocks.max(axis=1).tolist()
    tail = samples[len(blocks) * step:]

    if len(tail):
        times.append(len(blocks) * step / rate)
        low.append(tail.min())
        high.append(tail.max())

    wave.fill_between(times, low, high, color='#267562')
    wave.plot(times, high, linewidth=0.65, color='#267562')
    wave.axvspan(start, stop, color='#e5ae46', alpha=0.23)
    wave.set(xlim=(0, duration), xlabel='Время, с', ylabel='Амплитуда', title='Сигнал')

    peaks = []

    if mode == 'spectrum':
        freq, amplitudes = spectrum(part, rate)
        indices = peak_indices(amplitudes)

        draw_spectrum(result, freq, amplitudes, indices)
        peaks = freq[indices].tolist()
    else:
        freq, times, levels = time_spectrum(part, rate)
        draw_spectrogram(result, freq, times, levels, start, stop, rate)

    return dict(image=render(figure), rate=rate, duration=duration, peaks=peaks)


@app.post('/analyze')
async def analyze_file(request: Request, start: float = 0, stop: float | None = None, mode: str = 'spectrum'):
    if mode not in ('spectrum', 'spectrogram'):
        raise HTTPException(422, 'Выберите доступный режим.')
    
    data = bytearray()

    async for chunk in request.stream():
        if len(data) + len(chunk) > max_bytes:
            raise HTTPException(413, 'Выберите WAV-файл размером до 8 МиБ.')
        data.extend(chunk)
        
    return await run_in_threadpool(analyze, data, start, stop, mode)
