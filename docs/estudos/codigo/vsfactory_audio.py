"""Referencia VS Factory: render float, click sample-accurate, vs_live (L=base mono, R=click).
Depende apenas de numpy (+ soundfile para E/S). Tudo em float64 ate a quantizacao final."""
from __future__ import annotations
import numpy as np

# ---------------------------------------------------------------- render
def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)

def render_mix(drums: np.ndarray, bass: np.ndarray, drums_db=0.0, bass_db=0.0, common_db=0.0) -> np.ndarray:
    """mix = (drums*g_d + bass*g_b) * g_common. Entradas float (N,C) com mesmo shape. Retorna float64 SEM clip."""
    if drums.shape != bass.shape:
        raise ValueError(f"stems com formato diferente: {drums.shape} vs {bass.shape}")
    d = drums.astype(np.float64); b = bass.astype(np.float64)
    return (d * db_to_lin(drums_db) + b * db_to_lin(bass_db)) * db_to_lin(common_db)

def quantize_pcm16(x: np.ndarray, dither: bool = False, rng=None) -> np.ndarray:
    """Quantizacao unica na ultima etapa. Recusa (ValueError) se houver saturacao: o ganho deve ser corrigido na fonte float."""
    y = x * 32768.0
    if dither:  # TPDF 1 LSB, aplicado uma vez; NAO usar em canal que deve ficar em silencio digital
        rng = rng or np.random.default_rng(0)
        y = y + rng.random(y.shape) - rng.random(y.shape)
    q = np.round(y)
    if (q > 32767).any() or (q < -32768).any():
        raise ValueError("pico acima de 0 dBFS na quantizacao: reduzir ganho comum")
    return q.astype(np.int16)

# ---------------------------------------------------------------- click
def click_template(sr: int, accent: bool, level_db=-6.0, freq=None, dur_ms=30.0, attack_ms=1.0, tau_ms=7.0) -> np.ndarray:
    """Seno curto: ataque meio-Hann de 1 ms (sem estalo), queda exponencial, fade final para zero. Acento = mais agudo e 3 dB mais alto."""
    f = freq or (1500.0 if accent else 1000.0)
    n = int(round(sr * dur_ms / 1000.0)); t = np.arange(n) / sr
    env = np.exp(-t / (tau_ms / 1000.0))
    na = max(1, int(round(sr * attack_ms / 1000.0)))
    env[:na] *= 0.5 * (1 - np.cos(np.pi * np.arange(na) / na))      # env[0] == 0
    nf = max(1, n // 6); env[-nf:] *= 0.5 * (1 + np.cos(np.pi * np.arange(nf) / nf))  # termina em 0
    amp = db_to_lin(level_db + (3.0 if accent else 0.0))
    return amp * env * np.sin(2 * np.pi * f * t)

def preroll_beat_samples(sr: int, bpm: float, beats_per_bar: int, bars: int):
    """Posicoes (amostras, absolutas a partir de 0) dos pulsos de pre-roll e comprimento P do pre-roll.
    round(k*60*sr/bpm) a partir do tempo exato: sem acumulo de erro de arredondamento."""
    n = bars * beats_per_bar
    pos = np.round(np.arange(n) * 60.0 * sr / bpm).astype(np.int64)
    P = int(round(n * 60.0 * sr / bpm))
    return pos, P

def build_click(sr: int, total_len: int, preroll_pos, P: int, beats_sec, downbeats_sec, beats_per_bar: int,
                level_db=-6.0, count_only=False) -> np.ndarray:
    """Click mono de comprimento total_len = P + len(base).
    - pre-roll: acento no 1o tempo de cada compasso
    - musica: pulsos em P + round(t*sr) para cada beat de beats_sec; acento se o beat esta em downbeats_sec (tol. 1 ms)
    - pulso cujo inicio >= total_len e descartado; cauda que passaria do fim e cortada com fade de 2 ms."""
    out = np.zeros(total_len, dtype=np.float64)
    tpl = {a: click_template(sr, a, level_db) for a in (False, True)}
    def put(start, accent):
        if start < 0 or start >= total_len: return False
        w = tpl[accent]; end = min(total_len, start + len(w)); seg = w[: end - start].copy()
        if end - start < len(w):                           # cauda cortada: fade curto, sem descontinuidade
            nf = min(len(seg), int(0.002 * sr)); seg[-nf:] *= np.linspace(1, 0, nf)
        out[start:end] += seg; return True
    for i, p in enumerate(preroll_pos):
        put(int(p), accent=(i % beats_per_bar == 0))
    if not count_only:
        db = np.asarray(downbeats_sec, dtype=np.float64)
        for t in np.asarray(beats_sec, dtype=np.float64):
            acc = bool(db.size and np.min(np.abs(db - t)) < 0.001)
            put(P + int(round(t * sr)), acc)
    return out

# ---------------------------------------------------------------- vs_live
def build_vs_live(base_stereo: np.ndarray, sr: int, beats_sec, downbeats_sec, bpm: float,
                  beats_per_bar=4, preroll_bars=2, click_db=-6.0, count_only=False):
    """base_stereo: float (N,2) ja com ganho comum. Retorna (vs_live float (P+N,2), info).
    L = 0.5*(l+r) com P amostras de zero na frente; R = click. Nenhum dos canais recebe o outro."""
    pos, P = preroll_beat_samples(sr, bpm, beats_per_bar, preroll_bars)
    base_mono = 0.5 * (base_stereo[:, 0] + base_stereo[:, 1])
    L = np.concatenate([np.zeros(P), base_mono])
    R = build_click(sr, len(L), pos, P, beats_sec, downbeats_sec, beats_per_bar, click_db, count_only)
    info = dict(preroll_samples=P, preroll_pulses=len(pos), preroll_pos=pos.tolist(), total=len(L), sr=sr)
    return np.stack([L, R], axis=1), info

# ---------------------------------------------------------------- QC automatizavel
def _tp_dbtp(x, os=4):
    import scipy.signal as ss
    return float(20*np.log10(max(np.abs(ss.resample_poly(x, os, 1, axis=0)).max(), 1e-12)))

def qc_report(vs: np.ndarray, sr: int, preroll: int, stem_lens=None, ceiling_dbtp=-1.5, base_start_silence=0):
    """vs (N,2) float. Retorna dict de checagens booleanas + medidas. Nao substitui a escuta."""
    L, R = vs[:, 0], vs[:, 1]; base = L[preroll:]
    r = {}
    r["clip_amostras_>=0dBFS"] = int((np.abs(vs) >= 1.0).sum())
    r["tp_L_dbtp"] = _tp_dbtp(L[:, None]); r["tp_ok"] = r["tp_L_dbtp"] <= ceiling_dbtp + 0.05
    r["dc_L"] = float(L.mean()); r["dc_R"] = float(R.mean()); r["dc_ok"] = abs(r["dc_L"]) < 1e-3 and abs(r["dc_R"]) < 1e-3
    r["L_mudo_no_preroll"] = bool(np.all(L[:preroll] == 0))
    nz = np.flatnonzero(np.abs(base) > 1e-6)
    r["silencio_inicial_base_amostras"] = int(nz[0]) if nz.size else None
    if base_start_silence is not None:
        r["silencio_inicial_preservado"] = r["silencio_inicial_base_amostras"] == base_start_silence if nz.size else False
    if stem_lens is not None: r["stems_mesmo_comprimento"] = len(set(stem_lens)) == 1
    r["R_vs_L_corr_vazamento"] = float(np.corrcoef(L[preroll:], R[preroll:])[0, 1]) if base.std() > 0 and R[preroll:].std() > 0 else 0.0
    r["canais_independentes"] = abs(r["R_vs_L_corr_vazamento"]) < 0.2
    return r
