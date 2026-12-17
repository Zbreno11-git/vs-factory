"""Servidor MCP fino (stdio) sobre as mesmas operações da CLI. Sem shell genérico; logs só em stderr.
Ferramentas iniciais da spec 02 §8: import, status, mix, review (plan/enqueue chegam com a fila)."""
from __future__ import annotations

from pathlib import Path

from .config import load_settings
from .ops import Ops


def build():
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP("vs-factory")
    ops = Ops(load_settings())

    @mcp.tool()
    def vs_import(relative_path: str, set_name: str | None = None) -> dict:
        """Importa uma lista (CSV, texto ou setlist.md) que está dentro da pasta de dados (inbox/)."""
        p = (ops.s.data_dir / relative_path).resolve()
        if ops.s.data_dir.resolve() not in p.parents:
            raise ValueError("caminho fora da pasta de dados")
        return ops.import_list(Path(p), set_name)

    @mcp.tool()
    def vs_status() -> dict:
        """Contagens de gravações, fontes, separações, revisões e sets."""
        return ops.status()

    @mcp.tool()
    def vs_mix(recording_id: str, request_id: str, drums_db: float | None = None, bass_db: float | None = None,
               base_revision: int | None = None, relative: bool = False, semitones: float | None = None) -> dict:
        """Cria (ou devolve, se o request_id já foi usado) uma revisão de mix com os stems existentes. Nunca chama o separador.
        semitones transpõe só o baixo (bateria intocada)."""
        return ops.mix(recording_id, drums_db, bass_db, base_revision, relative, request_id, semitones)

    @mcp.tool()
    def vs_grid(recording_id: str, bpm: float | None = None, beats_per_bar: int | None = None,
                confirm: bool = False) -> dict:
        """Grade de batidas com nota de confiança. bpm/beats_per_bar informados pelo Breno corrigem o nível e o
        compasso sem rodar o detector de novo; confirm só quando ele conferiu de ouvido."""
        return ops.grid(recording_id, bpm, beats_per_bar, confirm)

    @mcp.tool()
    def vs_review(recording_id: str) -> dict:
        """Revisões de uma gravação com ganhos, LUFS, pico verdadeiro e arquivo para ouvir."""
        return ops.review(recording_id)

    return mcp


def main() -> None:
    build().run()


if __name__ == "__main__":
    main()
