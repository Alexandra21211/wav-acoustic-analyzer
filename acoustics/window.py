import struct
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.widgets import SpanSelector

from .analysis import peak_indices, spectrum, time_spectrum
from .audio import read_wav
from .plots import draw_wave, draw_spectrum, draw_spectrogram



class Analyzer:
    def __init__(self, root):
        root.title('Акустический анализатор')
        self.root = root
        self.samples = None
        self.selector = None
        self.highlight = None
        self.show_map = tk.BooleanVar(root)
        self.status = tk.StringVar(root, 'Откройте WAV-файл для анализа.')

        bar = ttk.Frame(root, padding=8)
        bar.pack(fill='x')
        ttk.Button(bar, text='Открыть WAV', command=self.open_file).pack(side='left')
        ttk.Button(bar, text='Вся запись', command=self.select_all).pack(side='left', padx=8)
        ttk.Checkbutton(bar, text='Спектрограмма', variable=self.show_map,
                        command=self.draw_result).pack(side='left')

        figure = Figure(figsize=(8, 6), layout='constrained')

        self.wave, self.result = figure.subplots(2, 1)
        self.wave.set_title('Сигнал')
        self.result.set_title('Спектр')
        self.canvas = FigureCanvasTkAgg(figure, master=root)
        ttk.Label(root, textvariable=self.status, padding=8).pack(side='bottom', fill='x')
        self.canvas.get_tk_widget().pack(fill='both', expand=True)


    def open_file(self):
        filename = filedialog.askopenfilename(filetypes=[('Звуковые файлы WAV', '*.wav')])
        if filename:
            self.load(filename)


    def load(self, filename):
        try:
            rate, samples = read_wav(filename)
        except (OSError, ValueError, EOFError, struct.error) as error:
            messagebox.showerror('Ошибка чтения WAV', str(error), parent=self.root)
            return
        
        self.rate, self.samples = rate, samples

        if self.selector is not None:
            self.selector.disconnect_events()

        self.wave.clear()
        self.highlight = None

        draw_wave(self.wave, samples, rate)

        self.selector = SpanSelector(self.wave, self.select, 'horizontal', button=1)
        self.root.title('Акустический анализатор — ' + Path(filename).name)
        self.select_all()


    def select_all(self):
        if self.samples is not None:
            self.select(0, len(self.samples) / self.rate)


    def select(self, start, stop):
        first = max(0, round(start * self.rate))
        last = min(len(self.samples), round(stop * self.rate))

        if last - first < 4:
            self.status.set('Слишком короткий фрагмент. Выделите более длинный участок.')
            return
        
        self.first, self.last = first, last

        if self.highlight is not None:
            self.highlight.remove()

        self.highlight = self.wave.axvspan(first / self.rate, last / self.rate,
                                           color='tab:orange', alpha=0.2)
        self.draw_result()


    def draw_result(self):
        if self.samples is None:
            return
        
        part = self.samples[self.first:self.last]
        start = self.first / self.rate
        stop = self.last / self.rate
        self.result.clear()
        label = f'Фрагмент {start:.3f}–{stop:.3f} с'

        if self.show_map.get():
            freq, times, levels = time_spectrum(part, self.rate)
            draw_spectrogram(self.result, freq, times, levels, start, stop, self.rate)
        else:
            freq, amplitudes = spectrum(part, self.rate)
            peaks = peak_indices(amplitudes)
            draw_spectrum(self.result, freq, amplitudes, peaks)

            if peaks:
                label += '   Пики, Гц: ' + ', '.join(f'{freq[i]:.1f}' for i in peaks)
            else:
                label += '   Выраженных пиков нет.'
                
        self.status.set(label)
        self.canvas.draw_idle()
