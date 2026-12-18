import numpy as np
from scipy.io import wavfile


def read_wav(filename):
    rate, samples = wavfile.read(filename)
    
    if rate <= 0 or len(samples) < 4:
        raise ValueError('В записи недостаточно данных.')

    if samples.ndim == 2:
        samples = samples[:, 0]

    values = samples.astype(float)

    if samples.dtype == np.uint8:
        values = (values - 128) / 128
    elif np.issubdtype(samples.dtype, np.signedinteger):
        values /= -float(np.iinfo(samples.dtype).min)

    if not np.isfinite(values).all():
        raise ValueError('В записи есть некорректные отсчёты.')
    
    return rate, values
