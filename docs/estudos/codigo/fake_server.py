"""Servidor MVSEP falso (respostas sanitizadas/inventadas). Conta POSTs e GETs."""
import json, threading, cgi
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

class State:
    posts = 0; gets = 0; seq = ["waiting", "processing", "done"]; mode = "ok"; tokens_in_query = []; last_form = {}
S = State()
FILES = [  # fora de ordem, com extras que o SC-Former pode devolver
    {"type": "Other", "url": "http://x/o.wav", "download": "song_sc-former_other.wav", "bytes": 1},
    {"type": "Vocals", "url": "http://x/v.wav", "download": "song_sc-former_vocals.wav", "bytes": 2},
    {"type": "Bass", "url": "http://x/b.wav", "download": "song_sc-former_bass.wav", "bytes": 3},
    {"type": "Other (predicted)", "url": "http://x/op.wav", "download": "song_sc-former_other-predicted.wav", "bytes": 4},
    {"type": "Drums", "url": "http://x/d.wav", "download": "song_sc-former_drums.wav", "bytes": 5},
    {"type": "Instrumental", "url": "http://x/i.wav", "download": "song_sc-former_instrum.wav", "bytes": 6},
]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _j(self, code, obj, hdr=None):
        b = json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        for k, v in (hdr or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        fs = cgi.FieldStorage(fp=self.rfile, headers=self.headers, environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": self.headers["Content-Type"]})
        S.posts += 1; S.last_form = {k: (fs[k].filename or fs[k].value) for k in fs.keys()}
        if S.mode == "post_drop": self.connection.close(); return
        if S.mode == "bad_token": return self._j(401, {"success": False, "data": {"message": "x"}})
        self._j(200, {"success": True, "data": {"link": "http://127.0.0.1/get?hash=H1", "hash": "H1"}})
    def do_GET(self):
        q = parse_qs(urlparse(self.path).query); S.gets += 1
        if "api_token" in q: S.tokens_in_query.append(1)
        if S.mode == "rate" and S.gets == 2: return self._j(429, {}, {"Retry-After": "0"})
        st = S.seq[min(S.gets - 1, len(S.seq) - 1)] if S.mode != "rate" else S.seq[min(S.gets - 2, 2)] if S.gets > 2 else "waiting"
        if S.mode == "dup_drums": files = FILES + [{"type": "Drums", "url": "http://x/d2.wav", "download": "d2_drums.wav"}]
        elif S.mode == "no_type": files = [{k: v for k, v in f.items() if k != "type"} for f in FILES]
        else: files = FILES
        data = {"message": st}
        if st == "done": data.update(algorithm="SC-Former", output_format="wav", files=files)
        self._j(200, {"success": True, "status": st, "data": data})

def start():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}/api"
