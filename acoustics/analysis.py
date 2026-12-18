import numpy as np
from scipy.signal import find_peaks, spectrogram


def spectrum(samples, rate):
    if len(samples) < 4:
        raise ValueError('Выберите хотя бы четыре отсчёта.')
    
    window = np.hanning(len(samples))
    centered = samples - np.mean(samples)
    amplitudes = np.abs(np.fft.rfft(centered * window)) * 2 / window.sum()
    amplitudes[0] = 0

    if len(samples) % 2 == 0:
        amplitudes[-1] /= 2

    frequencies = np.fft.rfftfreq(len(samples), 1 / rate)

    return frequencies, amplitudes


def peak_indices(amplitudes):
    if amplitudes.max() == 0:
        return []
    
    padded = np.append(amplitudes, 0)
    peaks, _ = find_peaks(padded, prominence=amplitudes.max() * 0.05)

    return sorted(peaks, key=lambda i: amplitudes[i], reverse=True)[:5]


def time_spectrum(samples, rate):
    size = min(512, len(samples))
    
    return spectrogram(samples, fs=rate, window='hann', nperseg=size,
                       noverlap=size // 2, scaling='spectrum', mode='magnitude')
