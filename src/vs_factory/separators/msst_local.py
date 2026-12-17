"""Separação local de custo zero via ZFTurbo Music-Source-Separation-Training em processo e ambiente separados.
Medido no Ryzen 7 7840HS: SC-Former Small ~32,6 s por 30 s de áudio em CPU (docs/estudos/02). É um modelo menor que o
SC-Former Medium do MVSEP: usar como reserva e para validar o encadeamento, não como substituto de qualidade."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def separate(src: Path, out_dir: Path, python: str, msst_dir: str, config: str, ckpt: str,
             model_type: str = "sc_former") -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vs_msst_") as td:
        inp = Path(td) / "in"
        store = Path(td) / "out"
        inp.mkdir()
        shutil.copy2(src, inp / f"input{src.suffix.lower()}")  # mantém a extensão real (FLAC, WAV)
        cmd = [python, str(Path(msst_dir) / "inference.py"), "--model_type", model_type, "--config_path", config,
               "--start_check_point", ckpt, "--input_folder", str(inp), "--store_dir", str(store)]
        t = time.time()
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=msst_dir)
        wall = time.time() - t
        if p.returncode != 0:
            raise RuntimeError(f"msst falhou rc={p.returncode}: {p.stderr[-400:]}")
        res = store / "input"
        for stem in ("drums", "bass"):
            f = res / f"{stem}.wav"
            if not f.is_file():
                raise RuntimeError(f"msst não produziu {stem}.wav")
            shutil.copy2(f, out_dir / f"{stem}.wav")
    return {"wall_s": round(wall, 1), "cmd": [Path(c).name if i < 2 else c for i, c in enumerate(cmd)]}
