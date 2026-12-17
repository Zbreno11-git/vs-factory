"""Operações de domínio. A CLI e o servidor MCP chamam só estas funções (fonte única de regras)."""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np

from . import DSP_VERSION, __version__
from .audio import click as clickmod
from .audio import io as aio
from .audio import loudness, qc
from .audio.render import quantize_pcm16, render_mix
from .catalog import Catalog, now
from .config import Settings
from .importers import parse_file
from .util import atomic_write_json, key_of, norm_text, sha256_file, within

PREP_VERSION = "prep-1"


class Ops:
    def __init__(self, settings: Settings):
        self.s = settings
        self.s.ensure_dirs()
        self.cat = Catalog(settings.db_path)

    # ------------------------------------------------------------------ util
    def _abs(self, rel: str | Path) -> Path:
        return within(self.s.data_dir, self.s.data_dir / rel)

    def _rel(self, p: Path) -> str:
        return p.resolve().relative_to(self.s.data_dir.resolve()).as_posix()

    @staticmethod
    def recording_id(artist: str, title: str, version: str = "") -> str:
        ident = f"{norm_text(artist)}|{norm_text(title)}|{norm_text(version)}"
        return "r" + hashlib.sha1(ident.encode()).hexdigest()[:8]

    def _rec(self, recording_id: str):
        r = self.cat.one("SELECT * FROM recordings WHERE id=?", recording_id)
        if not r:
            raise KeyError(f"gravação desconhecida: {recording_id}")
        return r

    # ------------------------------------------------------------------ doctor
    def doctor(self) -> dict:
        d = self.s.diagnostics()
        d["versao"] = __version__
        d["dsp"] = DSP_VERSION
        d["catalogo"] = str(self.s.db_path)
        return d

    # ------------------------------------------------------------------ importação e cobertura
    def import_list(self, path: Path, set_name: str | None = None) -> dict:
        res = parse_file(path)
        new = repeated = 0
        positions: dict[str, int] = {}
        with self.cat.tx():
            for row in res.rows:
                rid = self.recording_id(row.artist, row.title, row.version)
                exists = self.cat.one("SELECT 1 FROM recordings WHERE id=?", rid)
                if exists:
                    repeated += 1
                else:
                    new += 1
                    self.cat.db.execute(
                        "INSERT INTO recordings(id,artist,title,version,artist_norm,title_norm,album,duration_ms,isrc,genre,"
                        "external_ids,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (rid, row.artist, row.title, row.version, norm_text(row.artist), norm_text(row.title), row.album,
                         row.duration_ms, row.isrc, row.genre,
                         json.dumps({"spotify": row.spotify_uri}) if row.spotify_uri else None, now()))
                sname = row.set_name or set_name
                if sname:
                    sid = "s" + hashlib.sha1(norm_text(sname).encode()).hexdigest()[:8]
                    self.cat.db.execute("INSERT OR IGNORE INTO sets(id,name,created_at) VALUES(?,?,?)", (sid, sname, now()))
                    if sid not in positions:
                        mx = self.cat.one("SELECT COALESCE(MAX(position),0) m FROM set_items WHERE set_id=?", sid)["m"]
                        positions[sid] = mx
                    pos = row.position or positions[sid] + 1
                    positions[sid] = max(positions[sid], pos)
                    self.cat.db.execute("INSERT OR REPLACE INTO set_items(set_id,position,recording_id) VALUES(?,?,?)",
                                        (sid, pos, rid))
            self.cat.event(f"import:{Path(path).name}", None, "imported", f"novas={new} repetidas={repeated}")
        return {"linhas_validas": len(res.rows), "gravacoes_novas": new, "repetidas": repeated,
                "linhas_ruins": [{"linha": i, "motivo": m} for i, m in res.bad_lines]}

    def coverage(self, write_missing: bool = True) -> dict:
        total = self.cat.one("SELECT COUNT(*) n FROM recordings")["n"]
        with_src = self.cat.one("SELECT COUNT(*) n FROM recordings WHERE selected_asset IS NOT NULL")["n"]
        sep_done = self.cat.one(
            "SELECT COUNT(DISTINCT r.id) n FROM recordings r JOIN separations s ON s.asset_sha256=r.selected_asset "
            "WHERE s.state='done'")["n"]
        out = {"gravacoes": total, "com_fonte": with_src, "sem_fonte": total - with_src, "separadas": sep_done,
               "separacoes_novas_necessarias": with_src - sep_done}
        if write_missing:
            p = self.s.data_dir / "missing_sources.csv"
            rows = self.cat.q("SELECT id,artist,title,version,genre,duration_ms FROM recordings "
                              "WHERE selected_asset IS NULL ORDER BY genre, artist, title")
            tmp = p.with_suffix(".part")
            with open(tmp, "w", newline="", encoding="utf-8-sig") as fh:
                w = csv.writer(fh)
                w.writerow(["recording_id", "artist", "title", "version", "genre", "duration_ms", "motivo", "source_ref"])
                for r in rows:
                    w.writerow([r["id"], r["artist"], r["title"], r["version"], r["genre"], r["duration_ms"] or "",
                                "sem_fonte_local", ""])
            tmp.replace(p)
            out["missing_sources_csv"] = self._rel(p)
        return out

    # ------------------------------------------------------------------ fontes
    def add_source(self, recording_id: str, file: Path, provenance: str = "local", allowed_scope: str = "local+remote") -> dict:
        self._rec(recording_id)
        file = Path(file)
        info = aio.ffprobe(file)
        ok, err = aio.full_decode_ok(file)
        if not ok:
            raise ValueError(f"decodificação integral falhou: {err}")
        sha = sha256_file(file)
        dest = self._abs(f"sources/{sha}/original{file.suffix.lower()}")
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_name(dest.name + ".part")
            shutil.copy2(file, tmp)
            if sha256_file(tmp) != sha:
                tmp.unlink()
                raise IOError("checksum divergente na cópia")
            tmp.replace(dest)
        x, sr = aio.read(dest) if info["codec"] in ("pcm_s16le", "pcm_s24le", "pcm_f32le", "flac") else (None, None)
        with self.cat.tx():
            self.cat.db.execute(
                "INSERT OR IGNORE INTO assets(sha256,rel_path,bytes,codec,sample_rate,channels,duration_s,samples,provenance,"
                "allowed_scope,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (sha, self._rel(dest), dest.stat().st_size, info["codec"], info["sample_rate"], info["channels"],
                 info["duration_s"], int(x.shape[0]) if x is not None else None, provenance, allowed_scope, now()))
            self.cat.db.execute("UPDATE recordings SET selected_asset=?, selection_reason=?, selection_manual=1 WHERE id=?",
                                (sha, f"vinculado manualmente ({provenance})", recording_id))
            self.cat.event(recording_id, None, "ready", f"fonte {sha[:12]}")
        return {"recording_id": recording_id, "sha256": sha, "path": self._rel(dest), **info}

    # ------------------------------------------------------------------ separação
    def separate(self, recording_id: str, provider: str = "msst_local", drums: Path | None = None, bass: Path | None = None) -> dict:
        rec = self._rec(recording_id)
        sha = rec["selected_asset"]
        if not sha:
            raise ValueError("gravação sem fonte selecionada (needs_source)")
        model, options = {
            "mvsep": ("sc_former_150", {"sep_type": 150, "output_format": 1, "is_demo": 0}),
            "msst_local": ("sc_former_small_zfturbo_v1.0.24", {"ckpt": Path(self.s.msst_ckpt or "").name}),
            "import": ("stems_externos", {}),
        }[provider]
        if provider == "import":
            options = {"drums_sha256": sha256_file(drums), "bass_sha256": sha256_file(bass)}
        key = key_of({"asset": sha, "provider": provider, "model": model, "options": options, "prep": PREP_VERSION})
        row = self.cat.one("SELECT * FROM separations WHERE key=?", key)
        if row and row["state"] == "done":
            return {"key": key, "reused": True, "new_remote_jobs": 0, "state": "done"}
        if row and row["state"] in ("submission_unknown",):
            raise RuntimeError("submissão anterior incerta: conciliar no histórico da conta antes de reenviar")
        out_dir = self._abs(f"separations/{key}")
        asset = self.cat.one("SELECT * FROM assets WHERE sha256=?", sha)
        src = self._abs(asset["rel_path"])
        ts = now()
        if not row:
            self.cat.db.execute(
                "INSERT INTO separations(key,asset_sha256,provider,model,options,state,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?)", (key, sha, provider, model, json.dumps(options), "submitting", ts, ts))
        manifest: dict = {"provider": provider, "model": model, "options": options, "source_sha256": sha}
        new_remote = 0
        if provider == "import":
            out_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(drums, out_dir / "drums.wav")
            shutil.copy2(bass, out_dir / "bass.wav")
        elif provider == "msst_local":
            if not all([self.s.msst_python, self.s.msst_dir, self.s.msst_config, self.s.msst_ckpt]):
                raise RuntimeError("separação local não configurada (VS_MSST_*)")
            manifest["run"] = __import__("vs_factory.separators.msst_local", fromlist=["x"]).separate(
                src, out_dir, self.s.msst_python, self.s.msst_dir, self.s.msst_config, self.s.msst_ckpt)
        elif provider == "mvsep":
            manifest.update(self._separate_mvsep(key, row, src, out_dir))
            new_remote = manifest.pop("_new_remote", 0)
        d, sr_d = aio.read(out_dir / "drums.wav")
        b, sr_b = aio.read(out_dir / "bass.wav")
        chk = qc.stems_check(d, b, sr_d, sr_b)
        manifest["stems_check"] = chk
        state = "done" if chk["ok"] else "failed"
        manifest["drums_sha256"] = sha256_file(out_dir / "drums.wav")
        manifest["bass_sha256"] = sha256_file(out_dir / "bass.wav")
        atomic_write_json(out_dir / "manifest.json", manifest)
        with self.cat.tx():
            self.cat.db.execute(
                "UPDATE separations SET state=?, rel_dir=?, drums_sha256=?, bass_sha256=?, manifest=?, updated_at=? WHERE key=?",
                (state, self._rel(out_dir), manifest["drums_sha256"], manifest["bass_sha256"], json.dumps(manifest), now(), key))
            self.cat.event(recording_id, "submitting", state, f"separação {provider} {key}")
        return {"key": key, "reused": False, "new_remote_jobs": new_remote, "state": state, "stems_check": chk,
                "run": manifest.get("run")}

    def _separate_mvsep(self, key, row, src: Path, out_dir: Path) -> dict:
        from .separators import mvsep as mv

        if not self.s.free_only or self.s.max_paid_credits != 0:
            raise mv.PaidModeBlocked("configuração inicial exige free_only e max_paid_credits=0")
        cli = mv.MvsepClient(self.s.mvsep_api_key, self.s.mvsep_base)
        h = row["remote_hash"] if row else None
        new = 0
        if not h:
            cli.profile_is_free()
            if src.stat().st_size > 100_000_000:
                raise ValueError("arquivo acima de 100 MB (limite do plano gratuito): converter para FLAC")
            try:
                h = cli.create(src)
                new = 1
            except mv.SubmissionUnknown:
                self.cat.db.execute("UPDATE separations SET state='submission_unknown', updated_at=? WHERE key=?", (now(), key))
                raise
            self.cat.db.execute("UPDATE separations SET remote_hash=?, state='remote_pending', updated_at=? WHERE key=?",
                                (h, now(), key))
        data = cli.wait(h)
        picked = mv.pick_stems(data.get("files", []))
        for stem, f in picked.items():
            raw = out_dir / f"{stem}.remote"
            cli.download(f["url"], raw)
            ext = (f.get("download") or f["url"]).split("?")[0].rsplit(".", 1)[-1].lower()
            raw.replace(out_dir / f"{stem}.{ext}")
            if ext != "wav":  # converte uma vez para WAV, preservando canais
                import subprocess
                subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(out_dir / f"{stem}.{ext}"),
                                "-c:a", "pcm_s16le", str(out_dir / f"{stem}.wav")], check=True)
        return {"remote_hash_saved": True, "files_seen": [mv.stem_label(f) for f in data.get("files", [])],
                "_new_remote": new}

    # ------------------------------------------------------------------ mix
    def _latest_sep(self, rec) -> dict:
        row = self.cat.one("SELECT * FROM separations WHERE asset_sha256=? AND state='done' ORDER BY updated_at DESC LIMIT 1",
                           rec["selected_asset"])
        if not row:
            raise ValueError("sem stems prontos para esta gravação")
        return row

    def mix(self, recording_id: str, drums_db: float | None = None, bass_db: float | None = None,
            base_revision: int | None = None, relative: bool = False, request_id: str | None = None,
            semitones: float | None = None) -> dict:
        if request_id:
            prev = self.cat.request_result(request_id)
            if prev:
                return {**prev, "idempotent_replay": True}
        rec = self._rec(recording_id)
        base = None
        if base_revision is not None:
            base = self.cat.one("SELECT * FROM renders WHERE recording_id=? AND revision=?", recording_id, base_revision)
            if not base:
                raise KeyError(f"revisão base v{base_revision} inexistente")
        bp = {"drums_db": 0.0, "bass_db": 0.0, "semitones": 0.0, **(json.loads(base["params"]) if base else {})}
        if relative:
            d_db = bp["drums_db"] + (drums_db or 0.0)
            b_db = bp["bass_db"] + (bass_db or 0.0)
        else:
            d_db = bp["drums_db"] if drums_db is None else drums_db
            b_db = bp["bass_db"] if bass_db is None else bass_db
        st = bp["semitones"] if semitones is None else semitones
        sep = self._latest_sep(rec)
        params = {"drums_db": round(d_db, 3), "bass_db": round(b_db, 3), "preset": "natural",
                  "target_lufs": self.s.target_lufs, "ceiling_dbtp": self.s.ceiling_dbtp}
        engine = None
        if st:
            from .audio.pitch import engine_name
            engine = engine_name(self.s.pitch_engine, self.s.rubberband_bin)
            params.update(semitones=round(float(st), 2), pitch_engine=engine)
        rkey = key_of({"drums": sep["drums_sha256"], "bass": sep["bass_sha256"], "params": params, "dsp": DSP_VERSION})
        same = self.cat.one("SELECT * FROM renders WHERE recording_id=? AND render_key=?", recording_id, rkey)
        if same:
            out = {"recording_id": recording_id, "revision": same["revision"], "reused_render": True, "reused_stems": True,
                   "new_remote_jobs": 0, "render": f"{same['rel_dir']}/vs_stereo.wav", "status": same["status"]}
            if request_id:
                self.cat.save_request(request_id, "mix", out)
            return out
        sdir = self._abs(sep["rel_dir"])
        d, sr = aio.read(sdir / "drums.wav")
        b, _ = aio.read(sdir / "bass.wav")
        pitch_info = None
        if st:
            from .audio import pitch
            shifted = self._abs(f"derived/{sep['key']}/bass_{float(st):+.2f}st_{engine}.wav")
            if not shifted.exists():
                pitch.rubberband_shift(sdir / "bass.wav", shifted, float(st), engine, self.s.rubberband_bin)
            bs, _ = aio.read(shifted)
            if bs.shape != b.shape:
                raise ValueError(f"transposição mudou o comprimento: {bs.shape} vs {b.shape}")
            lag = pitch.measure_lag(b, bs, sr)
            b = pitch.align(bs, lag)
            pitch_info = {"semitones": float(st), "engine": engine, "atraso_compensado_amostras": lag,
                          "atraso_compensado_ms": round(lag / sr * 1000, 2)}
        raw = render_mix(d, b, d_db, b_db)
        m_raw = loudness.measure(raw, sr)
        g, limited = loudness.plan_gain(m_raw["integrated_lufs"], m_raw["true_peak_dbtp"], self.s.target_lufs,
                                        self.s.ceiling_dbtp)
        final = raw * 10 ** (g / 20)
        pcm = quantize_pcm16(final)
        rev = (self.cat.one("SELECT COALESCE(MAX(revision),0) m FROM renders WHERE recording_id=?", recording_id)["m"]) + 1
        rdir = self._abs(f"renders/{recording_id}/v{rev}")
        aio.write_pcm16(rdir / "vs_stereo.wav", pcm, sr)
        x_chk, _ = aio.read(rdir / "vs_stereo.wav")
        m_out = loudness.measure(x_chk, sr)
        report = {
            "antes": m_raw, "ganho_comum_db": g, "peak_limited": limited, "depois_arquivo_exportado": m_out,
            "desvio_do_alvo_lu": round(m_out["integrated_lufs"] - self.s.target_lufs, 2),
            "teto_respeitado": m_out["true_peak_dbtp"] <= self.s.ceiling_dbtp + 0.05,
            "mono": loudness.measure(x_chk.mean(axis=1, keepdims=True), sr),
            "stems": json.loads(sep["manifest"]).get("stems_check"),
            "transposicao": pitch_info,
        }
        meta = {"recording": {"id": recording_id, "artist": rec["artist"], "title": rec["title"], "version": rec["version"]},
                "revision": rev, "parent_revision": base["revision"] if base else None, "separation_key": sep["key"],
                "params": params, "common_gain_db": g, "render_key": rkey, "dsp": DSP_VERSION, "vs_factory": __version__,
                "source_sha256": rec["selected_asset"], "vs_stereo_sha256": sha256_file(rdir / "vs_stereo.wav")}
        atomic_write_json(rdir / "metadata.json", meta)
        atomic_write_json(rdir / "quality_report.json", report)
        rid = f"{recording_id}-v{rev}"
        out = {"recording_id": recording_id, "revision": rev, "reused_render": False, "reused_stems": True,
               "new_remote_jobs": 0, "render": f"{self._rel(rdir)}/vs_stereo.wav", "status": "review",
               "pending": ["listening_approval"], "common_gain_db": g, "peak_limited": limited,
               "lufs": m_out["integrated_lufs"], "true_peak_dbtp": m_out["true_peak_dbtp"],
               "semitones": float(st or 0)}
        with self.cat.tx():
            self.cat.db.execute(
                "INSERT INTO renders(id,recording_id,revision,separation_key,parent_id,render_key,params,metrics,rel_dir,status,"
                "created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (rid, recording_id, rev, sep["key"], base["id"] if base else None, rkey, json.dumps(params),
                 json.dumps(report), self._rel(rdir), "review", now()))
            if request_id:
                self.cat.save_request(request_id, "mix", out)
            self.cat.event(recording_id, None, "review", f"render v{rev}")
        return out

    # ------------------------------------------------------------------ grade e palco
    def grid(self, recording_id: str, bpm: float | None = None, beats_per_bar: int | None = None,
             confirm: bool = False, redetect: bool = False) -> dict:
        """Grade num nível métrico só, com nota de confiança. bpm/beats_per_bar vêm do Breno e reaproveitam as
        batidas brutas já detectadas (sem rodar o modelo de novo); confirm marca a grade como conferida de ouvido."""
        from . import grid as gridmod

        rec = self._rec(recording_id)
        gdir = self._abs(f"analysis/{rec['selected_asset']}")
        gpath = gdir / "beats.json"
        old = json.loads(gpath.read_text(encoding="utf-8")) if gpath.exists() else None
        if old and not redetect:
            raw_b = old.get("beats_brutos", old["beats"])
            raw_d = old.get("downbeats_brutos", old["downbeats"])
            timing, version = old.get("timing", {}), old.get("version", gridmod.BEAT_THIS_SHA)
            changed = bool(bpm or beats_per_bar)
            if old.get("informado"):        # correção anterior do Breno vale até ele mudar
                bpm = bpm or old["informado"].get("bpm")
                beats_per_bar = beats_per_bar or old["informado"].get("beats_por_compasso")
            # conferência de ouvido continua valendo se ninguém mudou andamento/compasso
            confirm = confirm or (bool(old.get("downbeat_confirmado")) and not changed)
        else:
            asset = self.cat.one("SELECT * FROM assets WHERE sha256=?", rec["selected_asset"])
            det = gridmod.detect(self._abs(asset["rel_path"]), self.s.beat_ckpt)
            raw_b, raw_d, timing, version = det["beats"], det["downbeats"], det["timing"], det["version"]
        g = gridmod.summarize(np.asarray(raw_b), np.asarray(raw_d), "beat_this", version, timing, bpm, beats_per_bar,
                              confirm)
        g["analisado"] = "mix_original"
        atomic_write_json(gpath, g)
        return {"recording_id": recording_id, "bpm": g["bpm"], "bpm_inicio": g["bpm_inicio"], "bpm_fim": g["bpm_fim"],
                "beats_por_compasso": g["beats_por_compasso"], "confianca": g["confianca"],
                "alternativas_bpm": g["alternativas_bpm"], "beats": len(g["beats"]), "downbeats": len(g["downbeats"]),
                "timing": g["timing"], "path": self._rel(gpath)}

    def click_check(self, recording_id: str, click_db: float = -4.0) -> dict:
        """Arquivo de conferência: a música original com o click da grade por cima (acento no início do compasso),
        para o Breno ouvir se o click anda junto do começo ao fim."""
        rec = self._rec(recording_id)
        gpath = self._abs(f"analysis/{rec['selected_asset']}/beats.json")
        if not gpath.exists():
            raise ValueError("sem grade: rode `vs grid` antes")
        g = json.loads(gpath.read_text(encoding="utf-8"))
        asset = self.cat.one("SELECT * FROM assets WHERE sha256=?", rec["selected_asset"])
        x, sr = aio.read(self._abs(asset["rel_path"]))
        mix = x[:, :2] if x.shape[1] >= 2 else np.repeat(x, 2, axis=1)
        mix = mix * (10 ** (-12 / 20) / max(1e-9, float(np.max(np.abs(mix)))))
        ck = clickmod.build_click(sr, len(mix), [], 0, g["beats"], g["downbeats"], g["beats_por_compasso"] or 4,
                                  click_db)
        out = mix + ck[:, None]
        out *= min(1.0, 10 ** (-1 / 20) / float(np.max(np.abs(out))))
        dst = self._abs(f"analysis/{rec['selected_asset']}/conferencia_click.wav")
        aio.write_pcm16(dst, quantize_pcm16(out), sr)
        return {"recording_id": recording_id, "arquivo": self._rel(dst), "bpm": g["bpm"],
                "beats_por_compasso": g["beats_por_compasso"], "confianca": g["confianca"]["nivel"]}

    def live(self, recording_id: str, revision: int, preroll_bars: int = 2, beats_per_bar: int | None = None,
             preroll_bpm: float | None = None, count_only: bool = False) -> dict:
        rec = self._rec(recording_id)
        r = self.cat.one("SELECT * FROM renders WHERE recording_id=? AND revision=?", recording_id, revision)
        if not r:
            raise KeyError("revisão inexistente")
        gpath = self._abs(f"analysis/{rec['selected_asset']}/beats.json")
        if not gpath.exists():
            raise ValueError("sem grade: rode `vs grid` antes (a mix limpa continua liberada)")
        g = json.loads(gpath.read_text(encoding="utf-8"))
        rdir = self._abs(r["rel_dir"])
        base, sr = aio.read(rdir / "vs_stereo.wav")
        if g.get("confianca", {}).get("nivel") == "baixa" and not g.get("downbeat_confirmado"):
            raise ValueError("grade com confiança baixa: confira com `vs click-check` e corrija com "
                             "`vs grid --bpm N --beats-per-bar M --confirmar` antes do vs_live")
        beats_per_bar = beats_per_bar or g.get("beats_por_compasso") or 4
        bpm = preroll_bpm or g.get("bpm_inicio") or (60.0 / float(np.median(np.diff(g["beats"][:5]))) if len(g["beats"]) >= 2 else 120.0)
        downs = g["downbeats"] if g.get("downbeat_confirmado") else []
        vs, info = clickmod.build_vs_live(base, sr, g["beats"], downs, bpm, beats_per_bar, preroll_bars,
                                          count_only=count_only)
        nz = np.flatnonzero(np.abs(base.mean(axis=1)) > 1e-6)
        rep = qc.qc_report(vs, sr, info["preroll_samples"], ceiling_dbtp=self.s.ceiling_dbtp,
                           base_start_silence=int(nz[0]) if nz.size else None)
        aio.write_pcm16(rdir / "vs_live.wav", quantize_pcm16(vs), sr)
        aio.write_pcm16(rdir / "click.wav", quantize_pcm16(vs[:, 1:2]), sr)
        out = {"recording_id": recording_id, "revision": revision, "preroll_bpm": round(bpm, 2), **info, "qc": rep,
               "acento_downbeat": bool(downs), "aviso": None if downs else "downbeat não confirmado: click sem acento",
               "files": [f"{r['rel_dir']}/vs_live.wav", f"{r['rel_dir']}/click.wav"]}
        out.pop("preroll_pos", None)
        atomic_write_json(rdir / "live_report.json", out)
        return out

    # ------------------------------------------------------------------ consulta
    def status(self) -> dict:
        cov = self.coverage(write_missing=False)
        seps = {r["state"]: r["n"] for r in self.cat.q("SELECT state, COUNT(*) n FROM separations GROUP BY state")}
        rend = {r["status"]: r["n"] for r in self.cat.q("SELECT status, COUNT(*) n FROM renders GROUP BY status")}
        return {**cov, "separacoes": seps, "renders": rend,
                "sets": [dict(x) for x in self.cat.q(
                    "SELECT s.name, COUNT(i.position) itens FROM sets s LEFT JOIN set_items i ON i.set_id=s.id GROUP BY s.id")]}

    def review(self, recording_id: str) -> dict:
        rows = self.cat.q("SELECT revision, params, metrics, status, rel_dir FROM renders WHERE recording_id=? ORDER BY revision",
                          recording_id)
        return {"recording_id": recording_id, "revisoes": [
            {"revision": r["revision"], "status": r["status"], "params": json.loads(r["params"]),
             "lufs": json.loads(r["metrics"])["depois_arquivo_exportado"]["integrated_lufs"],
             "true_peak_dbtp": json.loads(r["metrics"])["depois_arquivo_exportado"]["true_peak_dbtp"],
             "peak_limited": json.loads(r["metrics"])["peak_limited"], "arquivo": f"{r['rel_dir']}/vs_stereo.wav"}
            for r in rows]}
