"""CLI `vs`. Saída JSON em stdout para automação; mensagens em stderr."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import load_settings
from .ops import Ops


def _p(obj) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False, default=str))


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="vs", description="VS Factory: bases de bateria e baixo para palco")
    ap.add_argument("--data-dir", help="pasta de dados (padrão: VS_DATA_DIR)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="diagnóstico do ambiente (sem revelar segredos)")
    p = sub.add_parser("import", help="importa CSV, texto 'Artista - Título' ou setlist.md")
    p.add_argument("--file", required=True, type=Path)
    p.add_argument("--set")
    sub.add_parser("coverage", help="cobertura de fontes e missing_sources.csv")
    p = sub.add_parser("add-source", help="vincula um arquivo local a uma gravação")
    p.add_argument("--recording", required=True)
    p.add_argument("--file", required=True, type=Path)
    p.add_argument("--provenance", default="local")
    p = sub.add_parser("separate", help="obtém bateria e baixo (mvsep | msst_local | import)")
    p.add_argument("--recording", required=True)
    p.add_argument("--provider", default="msst_local", choices=["msst_local", "mvsep", "import"])
    p.add_argument("--drums", type=Path)
    p.add_argument("--bass", type=Path)
    p = sub.add_parser("mix", help="nova revisão de mix reaproveitando os stems")
    p.add_argument("--recording", required=True)
    p.add_argument("--base", type=int, help="revisão base (ex.: 1)")
    p.add_argument("--drums-db", type=float)
    p.add_argument("--bass-db", type=float)
    p.add_argument("--relative", action="store_true", help="ganhos relativos à revisão base")
    p.add_argument("--semitones", type=float, help="transpõe só o baixo (ex.: -2); bateria intocada")
    p.add_argument("--request-id")
    p = sub.add_parser("grid", help="grade de batidas (Beat This! na mix original) com nota de confiança")
    p.add_argument("--recording", required=True)
    p.add_argument("--bpm", type=float, help="andamento informado: escolhe o nível da grade (ex.: 50 para 12/8 lento)")
    p.add_argument("--beats-per-bar", type=int, help="tempos por compasso informados")
    p.add_argument("--confirmar", action="store_true", help="marca a grade como conferida de ouvido")
    p.add_argument("--redetectar", action="store_true", help="roda o detector de novo em vez de reaproveitar")
    p = sub.add_parser("click-check", help="música original + click da grade, para conferir de ouvido")
    p.add_argument("--recording", required=True)
    p = sub.add_parser("live", help="gera vs_live.wav (L base mono, R click) e click.wav")
    p.add_argument("--recording", required=True)
    p.add_argument("--revision", type=int, required=True)
    p.add_argument("--bars", type=int, default=2)
    p.add_argument("--beats-per-bar", type=int, help="padrão: o da grade")
    p.add_argument("--bpm", type=float, help="BPM do pré-roll (padrão: início da grade)")
    p.add_argument("--count-only", action="store_true")
    sub.add_parser("status")
    p = sub.add_parser("review")
    p.add_argument("--recording", required=True)
    return ap


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    ops = Ops(load_settings(a.data_dir))
    try:
        if a.cmd == "doctor":
            _p(ops.doctor())
        elif a.cmd == "import":
            _p(ops.import_list(a.file, a.set))
        elif a.cmd == "coverage":
            _p(ops.coverage())
        elif a.cmd == "add-source":
            _p(ops.add_source(a.recording, a.file, a.provenance))
        elif a.cmd == "separate":
            _p(ops.separate(a.recording, a.provider, a.drums, a.bass))
        elif a.cmd == "mix":
            _p(ops.mix(a.recording, a.drums_db, a.bass_db, a.base, a.relative, a.request_id, a.semitones))
        elif a.cmd == "grid":
            _p(ops.grid(a.recording, a.bpm, a.beats_per_bar, a.confirmar, a.redetectar))
        elif a.cmd == "click-check":
            _p(ops.click_check(a.recording))
        elif a.cmd == "live":
            _p(ops.live(a.recording, a.revision, a.bars, a.beats_per_bar, a.bpm, a.count_only))
        elif a.cmd == "status":
            _p(ops.status())
        elif a.cmd == "review":
            _p(ops.review(a.recording))
    except (KeyError, ValueError, RuntimeError, OSError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
