"""Cliente fino do MVSEP (httpx). Regras: token nunca em query string nem em log; hash persistido antes do polling;
POST incerto vira submission_unknown e bloqueia reenvio; perfil gratuito (premium_enabled == 0) exigido antes de criar.
Contrato confirmado em 16/12/2026 (docs/estudos/02_mvsep_aquisicao.md)."""
from __future__ import annotations

import random
import re
import time
from pathlib import Path

import httpx

PENDING = {"waiting", "processing", "distributing", "merging"}
TERMINAL_FAIL = {"failed", "not_found"}
SC_FORMER = 150
WAV16 = 1
FLAC16 = 2


class MvsepError(Exception):
    pass


class SubmissionUnknown(MvsepError):
    pass


class AmbiguousStems(MvsepError):
    pass


class PaidModeBlocked(MvsepError):
    pass


def stem_label(f: dict) -> str | None:
    t = f.get("type")
    if isinstance(t, str) and t.strip():
        return t.strip().lower()
    name = f.get("download") or f.get("filename") or f.get("url", "").split("?")[0].rsplit("/", 1)[-1]
    m = re.search(r"_([a-z][a-z-]*)\.(?:wav|flac|mp3|m4a)$", name.lower())
    return m.group(1) if m else None


def pick_stems(files: list, want=("drums", "bass")) -> dict:
    """Seleciona exatamente um arquivo por rótulo; o 150 pode devolver até 6 saídas (inclui instrum, other-predicted)."""
    by: dict[str | None, list] = {}
    for f in files:
        if not isinstance(f, dict) or not f.get("url"):
            raise MvsepError("schema desconhecido em data.files")
        by.setdefault(stem_label(f), []).append(f)
    out = {}
    for w in want:
        c = by.get(w, [])
        if len(c) != 1:
            raise AmbiguousStems(f"{w}: {len(c)} candidatos; rótulos={sorted(map(str, by))}")
        out[w] = c[0]
    return out


class MvsepClient:
    def __init__(self, token: str | None, base: str = "https://mvsep.com/api", http: httpx.Client | None = None,
                 sleep=time.sleep):
        self._token = token
        self.base = base.rstrip("/")
        self.http = http or httpx.Client(timeout=httpx.Timeout(30.0, read=120.0), follow_redirects=True)
        self.sleep = sleep

    def __repr__(self) -> str:  # nunca mostrar o token
        return f"MvsepClient(base={self.base!r}, token={'***' if self._token else None})"

    def profile_is_free(self) -> bool:
        """GET /app/user com token no corpo de parâmetros do GET (inevitável na API); nunca logar a URL."""
        if not self._token:
            raise MvsepError("MVSEP_API_KEY ausente")
        r = self.http.get(f"{self.base}/app/user", params={"api_token": self._token})
        if r.status_code == 401:
            raise MvsepError("credencial inválida (401)")
        j = r.json()
        if not j.get("success"):
            raise MvsepError("perfil: success=false")
        pe = str(j.get("data", {}).get("premium_enabled", "")).strip()
        if pe != "0":
            raise PaidModeBlocked("premium_enabled ligado ou indeterminado: desligue no site para operar em modo gratuito")
        return True

    def create(self, audio: Path, sep_type: int = SC_FORMER, output_format: int = WAV16) -> str:
        """Um único POST. Qualquer falha de transporte vira SubmissionUnknown (não reenviar)."""
        try:
            with open(audio, "rb") as fh:
                r = self.http.post(
                    f"{self.base}/separation/create",
                    data={"api_token": self._token, "sep_type": str(sep_type), "output_format": str(output_format),
                          "is_demo": "0"},
                    files={"audiofile": (audio.name, fh)},
                )
        except httpx.HTTPError as e:
            raise SubmissionUnknown(type(e).__name__) from None
        try:
            j = r.json()
        except ValueError:
            raise SubmissionUnknown(f"resposta não-JSON http={r.status_code}") from None
        if r.status_code != 200 or not j.get("success") or not j.get("data", {}).get("hash"):
            msg = str(j.get("data", {}).get("message", ""))[:120]
            raise MvsepError(f"create recusado http={r.status_code}: {msg}")
        return j["data"]["hash"]

    def get(self, h: str) -> dict:
        r = self.http.get(f"{self.base}/separation/get", params={"hash": h})  # sem token, sem mirror
        if r.status_code == 429:
            return {"status": "rate_limited", "retry_after": float(r.headers.get("Retry-After", 30))}
        j = r.json()
        return {"status": j.get("status") if j.get("success") else (j.get("status") or "not_found"), "data": j.get("data", {})}

    def wait(self, h: str, max_wait_s: float = 3600) -> dict:
        delay, waited = 10.0, 0.0
        while waited < max_wait_s:
            res = self.get(h)
            s = res["status"]
            if s == "done":
                return res["data"]
            if s in TERMINAL_FAIL:
                raise MvsepError(f"remoto {s}")
            if s == "rate_limited":
                d = res["retry_after"]
            elif s in PENDING:
                d = delay * (0.8 + 0.4 * random.random())
                delay = min(delay * 1.5, 60.0)
            else:
                raise MvsepError(f"estado desconhecido {s!r}")
            self.sleep(d)
            waited += d
        raise MvsepError("tempo de espera esgotado; o hash continua salvo para retomar")

    def download(self, url: str, dest: Path, max_bytes: int = 500_000_000) -> None:
        """Baixa por streaming para .part e publica por renomeação; rejeita HTML."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".part")
        with self.http.stream("GET", url) as r:
            r.raise_for_status()
            if "text/html" in r.headers.get("content-type", ""):
                raise MvsepError("download devolveu HTML")
            n = 0
            with open(tmp, "wb") as fh:
                for chunk in r.iter_bytes(1 << 20):
                    n += len(chunk)
                    if n > max_bytes:
                        raise MvsepError("download acima do limite")
                    fh.write(chunk)
        tmp.replace(dest)
