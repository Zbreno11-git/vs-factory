import shutil
import subprocess

import numpy as np
import pytest
import soundfile as sf

from vs_factory.audio.pitch import align, measure_lag, rubberband_shift

SR = 44100
has_rb = shutil.which("ffmpeg") and "rubberband" in subprocess.run(
    ["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
pytestmark = pytest.mark.skipif(not has_rb, reason="FFmpeg sem filtro rubberband")


def plucks(freq, n=SR * 6):
    x = np.zeros(n)
    t = np.arange(SR // 2) / SR
    note = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.15)
    for k in range(SR // 2, n - SR, SR // 2):
        x[k:k + len(note)] += note
    return np.stack([x, x], 1) * 0.4


def mean_hz(x, lo=50.0, hi=200.0):
    """Frequência média ponderada pela energia na faixa da fundamental.

    O pico do espectro não serve: o phase vocoder modula levemente a frequência de um tom puro
    (±3 Hz em torno do alvo), e o argmax cai em qualquer ponto dessa faixa (ERROS.md, classe 1).
    """
    sp = np.abs(np.fft.rfft(x.mean(1))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = (f > lo) & (f < hi)
    return float((sp[m] * f[m]).sum() / sp[m].sum())


def cents(a, b):
    return 1200 * np.log2(a / b)


@pytest.mark.parametrize("st", [-4, -2, 4])
def test_transposicao_mantem_duracao_nota_e_sincronia(tmp_path, st):
    src = tmp_path / "bass.wav"
    sf.write(str(src), plucks(110.0), SR, subtype="FLOAT")
    dst = tmp_path / "bass_shift.wav"
    rubberband_shift(src, dst, st)
    x0, _ = sf.read(str(src), always_2d=True)
    y, _ = sf.read(str(dst), always_2d=True)
    assert y.shape == x0.shape
    assert abs(cents(mean_hz(y), 110 * 2 ** (st / 12))) < 50  # meio semitom: separa tons vizinhos
    lag = measure_lag(x0, y, SR)
    assert abs(measure_lag(x0, align(y, lag), SR)) <= 44  # sincronia dentro de 1 ms após compensar


def test_limite_de_transposicao(tmp_path):
    with pytest.raises(ValueError):
        rubberband_shift(tmp_path / "x.wav", tmp_path / "y.wav", 12)


def test_align_desloca_sem_mudar_comprimento():
    x = np.zeros((10, 2)); x[5] = 1
    assert align(x, 2)[3, 0] == 1 and align(x, -2)[7, 0] == 1 and align(x, 2).shape == x.shape


def test_escolha_do_motor():
    from vs_factory.audio.pitch import ENGINES, engine_name
    assert engine_name(None, None) == ENGINES["r2"]
    assert engine_name(None, "rb.exe") == ENGINES["r3-formant"]
    assert engine_name("r3", "rb.exe") == ENGINES["r3"]
    with pytest.raises(ValueError):
        engine_name("r3", None)
    with pytest.raises(ValueError):
        engine_name("r9", "rb.exe")
