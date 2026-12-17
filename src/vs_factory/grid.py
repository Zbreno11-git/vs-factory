"""Grade musical com Beat This! (MIT, SHA b95c8ab). Rodar na mix original ou na soma; nunca no baixo solo.
Resolução do modelo: 20 ms. Downbeat precisa de confirmação humana antes de acentuar no palco (docs/estudos/03)."""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np

BEAT_THIS_SHA = "b95c8ab0c58c2d9fcfd40508ae8dffbc05ac4f5c"
FINAL0_SHA256_PREFIX = "8c328b45"  # final0: 81.058.141 bytes; hash completo em docs/estudos/03


def detect(audio_path: Path, checkpoint: str | None = None) -> dict:
    try:
        from beat_this.inference import File2Beats
    except ImportError as e:  # extra opcional
        raise RuntimeError("Beat This! não instalado: uv sync --extra grid") from e
    t = time.time()
    f2b = File2Beats(checkpoint_path=checkpoint or "final0", device="cpu", dbn=False)
    t_load = time.time() - t
    t = time.time()
    beats, downbeats = f2b(str(audio_path))
    t_inf = time.time() - t
    return summarize(np.asarray(beats, float), np.asarray(downbeats, float),
                     source="beat_this", version=BEAT_THIS_SHA, timing={"load_s": round(t_load, 2), "infer_s": round(t_inf, 2)})


def _dominant_period(iv: np.ndarray) -> float:
    """Período que cobre mais tempo da música (histograma em escala log, bins de 1/20 de oitava, cada intervalo
    pesando a própria duração). Contar intervalos favorece o nível rápido: num trecho em colcheias o detector
    produz o dobro de intervalos no mesmo tempo (Paradise City: 258 intervalos a ~100 BPM contra 257 a ~210)."""
    ok = (iv > 0.15) & (iv < 2.5)
    lg = np.log2(iv[ok])
    h, e = np.histogram(lg, bins=np.arange(np.log2(0.15), np.log2(2.5), 0.05), weights=iv[ok])
    k = int(np.argmax(h))
    sel = lg[(lg >= e[k] - 0.05) & (lg < e[k + 1] + 0.05)]
    return float(2 ** np.median(sel))


def normalize_level(raw: np.ndarray, period: float) -> tuple[np.ndarray, int, int, np.ndarray]:
    """Mantém a grade num só nível métrico. O detector troca de nível no meio da música (passa a marcar
    colcheias ou deixa de marcar metade dos tempos); aqui cada passo escolhe a batida bruta mais perto de um
    período à frente, pula subdivisões e preenche tempos que faltam. O período segue o andamento devagar (média
    móvel), então acelerações reais passam. Devolve (batidas, puladas, inseridas, limpa), onde limpa marca as
    batidas que vieram do detector sem correção no passo que levou a elas."""
    if raw.size < 2:
        return raw, 0, 0, np.ones(raw.size, bool)
    out = [float(raw[0])]
    clean = [True]
    P = period
    j = 1
    skipped = inserted = 0
    n = raw.size
    while j < n:
        last = out[-1]
        cand = [k for k in range(j, n) if raw[k] - last <= 1.45 * P]
        win = [k for k in cand if raw[k] - last >= 0.65 * P]
        if win:
            k = min(win, key=lambda k: abs(raw[k] - last - P))
            skipped += k - j
            clean.append(k == j)
            gap = raw[k] - last
            out.append(float(raw[k]))
            P = 0.85 * P + 0.15 * gap
            j = k + 1
        elif cand:                      # só subdivisões antes de 0,65 P: descarta e segue
            skipped += len(cand)
            clean[-1] = False
            j = cand[-1] + 1
        else:                           # buraco: preenche com tempos no período atual
            gap = raw[j] - last
            m = max(1, int(round(gap / P)))
            if m == 1:
                out.append(float(raw[j])); clean.append(True); j += 1
                continue
            step = gap / m
            out.extend(last + step * i for i in range(1, m))
            clean.extend([False] * (m - 1))
            inserted += m - 1
    return np.asarray(out), skipped, inserted, np.asarray(clean, bool)


def bar_starts(idx: np.ndarray, n: int, size: int) -> tuple[list[int], list[int]]:
    """Inícios de compasso a cada n batidas, preenchendo os que o detector perdeu. Um início fora da fase só muda a
    fase se o início detectado seguinte confirmar (um erro isolado não desloca a grade). Devolve (inícios, mudanças)."""
    if idx.size == 0:
        return list(range(0, size, n)), []
    out: list[int] = []
    changes: list[int] = []
    cur = int(idx[0]) % n
    for a, k in enumerate(idx):
        k = int(k)
        if (k - cur) % n:
            nxt = int(idx[a + 1]) if a + 1 < idx.size else None
            if nxt is not None and (nxt - k) % n == 0:
                changes.append(k)
                start = out[-1] + n if out else cur
                out.extend(range(start, k, n))
                out.append(k)
                cur = k
                continue
        while (out[-1] + n if out else cur) <= k:
            out.append(out[-1] + n if out else cur)
    nxt = out[-1] + n if out else cur
    out.extend(range(nxt, size, n))
    return [x for x in out if x < size], changes


def span_bpm(b: np.ndarray) -> float:
    return float(60.0 * (len(b) - 1) / (b[-1] - b[0])) if len(b) > 1 and b[-1] > b[0] else 0.0


def local_bpm(beats: np.ndarray, win_s: float = 10.0) -> list[float]:
    res = []
    for t0 in np.arange(beats[0], beats[-1] - win_s, win_s):
        b = beats[(beats >= t0) & (beats < t0 + win_s)]
        if b.size > 2:
            res.append(round(60 * (b.size - 1) / (b[-1] - b[0]), 1))
    return res


def summarize(beats: np.ndarray, downbeats: np.ndarray, source: str, version: str, timing: dict | None = None,
              bpm_hint: float | None = None, beats_per_bar: int | None = None, confirmed: bool = False) -> dict:
    """Grade revisada. `beats_brutos` guarda o que o detector deu; `beats` é a grade num nível só.
    bpm_hint (do Breno) escolhe o nível; beats_per_bar (do Breno) refaz os inícios de compasso."""
    raw = np.asarray(beats, float)
    rawd = np.asarray(downbeats, float)
    iv = np.diff(raw)
    if iv.size < 4:
        raise ValueError("batidas insuficientes para uma grade")
    P0 = 60.0 / bpm_hint if bpm_hint else _dominant_period(iv)
    start = raw
    if bpm_hint and rawd.size and 60.0 / bpm_hint > 1.3 * float(np.median(iv)):
        # nível mais lento que o detectado (ex.: 12/8 contado em semínima pontuada): a grade parte de um início
        # de compasso, senão a fase do pulso fica ao acaso; o trecho antes dele é preenchido para trás
        start = raw[raw >= rawd[0] - 0.05]
    grid, skipped, inserted, clean = normalize_level(start, P0)
    if start is not raw and grid.size > 1:
        step = float(np.median(np.diff(grid[:8])))
        back = np.arange(grid[0] - step, raw[0] - step / 2, -step)[::-1]
        grid = np.concatenate([back, grid])
        clean = np.concatenate([np.zeros(back.size, bool), clean])
    giv = np.diff(grid)
    # o modelo marca batidas em quadros de 20 ms: a mediana dos intervalos salta entre degraus (0,34 s = 176,5 BPM;
    # 0,36 s = 166,7 BPM). Andamento = batidas por tempo decorrido, que média esse degrau fora.
    loc0 = local_bpm(grid) if grid[-1] - grid[0] > 20 else []
    bpm = float(np.median(loc0)) if loc0 else span_bpm(grid)
    # compasso: inícios detectados presos na batida mais próxima (até 1/4 de período). O detector perde inícios
    # de compasso com frequência; por isso o compasso é a fórmula (tempos e fase) com que mais inícios detectados
    # concordam, e a grade de compassos é regular a partir dela.
    snapped = []
    for d in rawd:
        k = int(np.argmin(np.abs(grid - d)))
        if abs(grid[k] - d) < 0.25 * np.median(giv) and (not snapped or k > snapped[-1]):
            snapped.append(k)
    idx = np.asarray(snapped, int)

    # onde o detector estava em outro nível, os inícios de compasso dele também estão (meio compasso): só
    # contam pares de inícios com todas as batidas entre eles vindas do detector sem correção
    cs = np.concatenate([[0], np.cumsum(~clean)])
    pairs = [(a, b) for a, b in zip(idx[:-1], idx[1:]) if cs[b + 1] - cs[a] == 0]

    def agreement(n: int) -> float:
        """Fração de pares consecutivos de inícios (em trecho limpo) separados por um número inteiro de compassos."""
        if not pairs:
            return 0.0
        return float(np.mean([(b - a) % n == 0 for a, b in pairs]))

    if beats_per_bar:
        bpb = int(beats_per_bar)
    else:   # empate: 4, 6, 3, 2 (o múltiplo vence: 2 sempre "concorda" com 4, e 3 com 6). 85 %: dados reais
        scores = {n: agreement(n) for n in (4, 6, 3, 2)}   # têm inícios fora do lugar
        best = max(scores.values())
        bpb = next(n for n in (4, 6, 3, 2) if scores[n] >= 0.85 * best)
    bar_ok = agreement(bpb)
    idx = np.asarray([k for k in idx if clean[k]], int)
    down_idx, phase_changes = bar_starts(idx, bpb, grid.size)
    loc = local_bpm(grid)
    fixed = (skipped + inserted) / max(1, raw.size)
    motivos = []
    if fixed > 0.05 and not bpm_hint:          # com andamento informado, pular subdivisões é o esperado
        motivos.append(f"{fixed:.0%} das batidas do detector estavam em outro nível (subdivisão ou tempo faltando) e foram corrigidas")
    if not beats_per_bar and bar_ok < 0.8:
        motivos.append(f"só {bar_ok:.0%} dos inícios de compasso detectados caem num compasso regular de {bpb}")
    if phase_changes:
        motivos.append(f"{len(phase_changes)} ponto(s) em que o compasso se desloca (compasso quebrado ou erro do "
                       f"detector): {', '.join(f'{grid[k]:.0f} s' for k in phase_changes[:6])}")
    if loc and (max(loc) - min(loc)) > 0.12 * bpm:
        motivos.append(f"andamento varia de {min(loc):.0f} a {max(loc):.0f} BPM ao longo da música")
    alternativas = [round(bpm / 2, 1), round(bpm * 2, 1)]
    if bpb in (3, 6) and bpm >= 110:
        alternativas.insert(0, round(bpm / 3, 1))
        motivos.append(f"compasso de {bpb} rápido: pode ser 12/8 ou 6/8, com pulso sentido em {bpm / 3:.0f} BPM")
    nivel = "alta" if not motivos else ("media" if fixed <= 0.15 and len(motivos) == 1 else "baixa")
    if confirmed:
        nivel = "confirmada"
    return {
        "source": source, "version": version, "timing": timing or {},
        "beats": [round(float(b), 4) for b in grid],
        "downbeats": [round(float(grid[k]), 4) for k in down_idx],
        "beats_brutos": [round(float(b), 4) for b in raw], "downbeats_brutos": [round(float(d), 4) for d in rawd],
        "bpm": round(bpm, 1), "bpm_inicio": round(span_bpm(grid[:9]), 1),
        "bpm_fim": round(span_bpm(grid[-9:]), 1), "bpm_local_10s": loc,
        "beats_por_compasso": bpb, "alternativas_bpm": alternativas,
        "confianca": {"nivel": nivel, "corrigidas_pct": round(100 * fixed, 1), "puladas": skipped, "inseridas": inserted,
                      "compassos_consistentes_pct": round(100 * bar_ok, 1),
                      "deslocamentos_de_compasso_s": [round(float(grid[k]), 2) for k in phase_changes],
                      "motivos": motivos},
        "informado": {"bpm": bpm_hint, "beats_por_compasso": beats_per_bar},
        "downbeat_confirmado": bool(confirmed), "correcoes": [],
    }
