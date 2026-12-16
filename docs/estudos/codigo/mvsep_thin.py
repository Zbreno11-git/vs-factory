"""Cliente fino MVSEP (PoC). httpx, sem token em query string, hash persistido antes do polling."""
import json, os, re, time, httpx
from pathlib import Path

TERMINAL_FAIL = {"failed", "not_found"}
PENDING = {"waiting", "processing", "distributing", "merging"}

class MvsepError(Exception): ...
class SubmissionUnknown(MvsepError): ...
class AmbiguousStems(MvsepError): ...

def stem_label(f: dict) -> str | None:
    """Rotulo do stem: campo 'type' se houver; senao sufixo do nome de arquivo (..._drums.wav)."""
    t = f.get("type")
    if isinstance(t, str) and t.strip():
        return t.strip().lower()
    name = f.get("download") or f.get("filename") or f.get("url", "").split("?")[0].rsplit("/", 1)[-1]
    m = re.search(r"_([a-z][a-z-]*)\.(?:wav|flac|mp3|m4a)$", name.lower())
    return m.group(1) if m else None

def pick_stems(files: list, want=("drums", "bass")) -> dict:
    by = {}
    for f in files:
        if not isinstance(f, dict) or not f.get("url"):
            raise MvsepError("schema desconhecido em data.files")
        by.setdefault(stem_label(f), []).append(f)
    out = {}
    for w in want:
        c = by.get(w, [])
        if len(c) != 1:
            raise AmbiguousStems(f"{w}: {len(c)} candidatos; rotulos vistos={sorted(map(str,by))}")
        out[w] = c[0]
    return out

class MvsepClient:
    def __init__(self, base, token, state_path, sleep=time.sleep):
        self.base, self.token, self.state = base.rstrip("/"), token, Path(state_path)
        self.http = httpx.Client(timeout=30.0)
        self.sleep = sleep

    def _load(self): return json.loads(self.state.read_text()) if self.state.exists() else {}
    def _save(self, d): 
        tmp = self.state.with_suffix(".tmp"); tmp.write_text(json.dumps(d)); os.replace(tmp, self.state)

    def submit(self, key: str, audio: Path, sep_type=150, output_format=1) -> str:
        st = self._load(); ent = st.get(key, {})
        if ent.get("hash"): return ent["hash"]                      # idempotencia: nunca re-POST
        if ent.get("state") == "submitting":                        # POST anterior sem hash salvo
            raise SubmissionUnknown(key)
        st[key] = {"state": "submitting"}; self._save(st)           # marca ANTES de enviar
        try:
            with open(audio, "rb") as fh:
                r = self.http.post(f"{self.base}/separation/create",
                    data={"api_token": self.token, "sep_type": str(sep_type),
                          "output_format": str(output_format), "is_demo": "0"},
                    files={"audiofile": (audio.name, fh)})
        except httpx.HTTPError as e:
            raise SubmissionUnknown(f"{key}: {type(e).__name__}") from None   # nao reenvia
        j = r.json()
        if r.status_code != 200 or not j.get("success"):
            st[key] = {"state": "rejected", "http": r.status_code}; self._save(st)
            raise MvsepError(f"create falhou http={r.status_code}")
        st[key] = {"state": "remote_pending", "hash": j["data"]["hash"]}; self._save(st)
        return j["data"]["hash"]

    def poll(self, h, max_polls=50):
        delay = 0.01
        for _ in range(max_polls):
            r = self.http.get(f"{self.base}/separation/get", params={"hash": h})   # sem token
            if r.status_code == 429:
                self.sleep(float(r.headers.get("Retry-After", 1))); continue
            j = r.json(); s = j.get("status")
            if j.get("success") and s == "done": return j["data"]
            if s in TERMINAL_FAIL or not j.get("success"):
                raise MvsepError(f"remoto {s}: {str(j.get('data',{}).get('message'))[:80]}")
            if s not in PENDING: raise MvsepError(f"estado desconhecido {s!r}")
            self.sleep(delay); delay = min(delay * 2, 0.05)
        raise MvsepError("timeout de polling")

    def run(self, key, audio):
        h = self.submit(key, audio)
        data = self.poll(h)
        return h, pick_stems(data["files"])
