"""Grade musical com Beat This! (MIT, SHA b95c8ab). Rodar na mix original ou na soma; nunca no baixo solo.
Resolução do modelo: 20 ms. Downbeat precisa de confirmação humana antes de acentuar no palco (docs/estudos/03)."""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np

BEAT_THIS_SHA = "b95c8ab0c58c2d9fcfd40508ae8dffbc05ac4f5c"
FINAL0_SHA256_PREFIX = "8c328b45"  # final0: 81.058.141 bytes; hash completo em docs/estudos/03


def detect(audio_path: Path, checkpoint: str | None = None) -> dict:
    try:
        from beat_this.inference import File2Beats
    except ImportError as e:  # extra opcional
        raise RuntimeError("Beat This! não instalado: uv sync --extra grid") from e
    t = time.time()
    f2b = File2Beats(checkpoint_path=checkpoint or "final0", device="cpu", dbn=False)
    t_load = time.time() - t
    t = time.time()
    beats, downbeats = f2b(str(audio_path))
    t_inf = time.time() - t
    return summarize(np.asarray(beats, float), np.asarray(downbeats, float),
                     source="beat_this", version=BEAT_THIS_SHA, timing={"load_s": round(t_load, 2), "infer_s": round(t_inf, 2)})


def summarize(beats: np.ndarray, downbeats: np.ndarray, source: str, version: str, timing: dict | None = None,
              jump_ratio: float = 0.25) -> dict:
    iv = np.diff(beats)
    bpm = float(60.0 / np.median(iv)) if iv.size else None
    flags = []
    if iv.size:
        med = np.median(iv)
        for i in np.flatnonzero(np.abs(iv - med) > jump_ratio * med):
            flags.append({"t": round(float(beats[i]), 3), "tipo": "salto_de_intervalo", "intervalo_s": round(float(iv[i]), 3)})
    # compasso indicativo: mediana de batidas entre downbeats
    bpb = None
    if downbeats.size >= 2:
        counts = [int(((beats >= a) & (beats < b)).sum()) for a, b in zip(downbeats[:-1], downbeats[1:])]
        bpb = int(np.median(counts)) if counts else None
    return {
        "source": source, "version": version, "timing": timing or {},
        "beats": [round(float(b), 4) for b in beats], "downbeats": [round(float(d), 4) for d in downbeats],
        "bpm_mediana": round(bpm, 2) if bpm else None, "beats_por_compasso": bpb,
        "alertas": flags, "downbeat_confirmado": False, "correcoes": [],
    }
