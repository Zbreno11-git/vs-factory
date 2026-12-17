"""Configuração por ambiente. Nenhum segredo é registrado: só a presença."""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    """Carrega .env simples (CHAVE=valor) sem sobrescrever o ambiente."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


@dataclass
class Settings:
    data_dir: Path
    mvsep_api_key: str | None = field(default=None, repr=False)
    mvsep_base: str = "https://mvsep.com/api"
    free_only: bool = True
    max_paid_credits: int = 0
    msst_python: str | None = None
    msst_dir: str | None = None
    msst_config: str | None = None
    msst_ckpt: str | None = None
    beat_ckpt: str | None = None
    rubberband_bin: str | None = None
    pitch_engine: str | None = None
    target_lufs: float = -18.0
    ceiling_dbtp: float = -1.5

    @property
    def db_path(self) -> Path:
        return self.data_dir / "catalog.sqlite3"

    def ensure_dirs(self) -> None:
        for sub in ("inbox", "sources", "separations", "renders", "sets", "tmp"):
            (self.data_dir / sub).mkdir(parents=True, exist_ok=True)

    def diagnostics(self) -> dict:
        """Diagnóstico sem revelar segredo (spec 02, ordem 0)."""
        return {
            "data_dir": str(self.data_dir),
            "mvsep_api_key_presente": bool(self.mvsep_api_key),
            "free_only": self.free_only,
            "max_paid_credits": self.max_paid_credits,
            "ffmpeg": shutil.which("ffmpeg"),
            "ffprobe": shutil.which("ffprobe"),
            "msst_configurado": all([self.msst_python, self.msst_dir, self.msst_config, self.msst_ckpt]),
            "beat_this_instalado": _has_module("beat_this"),
            "beat_ckpt_local": self.beat_ckpt,
            "rubberband_r3": bool(self.rubberband_bin and Path(self.rubberband_bin).exists()),
            "motor_de_tom": self.pitch_engine or ("r3-formant" if self.rubberband_bin else "r2"),
            "mcp_instalado": _has_module("mcp"),
            "espaco_livre_gb": round(shutil.disk_usage(self.data_dir if self.data_dir.exists() else Path.cwd()).free / 1e9, 1),
        }


def _has_module(name: str) -> bool:
    import importlib.util

    return importlib.util.find_spec(name) is not None


def load_settings(data_dir: str | Path | None = None) -> Settings:
    _load_dotenv(Path.cwd() / ".env")
    dd = Path(data_dir or os.environ.get("VS_DATA_DIR") or (Path.home() / "VSFactoryData")).expanduser()
    return Settings(
        data_dir=dd,
        mvsep_api_key=os.environ.get("MVSEP_API_KEY") or None,
        msst_python=os.environ.get("VS_MSST_PYTHON") or None,
        msst_dir=os.environ.get("VS_MSST_DIR") or None,
        msst_config=os.environ.get("VS_MSST_CONFIG") or None,
        msst_ckpt=os.environ.get("VS_MSST_CKPT") or None,
        beat_ckpt=os.environ.get("VS_BEAT_CKPT") or None,
        rubberband_bin=os.environ.get("VS_RUBBERBAND_BIN") or None,
        pitch_engine=os.environ.get("VS_PITCH_ENGINE") or None,
    )
