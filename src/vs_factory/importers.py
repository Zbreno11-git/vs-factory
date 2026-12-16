"""Importação de repertório: CSV (vírgula ou ponto e vírgula, BOM, Exportify), texto 'Artista - Título' e setlist.md."""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from pathlib import Path

# cabeçalhos aceitos -> campo do contrato mínimo da spec 02
HEADER_MAP = {
    "artist": "artist", "artista": "artist", "artist name(s)": "artist",
    "title": "title", "titulo": "title", "título": "title", "musica": "title", "música": "title", "track name": "title",
    "version": "version", "versao": "version", "versão": "version",
    "album": "album", "album name": "album", "álbum": "album",
    "duration_ms": "duration_ms", "duration (ms)": "duration_ms", "track duration (ms)": "duration_ms",
    "isrc": "isrc", "source_ref": "source_ref", "set_name": "set_name", "set": "set_name",
    "position": "position", "posicao": "position", "posição": "position",
    "genre": "genre", "genero": "genre", "gênero": "genre",
    "track uri": "spotify_uri", "spotify id": "spotify_uri",
}


@dataclass
class Row:
    artist: str
    title: str
    version: str = ""
    album: str | None = None
    duration_ms: int | None = None
    isrc: str | None = None
    source_ref: str | None = None
    set_name: str | None = None
    position: int | None = None
    genre: str | None = None
    spotify_uri: str | None = None


@dataclass
class ImportResult:
    rows: list[Row] = field(default_factory=list)
    bad_lines: list[tuple[int, str]] = field(default_factory=list)


def parse_csv(text: str) -> ImportResult:
    text = text.lstrip("﻿")
    res = ImportResult()
    if not text.strip():
        return res
    first = text.splitlines()[0]
    delim = ";" if first.count(";") > first.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delim)
    cols = {h: HEADER_MAP.get((h or "").strip().lower()) for h in reader.fieldnames or []}
    for i, raw in enumerate(reader, start=2):
        d = {cols[k]: (v or "").strip() for k, v in raw.items() if k in cols and cols[k]}
        if not d.get("artist") or not d.get("title"):
            res.bad_lines.append((i, "artista e título são obrigatórios"))
            continue
        try:
            dur = int(float(d["duration_ms"])) if d.get("duration_ms") else None
            pos = int(d["position"]) if d.get("position") else None
        except ValueError:
            res.bad_lines.append((i, "duração ou posição não numérica"))
            continue
        # Exportify usa "A, B" para vários artistas: o primeiro é o principal
        res.rows.append(Row(artist=d["artist"], title=d["title"], version=d.get("version", ""), album=d.get("album") or None,
                            duration_ms=dur, isrc=d.get("isrc") or None, source_ref=d.get("source_ref") or None,
                            set_name=d.get("set_name") or None, position=pos, genre=d.get("genre") or None,
                            spotify_uri=d.get("spotify_uri") or None))
    return res


def parse_text(text: str) -> ImportResult:
    res = ImportResult()
    for i, line in enumerate(text.lstrip("﻿").splitlines(), start=1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        parts = re.split(r"\s+[-–—]\s+", s, maxsplit=1)
        if len(parts) != 2 or not all(p.strip() for p in parts):
            res.bad_lines.append((i, "linha ambígua: use 'Artista - Título'"))
            continue
        res.rows.append(Row(artist=parts[0].strip(), title=parts[1].strip()))
    return res


def parse_setlist_md(text: str) -> ImportResult:
    """Formato do setlist.md do Breno: '## Gênero (n)' seguido de tabela | Artista | Música |."""
    res = ImportResult()
    genre = None
    for i, line in enumerate(text.splitlines(), start=1):
        m = re.match(r"^##\s+(.+?)(?:\s+\(\d+\))?\s*$", line)
        if m:
            genre = m.group(1).strip()
            continue
        if genre and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 2 or cells[0].lower() in ("artista", "gênero") or set(cells[0]) <= set("-: "):
                continue
            res.rows.append(Row(artist=cells[0], title=cells[1], genre=genre))
    return res


def parse_file(path: Path) -> ImportResult:
    text = Path(path).read_text(encoding="utf-8-sig")
    suf = Path(path).suffix.lower()
    if suf == ".csv":
        return parse_csv(text)
    if suf == ".md":
        return parse_setlist_md(text)
    return parse_text(text)
