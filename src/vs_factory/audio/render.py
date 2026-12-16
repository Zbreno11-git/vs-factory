"""Render de referência em float64 (decisão D4: numpy é a referência; FFmpeg amix normalize=0 é verificação cruzada)."""
from __future__ import annotations

import numpy as np


def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def render_mix(drums: np.ndarray, bass: np.ndarray, drums_db: float = 0.0, bass_db: float = 0.0,
               common_db: float = 0.0) -> np.ndarray:
    """mix = (drums*g_d + bass*g_b) * g_comum. Entradas (N, C) com o mesmo formato. Sem clip."""
    if drums.shape != bass.shape:
        raise ValueError(f"stems com formato diferente: {drums.shape} vs {bass.shape}")
    for v in (drums_db, bass_db, common_db):
        if not np.isfinite(v):
            raise ValueError("ganho não finito")
    d = drums.astype(np.float64)
    b = bass.astype(np.float64)
    return (d * db_to_lin(drums_db) + b * db_to_lin(bass_db)) * db_to_lin(common_db)


def quantize_pcm16(x: np.ndarray, dither: bool = False, rng=None) -> np.ndarray:
    """Quantização única na última etapa. Recusa saturação: o ganho deve ser corrigido na fonte float."""
    y = x * 32768.0
    if dither:  # TPDF 1 LSB; nunca em canal que deve ficar em silêncio digital
        rng = rng or np.random.default_rng(0)
        y = y + rng.random(y.shape) - rng.random(y.shape)
    q = np.round(y)
    if (q > 32767).any() or (q < -32768).any():
        raise ValueError("pico acima de 0 dBFS na quantização: reduzir ganho comum")
    return q.astype(np.int16)
