import numpy as np
import pytest
import soundfile as sf

SR = 44100


@pytest.fixture
def tone():
    def make(freq, n=SR, active=(4410, 39690), amp=3500 / 32768, ch=2):
        t = np.arange(n) / SR
        x = amp * np.sin(2 * np.pi * freq * t)
        x[: active[0]] = 0
        x[active[1]:] = 0
        return np.repeat(x[:, None], ch, axis=1)
    return make


@pytest.fixture
def write_wav(tmp_path):
    def w(name, x, subtype="PCM_16"):
        p = tmp_path / name
        sf.write(str(p), x, SR, subtype=subtype)
        return p
    return w
