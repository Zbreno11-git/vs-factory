"""Transposição só do baixo (D13). Bateria não tem altura definida e fica intocada.
Motor: Rubber Band R2 pelo filtro do FFmpeg, configuração 'crisp' (preserva o ataque). Comparação de 17/12 em
Tennessee Whiskey ±4 st: tremido +0,5/+0,9 dB, ataque ±0,9 dB; 'long/smooth' perdeu até 4 dB de ataque e atrasou
~20 ms; Signalsmith Stretch perdeu 3,6–6,8 dB de ataque. O atraso residual (±4 ms medidos) é compensado aqui."""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from scipy.signal import butter, correlate, sosfiltfilt

PITCH_ENGINE = "rubberband-r2-crisp-1"
RB_OPTS = "tempo=1:transients=crisp:detector=percussive:window=standard:phase=laminar:pitchq=quality:channels=together"
MAX_SEMITONES = 7


def rubberband_shift(src: Path, dst: Path, semitones: float) -> None:
    if not -MAX_SEMITONES <= semitones <= MAX_SEMITONES:
        raise ValueError(f"transposição fora do limite de ±{MAX_SEMITONES} semitons")
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(src), "-af",
                    f"rubberband=pitch={2 ** (semitones / 12):.8f}:{RB_OPTS}", "-c:a", "pcm_f32le", str(tmp)], check=True)
    tmp.replace(dst)


def _onset_env(x: np.ndarray, sr: int, hop: int) -> np.ndarray:
    sos = butter(4, [40, 2000], "bandpass", fs=sr, output="sos")
    y = sosfiltfilt(sos, x.mean(axis=1))
    n = len(y) // hop
    e = np.sqrt((y[: n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
    return np.maximum(np.diff(e), 0)


def measure_lag(ref: np.ndarray, x: np.ndarray, sr: int, max_ms: float = 60.0) -> int:
    """Atraso de x em relação a ref, em amostras (positivo = x atrasado). Busca limitada a ±max_ms para não
    confundir com o pulso seguinte da música; resolução de 1 ms refinada no pico."""
    hop = max(1, sr // 1000)
    a, b = _onset_env(ref, sr, hop), _onset_env(x, sr, hop)
    n = min(len(a), len(b))
    c = correlate(b[:n], a[:n], "full")
    mid = n - 1
    w = int(max_ms)
    win = c[mid - w: mid + w + 1]
    return int((np.argmax(win) - w) * hop)


def align(x: np.ndarray, lag: int) -> np.ndarray:
    """Desloca x em -lag amostras mantendo o comprimento (zeros nas bordas)."""
    if lag == 0:
        return x
    y = np.zeros_like(x)
    if lag > 0:
        y[:-lag] = x[lag:]
    else:
        y[-lag:] = x[:lag]
    return y
