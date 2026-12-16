"""Hashes, JSON canônico, escrita atômica e caminhos seguros."""
from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
from pathlib import Path


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while b := fh.read(chunk):
            h.update(b)
    return h.hexdigest()


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def key_of(obj) -> str:
    """Chave estável de operação (separação, render) sobre JSON canônico."""
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()[:24]


def atomic_write_bytes(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    os.replace(tmp, dest)


def atomic_write_json(dest: Path, obj) -> None:
    atomic_write_bytes(dest, (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def safe_name(text: str, maxlen: int = 80) -> str:
    """Nome de arquivo seguro no Windows: sem acentos problemáticos, reservados ou caracteres inválidos."""
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    t = re.sub(r"[^A-Za-z0-9._ -]+", "", t).strip(" .") or "sem-nome"
    t = re.sub(r"\s+", " ", t)[:maxlen]
    return f"_{t}" if t.lower().split(".")[0] in _RESERVED else t


def within(root: Path, target: Path) -> Path:
    """Garante que o destino resolvido fica dentro da raiz prevista."""
    r, t = root.resolve(), target.resolve()
    if r != t and r not in t.parents:
        raise ValueError(f"caminho fora da raiz de dados: {t}")
    return t


def norm_text(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()
