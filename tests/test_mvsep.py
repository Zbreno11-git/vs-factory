import httpx
import pytest

from vs_factory.separators import mvsep as mv


def make_client(handler):
    return mv.MvsepClient("SEGREDO", "https://mvsep.test/api", http=httpx.Client(transport=httpx.MockTransport(handler)),
                          sleep=lambda s: None)


FILES = [  # fora de ordem e com as 6 saídas do algoritmo 150
    {"type": "Other", "url": "https://de2.mvsep.test/r/o.wav", "download": "x_other.wav"},
    {"type": "Bass", "url": "https://de2.mvsep.test/r/b.wav", "download": "x_bass.wav"},
    {"type": "Instrum", "url": "https://de2.mvsep.test/r/i.wav", "download": "x_instrum.wav"},
    {"type": "Vocals", "url": "https://de2.mvsep.test/r/v.wav", "download": "x_vocals.wav"},
    {"type": "Drums", "url": "https://de2.mvsep.test/r/d.wav", "download": "x_drums.wav"},
    {"type": "Other-predicted", "url": "https://de2.mvsep.test/r/op.wav", "download": "x_other-predicted.wav"},
]


def test_fluxo_waiting_processing_done_um_post(tmp_path):
    calls = {"post": 0, "get": 0}
    seq = iter(["waiting", "processing", "merging", "done"])

    def h(req: httpx.Request):
        if req.method == "POST":
            calls["post"] += 1
            return httpx.Response(200, json={"success": True, "data": {"hash": "abc", "link": "x"}})
        assert "api_token" not in str(req.url), "token não pode ir na query do get"
        calls["get"] += 1
        s = next(seq)
        return httpx.Response(200, json={"success": True, "status": s, "data": {"files": FILES} if s == "done" else {}})

    c = make_client(h)
    f = tmp_path / "a.wav"
    f.write_bytes(b"RIFF")
    hsh = c.create(f)
    data = c.wait(hsh)
    picked = mv.pick_stems(data["files"])
    assert picked["drums"]["url"].endswith("d.wav") and picked["bass"]["url"].endswith("b.wav")
    assert calls["post"] == 1 and calls["get"] == 4
    assert "SEGREDO" not in repr(c)


def test_post_com_falha_de_transporte_vira_submission_unknown(tmp_path):
    def h(req):
        raise httpx.ReadTimeout("timeout", request=req)

    f = tmp_path / "a.wav"
    f.write_bytes(b"RIFF")
    with pytest.raises(mv.SubmissionUnknown):
        make_client(h).create(f)


def test_http200_success_false_nao_e_sucesso(tmp_path):
    f = tmp_path / "a.wav"
    f.write_bytes(b"RIFF")
    c = make_client(lambda r: httpx.Response(200, json={"success": False, "data": {"message": "limite"}}))
    with pytest.raises(mv.MvsepError):
        c.create(f)


@pytest.mark.parametrize("pe", [1, "1", None, ""])
def test_premium_ligado_ou_indeterminado_bloqueia(pe):
    c = make_client(lambda r: httpx.Response(200, json={"success": True, "data": {"premium_enabled": pe}}))
    with pytest.raises(mv.PaidModeBlocked):
        c.profile_is_free()


@pytest.mark.parametrize("pe", [0, "0"])
def test_perfil_gratuito_ok(pe):
    c = make_client(lambda r: httpx.Response(200, json={"success": True, "data": {"premium_enabled": pe}}))
    assert c.profile_is_free()


def test_rotulo_duplicado_ou_ausente():
    with pytest.raises(mv.AmbiguousStems):
        mv.pick_stems(FILES + [{"type": "Bass", "url": "https://x/b2.wav"}])
    with pytest.raises(mv.AmbiguousStems):
        mv.pick_stems([f for f in FILES if f["type"] != "Drums"])
