"""Avaliação objetiva com a montagem MVSEP_Teste_Bateria_Baixo.wav (spec 03 §7.1).

A montagem tem, para cada uma de 4 músicas, 8 s de bateria solo, 8 s de baixo solo e 8 s da soma no MESMO ponto
musical (ganho comum 0,63, fades de 10 ms). Separando a montagem inteira, o trecho da soma pode ser comparado com os
solos correspondentes: isso dá um SDR real por música, coisa que uma faixa comum sem referência não oferece.

Uso: python scripts/avaliar_montagem.py MONTAGEM.wav DRUMS_EST.wav BASS_EST.wav [saida.json]
"""
from __future__ import annotations

import json
import sys

import numpy as np
import soundfile as sf

SONGS = ["Hello Hello", "I Get Wet", "In The Street", "Stay Alive (instrumental)"]
EDGE = 0.05  # ignora 50 ms nas bordas (fades de 10 ms da montagem)


def sdr(ref: np.ndarray, est: np.ndarray) -> float:
    num = np.sum(ref ** 2)
    den = np.sum((ref - est) ** 2)
    return float(10 * np.log10(max(num, 1e-12) / max(den, 1e-12)))


def db_rel(x: np.ndarray, ref: np.ndarray) -> float:
    return float(10 * np.log10(max(np.sum(x ** 2), 1e-12) / max(np.sum(ref ** 2), 1e-12)))


def main(mont: str, de: str, be: str, out: str | None = None) -> dict:
    x, sr = sf.read(mont, dtype="float64", always_2d=True)
    d, sr_d = sf.read(de, dtype="float64", always_2d=True)
    b, sr_b = sf.read(be, dtype="float64", always_2d=True)
    assert sr == sr_d == sr_b, "taxas diferentes"
    n = min(len(x), len(d), len(b))
    x, d, b = x[:n], d[:n], b[:n]
    L = int(round((8 - 2 * EDGE) * sr))  # comprimento fixo: todos os trechos comparados têm o mesmo número de amostras

    def seg(a, t0, _t1):
        i0 = int(round((t0 + EDGE) * sr))
        return a[i0: i0 + L]
    rows = []
    for i, name in enumerate(SONGS):
        t = 24 * i
        ref_d, ref_b, mix = seg(x, t, t + 8), seg(x, t + 8, t + 16), seg(x, t + 16, t + 24)
        est_d, est_b = seg(d, t + 16, t + 24), seg(b, t + 16, t + 24)
        rows.append({
            "musica": name,
            "sdr_bateria_db": round(sdr(ref_d, est_d), 2),
            "sdr_baixo_db": round(sdr(ref_b, est_b), 2),
            "sdr_soma_db": round(sdr(mix, est_d + est_b), 2),
            # vazamento: o que o separador põe no stem errado quando a entrada é um solo
            "baixo_no_trecho_de_bateria_solo_db": round(db_rel(seg(b, t, t + 8), ref_d), 1),
            "bateria_no_trecho_de_baixo_solo_db": round(db_rel(seg(d, t + 8, t + 16), ref_b), 1),
        })
    res = {"sr": sr, "amostras": n, "por_musica": rows,
           "mediana_sdr_bateria_db": round(float(np.median([r["sdr_bateria_db"] for r in rows])), 2),
           "mediana_sdr_baixo_db": round(float(np.median([r["sdr_baixo_db"] for r in rows])), 2),
           "nota": "Referência = solos estimados pelo SC-Former Medium do MVSEP (não são multitracks de estúdio). "
                   "Mede concordância com o resultado que o Breno aprovou na escuta."}
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=2, ensure_ascii=False)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return res


if __name__ == "__main__":
    main(*sys.argv[1:5])
