import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.io import wavfile

from acoustics import peak_indices, read_wav, spectrum, time_spectrum



class AnalyzerTests(unittest.TestCase):
    def test_two_fragments(self):
        path = Path(__file__).resolve().parents[1] / 'examples' / 'two_notes.wav'
        rate, samples = read_wav(path)

        for part, expected in [(samples[:rate], [440, 880]), (samples[rate:], [660])]:
            freq, amplitudes = spectrum(part, rate)
            np.testing.assert_allclose(freq[peak_indices(amplitudes)], expected, atol=1)


    def test_silence(self):
        _, amplitudes = spectrum(np.ones(100), 8000)
        self.assertEqual(peak_indices(amplitudes), [])


    def test_short_fragment(self):
        with self.assertRaises(ValueError):
            spectrum(np.zeros(3), 8000)


    def test_stereo_pcm(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'stereo.wav'
            data = np.array([[128, 255], [192, 0], [64, 0], [0, 0]], dtype=np.uint8)

            wavfile.write(path, 8000, data)
            rate, samples = read_wav(path)
            self.assertEqual(rate, 8000)
            np.testing.assert_allclose(samples, [0, 0.5, -0.5, -1])


    def test_bad_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'invalid.wav'
            path.write_bytes(b'wrong format')

            with self.assertRaises(ValueError):
                read_wav(path)


    def test_spectrogram(self):
        rate = 8192
        times = np.arange(rate) / rate
        samples = np.sin(2 * np.pi * 512 * times)
        
        frequencies, centers, levels = time_spectrum(samples, rate)
        self.assertGreater(len(centers), 1)
        np.testing.assert_allclose(frequencies[levels.argmax(axis=0)], 512)


if __name__ == '__main__':
    unittest.main()
