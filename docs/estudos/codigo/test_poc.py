import pytest, fake_server as fs
from mvsep_thin import *

@pytest.fixture
def env(tmp_path):
    srv, base = fs.start(); fs.S.posts = fs.S.gets = 0; fs.S.mode = "ok"; fs.S.tokens_in_query = []
    a = tmp_path / "a.wav"; a.write_bytes(b"RIFF" + b"0" * 100)
    yield base, a, tmp_path / "state.json"
    srv.shutdown()

def test_selecao_fora_de_ordem_um_post(env):
    base, a, sp = env
    h, st = MvsepClient(base, "SECRET", sp).run("k1", a)
    assert h == "H1" and st["drums"]["url"].endswith("/d.wav") and st["bass"]["url"].endswith("/b.wav")
    assert fs.S.posts == 1 and fs.S.gets == 3
    assert fs.S.tokens_in_query == []                       # token nunca na query
    assert fs.S.last_form["sep_type"] == "150" and fs.S.last_form["output_format"] == "1" and fs.S.last_form["is_demo"] == "0"

def test_retomada_sem_novo_post(env):
    base, a, sp = env
    MvsepClient(base, "T", sp).submit("k1", a)             # "cliente morre" apos salvar hash
    fs.S.gets = 0
    c2 = MvsepClient(base, "T", sp); c2.run("k1", a)       # novo processo
    assert fs.S.posts == 1

def test_post_dropado_vira_submission_unknown_e_bloqueia(env):
    base, a, sp = env; fs.S.mode = "post_drop"
    with pytest.raises(SubmissionUnknown): MvsepClient(base, "T", sp).submit("k1", a)
    with pytest.raises(SubmissionUnknown): MvsepClient(base, "T", sp).submit("k1", a)
    assert fs.S.posts == 1                                   # segundo POST impedido

def test_429_respeita_retry_after_sem_repost(env):
    base, a, sp = env; fs.S.mode = "rate"
    h, st = MvsepClient(base, "T", sp, sleep=lambda s: None).run("k1", a)
    assert fs.S.posts == 1 and "drums" in st

def test_drums_duplicado_falha(env):
    base, a, sp = env; fs.S.mode = "dup_drums"
    with pytest.raises(AmbiguousStems): MvsepClient(base, "T", sp).run("k1", a)

def test_sem_campo_type_usa_sufixo_do_nome(env):
    base, a, sp = env; fs.S.mode = "no_type"
    _, st = MvsepClient(base, "T", sp).run("k1", a)
    assert st["bass"]["download"].endswith("_bass.wav") and st["drums"]["download"].endswith("_drums.wav")

def test_401_nao_repete(env):
    base, a, sp = env; fs.S.mode = "bad_token"
    with pytest.raises(MvsepError): MvsepClient(base, "T", sp).submit("k1", a)
    assert fs.S.posts == 1
