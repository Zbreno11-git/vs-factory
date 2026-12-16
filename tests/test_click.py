import numpy as np

from vs_factory.audio.click import build_vs_live, preroll_beat_samples

SR = 44100


def test_preroll_dois_compassos_120bpm():
    pos, P = preroll_beat_samples(SR, 120, 4, 2)
    assert len(pos) == 8 and P == 176400
    assert list(pos[:2]) == [0, 22050]


def test_vs_live_canais_e_pulsos():
    n = SR * 10
    base = np.zeros((n, 2))
    base[SR:, :] = 0.1 * np.sin(2 * np.pi * 60 * np.arange(n - SR) / SR)[:, None]
    beats = np.arange(0, 10, 0.5)
    vs, info = build_vs_live(base, SR, beats, beats[::4], 120, 4, 2)
    P = info["preroll_samples"]
    assert vs.shape == (P + n, 2)
    assert np.all(vs[:P, 0] == 0)                        # L mudo no pré-roll
    assert np.allclose(vs[P:, 0], base.mean(axis=1))     # L = base mono
    r = vs[:, 1]
    onsets = np.flatnonzero((np.abs(r[1:]) > 1e-4) & (np.abs(r[:-1]) <= 1e-4))
    assert len(onsets) >= 8 + len(beats) - 1
    assert onsets.max() < len(r)                          # nada além do fim


def test_count_only_sem_pulsos_na_musica():
    n = SR * 4
    vs, info = build_vs_live(np.zeros((n, 2)), SR, [0.0, 0.5, 1.0], [], 120, 4, 1, count_only=True)
    assert np.abs(vs[info["preroll_samples"]:, 1]).max() == 0
