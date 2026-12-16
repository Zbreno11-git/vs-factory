from pathlib import Path

from vs_factory.importers import parse_csv, parse_setlist_md, parse_text


def test_csv_bom_semicolon_acentos_e_linha_ruim():
    txt = "﻿artista;título;set;posição\nBanda Exemplo;Maré Baixa;Sabado;1\n;Sem Artista;Sabado;2\nBanda Exemplo;Farol;Sabado;x\n"
    r = parse_csv(txt)
    assert [(x.artist, x.title, x.position) for x in r.rows] == [("Banda Exemplo", "Maré Baixa", 1)]
    assert [b[0] for b in r.bad_lines] == [3, 4]


def test_csv_exportify_headers():
    txt = "Track URI,Track Name,Artist Name(s),Album Name,Track Duration (ms),ISRC\nspotify:track:1,Hello,Adele,25,295000,GBBKS1500214\n"
    r = parse_csv(txt).rows[0]
    assert (r.title, r.artist, r.duration_ms, r.isrc, r.spotify_uri) == ("Hello", "Adele", 295000, "GBBKS1500214", "spotify:track:1")


def test_texto_livre_e_ambiguo():
    r = parse_text("Chris Stapleton - Tennessee Whiskey\nlinha sem separador\n")
    assert len(r.rows) == 1 and r.bad_lines[0][0] == 2


def test_setlist_real_876():
    p = Path("/mnt/project-files/setlist.md")
    if not p.exists():
        import pytest
        pytest.skip("setlist.md ausente")
    r = parse_setlist_md(p.read_text(encoding="utf-8"))
    assert len(r.rows) == 876
    assert {x.genre for x in r.rows} == {"Country & Folk", "Oldies (anos 50-70)", "Pop", "Rock", "Soul, Blues & Jazz"}
