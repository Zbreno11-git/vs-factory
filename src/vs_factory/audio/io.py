"""Leitura/escrita de áudio em float e inspeção objetiva com FFprobe/FFmpeg."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf


def read(path: Path) -> tuple[np.ndarray, int]:
    """Áudio como float64 (N, C), sempre 2D."""
    x, sr = sf.read(str(path), dtype="float64", always_2d=True)
    return x, sr


def write_pcm16(path: Path, x_int16: np.ndarray, sr: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part.wav")
    sf.write(str(tmp), x_int16, sr, subtype="PCM_16")
    sf.read(str(tmp), frames=1)  # valida leitura antes de publicar
    tmp.replace(path)


def ffprobe(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    j = json.loads(out)
    a = next((s for s in j.get("streams", []) if s.get("codec_type") == "audio"), None)
    if a is None:
        raise ValueError("sem stream de áudio (HTML servido como áudio?)")
    fmt = j.get("format", {})
    return {
        "codec": a.get("codec_name"),
        "sample_rate": int(a["sample_rate"]) if a.get("sample_rate") else None,
        "channels": a.get("channels"),
        "duration_s": float(fmt["duration"]) if fmt.get("duration") else None,
        "bit_rate": int(fmt["bit_rate"]) if fmt.get("bit_rate") else None,
        "format": fmt.get("format_name"),
    }


def full_decode_ok(path: Path) -> tuple[bool, str]:
    """Rejeita arquivo truncado/corrompido por decodificação integral."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-f", "null", "-"],
                       capture_output=True, text=True)
    err = p.stderr.strip()
    return (p.returncode == 0 and not err), err[:300]
