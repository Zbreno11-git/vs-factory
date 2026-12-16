"""Medição de loudness e pico verdadeiro com FFmpeg (medidor oficial: loudnorm JSON, 2 casas) e plano de ganho."""
from __future__ import annotations

import json
import re
import subprocess
from math import isfinite

import numpy as np


def measure(x: np.ndarray, sr: int) -> dict:
    """Mede LUFS integrado, true peak e LRA de um array float (N, C) sem quantizar (pipe f64le)."""
    if x.ndim == 1:
        x = x[:, None]
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-nostdin", "-f", "f64le", "-ar", str(sr), "-ac", str(x.shape[1]),
         "-i", "pipe:0", "-af", "loudnorm=I=-18:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
        input=np.ascontiguousarray(x, dtype="<f8").tobytes(), capture_output=True,
    )
    err = p.stderr.decode("utf-8", "replace")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    if p.returncode != 0 or not m:
        raise RuntimeError(f"loudnorm falhou: {err[-300:]}")
    j = json.loads(m.group(0))
    return {"integrated_lufs": float(j["input_i"]), "true_peak_dbtp": float(j["input_tp"]), "lra_lu": float(j["input_lra"]),
            "sample_peak_dbfs": float(20 * np.log10(max(np.abs(x).max(), 1e-12)))}


def plan_gain(integrated_lufs: float, true_peak_dbtp: float, target: float = -18.0, ceiling: float = -1.5):
    """Spec 02 §7.1: ganho comum limitado pelo teto com margem de 0,1 dB. Retorna (ganho_db, limitado_pelo_pico)."""
    if not all(isfinite(v) for v in (integrated_lufs, true_peak_dbtp, target, ceiling)):
        raise ValueError("Revisar áudio silencioso ou medição inválida")
    desired_db = target - integrated_lufs
    allowed_db = ceiling - 0.1 - true_peak_dbtp
    gain_db = min(desired_db, allowed_db)
    return round(gain_db, 2), desired_db > allowed_db
