import numpy as np
import pytest

from vs_factory.audio.loudness import measure, plan_gain
from vs_factory.audio.render import quantize_pcm16, render_mix


def proj_db(mix, ref):
    return 20 * np.log10(np.dot(mix.ravel(), ref.ravel()) / np.dot(ref.ravel(), ref.ravel()))


def test_protocolo_sintetico_spec03(tone):
    d, b = tone(880), tone(110)
    m = render_mix(d, b, 0.0, -1.5)
    q = quantize_pcm16(m).astype(np.float64) / 32768
    assert abs(proj_db(q, d)) < 1e-3
    assert abs(proj_db(q, b) + 1.5) < 1e-3
    assert q.shape == (44100, 2)
    assert np.abs(q[:4410]).max() == 0 and np.abs(q[39690:]).max() == 0


def test_quantizacao_recusa_saturacao():
    with pytest.raises(ValueError):
        quantize_pcm16(np.full((10, 2), 1.2))


def test_stems_formatos_diferentes():
    with pytest.raises(ValueError):
        render_mix(np.zeros((10, 2)), np.zeros((11, 2)))


def test_plan_gain_caso_hello_hello():
    assert plan_gain(-18.47, 1.43) == (-3.03, True)
    assert plan_gain(-12.40, 1.00) == (-5.6, False)


@pytest.mark.parametrize("v", [float("nan"), float("-inf")])
def test_plan_gain_nao_finito(v):
    with pytest.raises(ValueError):
        plan_gain(v, -3.0)


def test_medidor_ffmpeg_seno_conhecido():
    sr = 44100
    t = np.arange(sr * 10) / sr
    x = 0.5 * np.sin(2 * np.pi * 997 * t)
    m = measure(np.stack([x, x], 1), sr)
    # seno 997 Hz de pico 0,5 em estéreo: ~ -6,0 dBTP e ~ -6,0 LUFS (K-weighting ~0 dB em 1 kHz, +3 dB por 2 canais)
    assert abs(m["true_peak_dbtp"] + 6.02) < 0.1
    assert abs(m["integrated_lufs"] + 6.0) < 0.3
