"""QC automatizável para palco. Não substitui a escuta."""
from __future__ import annotations

import numpy as np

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


def stems_check(drums: np.ndarray, bass: np.ndarray, sr_d: int, sr_b: int) -> dict:
    """Pré-condições do par de stems (spec 02 §7 passo 2 e §9): mesma taxa, amostras, canais; sem NaN; não mudos."""
    issues = []
    if sr_d != sr_b:
        issues.append(f"taxas diferentes {sr_d} vs {sr_b}")
    if drums.shape != bass.shape:
        issues.append(f"formatos diferentes {drums.shape} vs {bass.shape}")
    for name, x in (("drums", drums), ("bass", bass)):
        if not np.isfinite(x).all():
            issues.append(f"{name}: NaN/Inf")
        if np.abs(x).max(initial=0) < 1e-6:
            issues.append(f"{name}: totalmente mudo")
        if x.ndim != 2 or x.shape[1] not in (1, 2):
            issues.append(f"{name}: canais inesperados {x.shape}")
    return {"ok": not issues, "issues": issues, "samples": int(drums.shape[0]), "channels": int(drums.shape[1]), "sr": sr_d}
