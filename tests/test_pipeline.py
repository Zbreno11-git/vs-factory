"""Caminho local completo sem rede: lista → fonte → stems importados → v1 → remix −1,5 dB (idempotente) → palco."""
import json

import numpy as np

from vs_factory.config import Settings
from vs_factory.ops import Ops

SR = 44100


def test_pipeline_local(tmp_path, write_wav):
    rng = np.random.default_rng(1)
    n = SR * 6
    t = np.arange(n) / SR
    kick = np.zeros(n)
    kick[SR::SR // 2] = 1.0
    drums = np.convolve(kick, np.exp(-np.arange(2000) / 200) * np.sin(2 * np.pi * 60 * np.arange(2000) / SR))[:n] * 0.6
    drums += 0.02 * rng.standard_normal(n) * (t > 1)
    bass = 0.3 * np.sin(2 * np.pi * 55 * t) * (t > 1)
    d2, b2 = np.stack([drums, drums], 1), np.stack([bass, bass], 1)
    src = write_wav("orig.wav", 0.5 * (d2 + b2))
    pd, pb = write_wav("drums.wav", d2, "FLOAT"), write_wav("bass.wav", b2, "FLOAT")
    lst = tmp_path / "lista.csv"
    lst.write_text("artist,title,set_name,position\nBanda Exemplo,Maré Baixa,Sabado,1\nBanda Exemplo,Farol,Sabado,2\n"
                   "Banda Exemplo,Maré Baixa,Domingo,4\n", encoding="utf-8")

    ops = Ops(Settings(data_dir=tmp_path / "data"))
    imp = ops.import_list(lst)
    assert imp["gravacoes_novas"] == 2 and imp["repetidas"] == 1
    rid = ops.recording_id("Banda Exemplo", "Maré Baixa")
    assert ops.coverage()["sem_fonte"] == 2

    ops.add_source(rid, src)
    s1 = ops.separate(rid, "import", pd, pb)
    assert s1["state"] == "done" and s1["new_remote_jobs"] == 0
    s2 = ops.separate(rid, "import", pd, pb)
    assert s2["reused"] and s2["new_remote_jobs"] == 0

    v1 = ops.mix(rid)
    assert v1["revision"] == 1 and v1["true_peak_dbtp"] <= -1.5 + 0.05
    v2 = ops.mix(rid, bass_db=-1.5, base_revision=1, relative=True, request_id="b07-r01-ajuste-01")
    assert v2["revision"] == 2 and v2["new_remote_jobs"] == 0 and v2["reused_stems"]
    again = ops.mix(rid, bass_db=-1.5, base_revision=1, relative=True, request_id="b07-r01-ajuste-01")
    assert again["revision"] == 2 and again.get("idempotent_replay")
    same_params = ops.mix(rid, bass_db=-1.5, drums_db=0.0)  # mesma receita sem request_id → mesma revisão
    assert same_params["revision"] == 2 and same_params["reused_render"]
    assert ops.cat.one("SELECT COUNT(*) n FROM separations")["n"] == 1

    # grade sintética (Beat This! é opcional) e saída de palco
    sha = ops.cat.one("SELECT selected_asset FROM recordings WHERE id=?", rid)[0]
    g = ops.s.data_dir / "analysis" / sha
    g.mkdir(parents=True)
    beats = list(np.arange(1.0, 6.0, 0.5))
    (g / "beats.json").write_text(json.dumps({"beats": beats, "downbeats": beats[::4], "downbeat_confirmado": True}))
    live = ops.live(rid, 2, preroll_bars=2)
    assert live["preroll_samples"] == 176400 and live["preroll_pulses"] == 8
    assert live["qc"]["L_mudo_no_preroll"] and live["qc"]["canais_independentes"]
    import shutil as _sh, subprocess as _sp
    if _sh.which("ffmpeg") and "rubberband" in _sp.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout:
        t1 = ops.mix(rid, semitones=-2, request_id="tom-1")
        assert t1["revision"] == 3 and t1["semitones"] == -2 and t1["new_remote_jobs"] == 0
        assert ops.mix(rid, semitones=-2)["reused_render"]
        assert ops.cat.one("SELECT COUNT(*) n FROM separations")["n"] == 1
    rv = ops.review(rid)
    assert [r["params"]["bass_db"] for r in rv["revisoes"]][:2] == [0.0, -1.5]
