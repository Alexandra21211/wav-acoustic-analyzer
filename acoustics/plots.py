import numpy as np



def draw_wave(axis, samples, rate):
    times = np.arange(len(samples)) / rate
    
    axis.plot(times, samples, linewidth=0.7)
    axis.set(xlabel='Время, с', ylabel='Амплитуда',
             title='Выделите фрагмент мышью', xlim=(0, len(samples) / rate))


def draw_spectrum(axis, frequencies, amplitudes, peaks):
    axis.plot(frequencies, amplitudes, linewidth=1)
    axis.scatter(frequencies[peaks], amplitudes[peaks], color='tab:orange')
    axis.set(title='Амплитудный спектр', xlabel='Частота, Гц', ylabel='Амплитуда')


def draw_spectrogram(axis, frequencies, times, levels, start, stop, rate):

    if len(times) == 1:
        axis.imshow(levels, aspect='auto', origin='lower',
                    extent=(start, stop, 0, rate / 2))
    else:
        axis.pcolormesh(start + times, frequencies, levels, shading='nearest')

    axis.set(title='Спектрограмма', xlabel='Время, с', ylabel='Частота, Гц')
