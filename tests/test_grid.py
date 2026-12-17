import numpy as np
import pytest

from vs_factory.grid import summarize


def g(beats, downs, **kw):
    return summarize(np.asarray(beats), np.asarray(downs), "teste", "0", **kw)


def test_troca_de_nivel_no_meio_volta_para_um_nivel_so():
    # 120 BPM; de 20 s a 40 s o detector marca colcheias; de 50 s a 60 s perde metade dos tempos
    p = 0.5
    b = list(np.arange(0, 20, p)) + list(np.arange(20, 40, p / 2)) + list(np.arange(40, 50, p)) \
        + list(np.arange(50, 60, 2 * p)) + list(np.arange(60, 80, p))
    r = g(b, b[::4])
    iv = np.diff(r["beats"])
    assert abs(r["bpm"] - 120) < 1
    assert iv.max() < 1.2 * p and iv.min() > 0.8 * p
    assert r["confianca"]["nivel"] in ("media", "baixa") and r["confianca"]["puladas"] > 20


def test_aceleracao_real_passa():
    t, b = 0.0, []
    for k in range(240):                       # 100 → ~120 BPM aos poucos
        b.append(t); t += 60 / (100 + 20 * k / 239)
    r = g(b, b[::4])
    assert r["bpm_inicio"] < 103 and r["bpm_fim"] > 116
    assert r["confianca"]["puladas"] == 0 and r["confianca"]["inseridas"] == 0


def test_doze_por_oito_sugere_pulso_e_aceita_correcao():
    b = list(np.arange(0, 60, 0.4))           # 150 colcheias por minuto, compasso de 6
    r = g(b, b[::6])
    assert r["beats_por_compasso"] == 6 and r["alternativas_bpm"][0] == 50.0
    assert any("12/8" in m for m in r["confianca"]["motivos"])
    c = g(b, b[::6], bpm_hint=50, beats_per_bar=4, confirmed=True)
    assert abs(c["bpm"] - 50) < 0.5 and c["beats_por_compasso"] == 4
    assert np.allclose(np.diff(c["downbeats"]), 4 * 1.2) and c["confianca"]["nivel"] == "confirmada"


def test_grade_limpa_tem_confianca_alta():
    b = list(np.arange(0, 60, 0.5))
    r = g(b, b[::4])
    assert r["confianca"]["nivel"] == "alta" and r["beats_por_compasso"] == 4


def test_poucas_batidas():
    with pytest.raises(ValueError):
        g([0, 1, 2], [0])


def test_nivel_que_cobre_mais_tempo_vence():
    # metade das batidas em colcheias, mas só 1/3 do tempo: o nível é o de semínima
    b = list(np.arange(0, 40, 0.6)) + list(np.arange(40, 60, 0.3)) + list(np.arange(60, 66, 0.6))
    assert abs(g(b, b[::4])["bpm"] - 100) < 1


def test_inicio_de_compasso_perdido_nao_derruba_o_compasso():
    b = list(np.arange(0, 60, 0.5))
    d = [x for i, x in enumerate(b[::4]) if i % 3]      # detector perde 1 de cada 3 inícios
    r = g(b, d)
    assert r["beats_por_compasso"] == 4 and r["confianca"]["compassos_consistentes_pct"] == 100.0
    assert len(r["downbeats"]) == 30


def test_compasso_quebrado_desloca_a_fase_e_erro_isolado_nao():
    b = list(np.arange(0, 60, 0.5))
    idx = list(range(0, 40, 4)) + [41] + list(range(44, 60, 4)) + list(range(62, 120, 4))   # erro isolado em 41; 2/4 em 60
    r = g(b, [b[i] for i in idx])
    assert r["beats_por_compasso"] == 4
    assert r["confianca"]["deslocamentos_de_compasso_s"] == [31.0]
    d = np.round(np.array(r["downbeats"]) / 0.5).astype(int)
    assert 40 in d and 41 not in d and 62 in d and 64 not in d and 66 in d  # 60→62 vira o compasso de 2


def test_inicios_de_compasso_no_trecho_dobrado_nao_viram_compasso_de_2():
    p = 0.5
    b = list(np.arange(0, 30, p)) + list(np.arange(30, 45, p / 2)) + list(np.arange(45, 75, p))
    d = list(np.arange(0, 30, 4 * p)) + list(np.arange(30, 45, 4 * p / 2)) + list(np.arange(46, 75, 4 * p))
    r = g(b, d)
    assert r["beats_por_compasso"] == 4 and abs(r["bpm"] - 120) < 1


def test_pulso_lento_parte_do_inicio_de_compasso():
    b = list(np.arange(0, 60, 0.4))            # colcheias de 12/8; primeiro compasso começa na 2ª colcheia
    d = b[1::12]
    c = g(b, d, bpm_hint=50, beats_per_bar=4)
    assert abs(c["beats"][1] - 0.4 - 1.2) < 1e-6 or abs(c["beats"][0] - 0.4) < 1e-6
    assert abs(c["downbeats"][0] - 0.4) < 1e-6 and abs(c["bpm"] - 50) < 0.5


def test_bpm_nao_sofre_degrau_de_20_ms():
    b = np.round(np.arange(0, 60, 60 / 171) / 0.02) * 0.02    # 171 BPM quantizado em quadros de 20 ms
    r = g(list(b), list(b[::4]))
    assert abs(r["bpm"] - 171) < 1 and abs(r["bpm_inicio"] - 171) < 6
