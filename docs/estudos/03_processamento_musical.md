# 03 · Processamento musical para palco (investigação)

Investigador: musical. Data: 2026-12-16. Container: Linux, 4 CPUs, FFmpeg 6.1.1 (sistema), Python 3.12, venv `/home/user/estudos/envs/musical`. PC Windows do Breno (Ryzen 7 7840HS, Python 3.12.10, FFmpeg 9.1, uv 0.13.13), pasta `%USERPROFILE%\VSFactory\estudos\musical\`. Scripts e saídas em `/home/user/estudos/musical-poc/`.

## 0. Resumo executivo

| Tema | Veredito |
|---|---|
| Beat This! | **Integrar** como detector de candidato à grade (código e pesos MIT). CPU basta: 96 s de áudio em 3,4 a 4,1 s (4 a 8 threads) no Ryzen. Nunca sem revisão humana: downbeats ruins no material de teste. Congelar o checkpoint `final0` no catálogo (host JKU é ponto único de falha e bloqueado no container). |
| Render | **numpy/float64 como referência**; FFmpeg `amix=normalize=0` como motor opcional/verificador. Os dois deram saída PCM16 **bit a bit idêntica** no teste sintético. |
| Medição | **FFmpeg (`ebur128` com `peak=true` ou `loudnorm` JSON) como medidor oficial**; pyloudnorm só como conferência. Concordam em ≤0,04 LU e ≤0,03 dB de true peak. `plan_gain` reproduzido: −3,03 dB. |
| Click / vs_live | **Integrar** o gerador abaixo (numpy puro). 8 pulsos, 176.400 amostras, erro 0 amostras, L mudo no pré-roll, em 4 cenários. |
| Pedalboard | **Adiar/evitar**: GPL-3.0 e o `Limiter` NÃO respeitou o teto (TP +1,26 dBTP com threshold −1,5). Não entra no caminho crítico. |
| BackingTrackLive | **Referência** (Apache-2.0, só Windows, sintetiza o próprio click a partir de mapa de tempo). Não integrar. |
| madmom / BeatNet / allin1 | **Adiar** (não executados). librosa: **descartar** como detector principal (erro de oitava medido). |

## 1. Tabela de evidências

| Repo / pacote | SHA completo | Licença | Caminhos (permalinks) | Comando | Tempo | Resultado | Decisão |
|---|---|---|---|---|---|---|---|
| CPJKU/beat_this (clone `/home/user/estudos/beat_this`) | `b95c8ab0c58c2d9fcfd40508ae8dffbc05ac4f5c` | MIT (código e "published model weights", README:354) | [CHECKPOINT_URL inference.py:13](https://github.com/CPJKU/beat_this/blob/b95c8ab0c58c2d9fcfd40508ae8dffbc05ac4f5c/beat_this/inference.py#L13), [load_checkpoint :16](https://github.com/CPJKU/beat_this/blob/b95c8ab0c58c2d9fcfd40508ae8dffbc05ac4f5c/beat_this/inference.py#L16), [Audio2Beats :284](https://github.com/CPJKU/beat_this/blob/b95c8ab0c58c2d9fcfd40508ae8dffbc05ac4f5c/beat_this/inference.py#L284), [File2Beats :306](https://github.com/CPJKU/beat_this/blob/b95c8ab0c58c2d9fcfd40508ae8dffbc05ac4f5c/beat_this/inference.py#L306) | Windows: `uv pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu` + `beat-this @ git+https://github.com/CPJKU/beat_this`; `poc4_beatthis.py` | download final0 33,7 s (81 MB); construir modelo 0,24 s; inferência 96 s de áudio: 3,4 s (8 thr), 4,1 s (4 thr), 10,9 s (1 thr) | Executado no Windows; container sem acesso aos pesos (cloud.cp.jku.at bloqueado), mas a lib instalou e importou (torch 2.15, beat-this 1.1.0) | Integrar com checkpoint fixado |
| galoryber/BackingTrackLive (`/home/user/estudos/BackingTrackLive`) | `e88e3c4c1f5750d3a44ea06e308091dd1f0f3d26` | Apache-2.0 (+ NOTICE dr_libs) | [synth do click bt_engine.c:127-148](https://github.com/galoryber/BackingTrackLive/blob/e88e3c4c1f5750d3a44ea06e308091dd1f0f3d26/src/engine/bt_engine.c#L127), [bt_model.h:51-58 (tipos de track e bus)](https://github.com/galoryber/BackingTrackLive/blob/e88e3c4c1f5750d3a44ea06e308091dd1f0f3d26/include/backtrack/bt_model.h#L51), [asio.md:55-70](https://github.com/galoryber/BackingTrackLive/blob/e88e3c4c1f5750d3a44ea06e308091dd1f0f3d26/docs/asio.md#L55) | só leitura (app Windows, não executado) | n/a | Click sintetizado do tempo (seno exponencial, acento 1600 Hz, beat 900 Hz, decay 28 ms, ganho 0,7); bus mono ou estéreo (`BT_MAX_BUS_CH 2`); mapa de tempo `{beat,bpm}` por beat, sem deriva | Referência |
| spotify/pedalboard 0.9.26 (clone `/home/user/estudos/pedalboard`) | `ef2aa99cfd1f3e8fa7b253756036fdbcf229eec6` | GPL-3.0 (README:308-318; JUCE GPLv3, Rubber Band GPL, VST3 SDK GPLv3) | [LICENSE](https://github.com/spotify/pedalboard/blob/ef2aa99cfd1f3e8fa7b253756036fdbcf229eec6/LICENSE), [README#License](https://github.com/spotify/pedalboard/blob/ef2aa99cfd1f3e8fa7b253756036fdbcf229eec6/README.md) | `poc5_pedalboard.py` | 20 s estéreo: 0,03 s | Latência 0 amostras (Limiter, Compressor, Gain). Limiter(−1,5 dB) em áudio real: pico de amostra 0 dBFS, TP4x +1,26 dBTP | Descartar do caminho crítico |
| FFmpeg 6.1.1 (sistema) / 9.1 (Windows) | n/a | LGPL/GPL conforme build | filtros amix (`normalize` existe em 6.1), ebur128, loudnorm | `poc1_render.py`, `poc2_loud.py` | <2 s | ver §3 | Medidor oficial |
| pyloudnorm, librosa, scipy, soundfile | (PyPI, versões no venv) | MIT/ISC/BSD | n/a | `poc2_loud.py`, `poc6_qc_librosa.py` | <2 s | ver §3 e §2 | pyloudnorm conferência; librosa só diagnóstico |

## 2. Respostas às 7 perguntas

### 2.1 Beat This!

- **Instalação em CPU.** `requires-python >=3`, deps `numpy, torch>=2, torchaudio, einops, rotary-embedding-torch, soxr` (pyproject.toml). No Windows: torch 2.16.0+cpu e torchaudio 2.11.1+cpu pelo índice CPU do PyTorch, mais `beat-this` do git. No container: o torch do PyPI vem com CUDA (pacotes nvidia grandes), funciona em CPU mas pesa; preferir o índice CPU quando acessível. O DBN opcional exige madmom do git (README:58), fora do padrão (`dbn=False`, pós-processamento "minimal").
- **Checkpoints.** `CHECKPOINT_URL = https://cloud.cp.jku.at/public.php/dav/files/7ik4RrBKTS273gp` (inference.py:13). `File2Beats(checkpoint_path="final0")` baixa via `torch.hub.load_state_dict_from_url` para `<TORCH_HOME>/hub/checkpoints/beat_this-final0.ckpt`. Observado: `final0` = 81.058.141 bytes, SHA-256 `8C328B45F59D8DD3DFF219253FF6A8D6482BE57D0133A29140E2FEBBF8EB8331`; `small0` ≈ 8,1 MB (README:89). Host: servidor da JKU (container bloqueia). Aceita também caminho local, então o caminho local do arquivo congelado evita rede. Se o caminho local não existir, `load_checkpoint` tenta baixar (inference.py:30-52): erro de caminho vira tentativa de rede silenciosa; validar existência e hash antes.
- **Licença dos pesos.** README:354: código e pesos publicados sob MIT; ressalva: parte dos dados de treino tem direitos autorais ou CC limitada, e quem usa avalia o impacto. Para uso pessoal do Breno o risco é baixo; **NÃO VERIFICADO** juridicamente.
- **API.** `File2Beats.__call__(audio_path)` em [inference.py:306-309](https://github.com/CPJKU/beat_this/blob/b95c8ab0c58c2d9fcfd40508ae8dffbc05ac4f5c/beat_this/inference.py#L306): `load_audio` (torchaudio, fallback soundfile, fallback madmom) e `Audio2Beats` (:284-303) → retorna `(beats, downbeats)` em segundos (README: `beats, downbeats = file2beats(path)`). Atenção: `File2File` (:312-314) nomeia o retorno ao contrário (`downbeats, beats = ...`); na prática é só nome de variável, mas não copiar. `Audio2Beats(signal, sr)` evita reabrir o arquivo. Resolução: 50 fps (postprocessor.py:24), picos ±70 ms (max-pool 7 frames); resolução temporal de beat ≈ 20 ms, ou seja, **~882 amostras a 44,1 kHz**: a grade vinda do modelo não é sample-accurate. Para o click, snap em ataques da bateria é um refinamento opcional (não testado).
- **Tempo de inferência (Windows, Ryzen 7 7840HS, montagem de 96 s, estéreo 44,1 kHz).** 8 threads: 3,53 e 3,34 s (RTF 0,036; **~2,2 s por minuto de áudio**); 4 threads: 4,05 a 4,12 s (~2,6 s/min) em uma rodada, 10,7 s noutra (a máquina estava ocupada; variância relevante); 1 thread: 10,9 s (~6,8 s/min). Segmentos de 8 s: 0,16 a 0,22 s. `small0`: 4,2 a 6,0 s (sem ganho claro). Carga do modelo: 0,13 a 0,28 s com checkpoint em cache; primeiro download 33,7 s. No container de 4 CPUs espera-se algo entre 4 e 11 s por 96 s (**extrapolação**, não medido). Conclusão: uma música de 4 min cabe em ~10–40 s; custo zero e sem GPU.
- **Qualidade dos downbeats e stem vs mix.** O arquivo de teste é montagem de trechos de 8 s (bateria, baixo, soma) de 4 músicas, então a avaliação é só indicativa. Resultado (por bloco de 8 s; beats do arquivo inteiro, BPM = mediana dos intervalos):

| Música | bateria solo | baixo solo | soma |
|---|---|---|---|
| 1 | 83,3 BPM, intervalos 0,70–0,74 s, 12 beats | 83,3, 10 beats | 83,3, 12 beats |
| 2 | **115,4 (mistura de meio e dobro)**, 15 beats | 176,5, 23 beats | 176,5, 24 beats |
| 3 | 176,5 com saltos 0,12–0,50 s | **193,5 com intervalo 0,08–0,98 s** | 120,0, estável |
| 4 | 136,4 estável | 136,4 com **lacuna de 2,44 s** (80,3→82,8 s) | 139,5 estável |

Lacunas/saltos achados na grade do arquivo inteiro: 59,3→60,2 s, 61,2→62,2 s, 80,3→82,8 s, 84,9→85,8 s. Leitura: a **soma (mix) foi a mais estável** (4 de 4 sem lacunas), bateria solo falhou em 2 de 4 e baixo solo em 2 de 4 (instabilidade ou lacuna). Downbeats: em blocos de 12 beats (3 compassos de 4/4) saíram 4 a 9 downbeats em vez de ~3, e os intervalos entre downbeats não são múltiplos regulares de 4 beats; **nesse material os downbeats não são confiáveis** (trechos de 8 s com fades, sem contexto de compasso). Conclusão provisória: rodar Beat This! na **mix original** (como a spec 02 já diz) e usar bateria/soma apenas para conferência de ataques; **não** usar o stem de baixo sozinho para a grade. Isso precisa ser repetido em música contínua inteira (**NÃO VERIFICADO**: precisão de downbeat, 3/4, rubato).
- **Alternativas.** librosa 0.11 `beat_track` na soma da música 1: **166,7 BPM, o dobro do real (83,3)** na música 1 (erro de oitava típico), 139,7 na música 4 (coerente com Beat This! 139,5); sem downbeats. madmom (RNN+DBN), BeatNet, allin1/All-In-One: **NÃO EXECUTADOS** (madmom: dependências antigas e, pelo que lembro, modelos CC BY-NC-SA, **a verificar**; BeatNet e allin1 puxam madmom/demucs e pesos adicionais; allin1 roda Demucs, redundante com o MVSEP). Beat This! já oferece DBN opcional via madmom (`dbn=True`), mas o ganho não foi medido. Recomendação: manter só Beat This! no piloto; librosa só para diagnóstico espectral.

### 2.2 Render: numpy vs FFmpeg

Teste da spec 03 §7 (seno 880/110 Hz, amplitude 3.500, ativo em [4410, 39690), −1,5 dB no baixo), script `poc1_render.py`, saída `out/poc1.txt`:

| Medida | Esperado | numpy float64→PCM16 | FFmpeg 6.1.1 `amix=weights=1 0.841395:normalize=0` |
|---|---:|---:|---:|
| Componente 880 Hz | 0 dB | 0,00000 | 0,00000 |
| Componente 110 Hz | −1,5 dB | −1,49998 | −1,49998 |
| Amostras × canais | 44.100 × 2 | 44.100 × 2 | 44.100 × 2 |
| Máx |margem silenciosa| | 0 | 0 | 0 |
| Diferença máxima vs numpy (LSB) | 0 | n/a | **0 (bit a bit idêntico, 0 amostras diferentes)** |

Variantes: `volume=-1.5dB` na entrada + `amix` (pesos 1 1, normalize padrão) com `volume=2`: idêntico também. `amerge`+`pan`: erro de até 1 LSB (2.528 amostras), pois `pan` usa coeficientes em ponto flutuante de precisão simples e arredondamento diferente. **Armadilha:** `amix` sem `normalize=0` divide os pesos pela soma (`weights=1 0.84` → escala 1/1,84); a variante `amix ... volume=2.0` com pesos desiguais deu **erro de até 551 LSB e 0,72 dB** no 880 Hz. `normalize` existe no FFmpeg 6.1.1 (`ffmpeg -h filter=amix`), não só no 7.x da spec.

Teste em float com picos > 1,0 (`poc1b_float.py`: ruído 20 s, +picos, ganho −3,03 dB): FFmpeg `pcm_f32le` vs numpy float64: diferença máxima 1,46e-7 (−136,7 dBFS), ou seja, ruído de float32; picos acima de 1,0 são preservados em float. Em `pcm_s16le` sem ganho, 2.007 amostras saturam: o FFmpeg não avisa.

**Escolha: numpy/float64 como referência**, porque (a) permite soma, ganho comum e verificação de saturação em um único ponto, com erro explícito antes de quantizar (`quantize_pcm16` recusa pico > 0 dBFS, o FFmpeg satura calado), (b) independe de versão do FFmpeg (`normalize` só existe a partir de uma versão recente; a spec cita 7.1.6), (c) os testes ficam em Python puro e rápido, (d) um mesmo código serve ao render, ao vs_live e ao QC. **FFmpeg `amix=normalize=0` fica como verificador cruzado** (exigir diferença 0 LSB em PCM16 sem dither, ≤ 1e-6 em float) e como medidor. Dither: aplicar uma vez, só no arquivo final PCM16, nunca no canal que precisa de silêncio digital (R fora dos pulsos, L no pré-roll).

### 2.3 Medição: pyloudnorm vs FFmpeg

Script `poc2_loud.py`/`poc2b.py`. TP do pyloudnorm = `scipy.signal.resample_poly` 4x (pyloudnorm não mede true peak).

| Sinal | pyloudnorm LUFS | ebur128 (3 casas via metadata) | loudnorm `input_i` | Pico de amostra | TP pyloudnorm 4x | TP ebur128 | TP loudnorm |
|---|---:|---:|---:|---:|---:|---:|---:|
| MVSEP_Teste_Bateria_Baixo.wav | −19,259 | −19,222 | −19,22 | −3,50 | −3,49 | −3,5 | −3,48 |
| sintético 30 s (float) | −9,16 | −9,1 | −9,17 | +1,51 | +1,51 | +1,5 | +1,52 |
| "hello_like" (−18,47 / +1,43 construído) | −18,470 | −18,430 | −18,49 | +1,43 | +1,44 | +1,4 | +1,43 |
| seno fs/4 fase 45°, janelado (TP de referência 16x = −2,99) | n/a | n/a | n/a | −6,02 | −3,00 | −3,0 | −3,01 |
| mesmo, fase 0,47 rad (referência −5,01) | n/a | n/a | n/a | −6,02 | −5,03 | −5,0 | −5,02 |

Conclusões: LUFS integrado: diferença sistemática **0,04 LU** (pyloudnorm mais baixo que FFmpeg), loudnorm e ebur128 concordam entre si; true peak concorda dentro de 0,03 dB com a referência de 16x (picos intersample de até +3 dB acima do pico de amostra detectados pelos dois). **Armadilha:** o resumo do `ebur128` imprime 1 casa decimal; `plan_gain` com esse texto deu −3,0 em vez de −3,03. Usar `loudnorm print_format=json` (2 casas) ou `ebur128=metadata=1` + `ametadata`. A ordem de grandeza da diferença (0,04 LU) é menor que a margem de 0,1 dB já prevista na spec.

**Reprodução do caso plan_gain.** Os stems de Hello Hello não estão disponíveis (mvsep.com bloqueado); construí um sinal com −18,47 LUFS e +1,43 dBFS de pico. `plan_gain(-18.47, 1.43)` = **(−3,03, True)** (desejado +0,47; permitido −3,03). Aplicado ao sinal: pyloudnorm −21,47 LUFS / −1,56 dBTP; loudnorm −21,49 / −1,57; ebur128 −1,6 dBTP. A spec relatou −21,50 LUFS e −1,60 dBTP: consistente (≤0,04 LU, 0,04 dB). Não reproduzi a medição sobre os stems reais (**NÃO VERIFICADO** com Hello Hello).

### 2.4 Click e pré-contagem

Código completo em §6. Algoritmo:
1. Tempo de pulso → amostra por `round(t * sr)` do tempo exato (nunca acumular intervalos arredondados). No pré-roll: `pos_k = round(k * 60 * sr / bpm)`, k = 0..N·b−1; `P = round(N·b·60·sr/bpm)`. A 120 BPM, N=2, 4/4: pulsos em 0, 22050, ..., 154350; P = 176.400.
2. Pré-roll de P amostras de zero em L (e nos stems de palco: a mesma P em todas as pistas); R contém o pré-roll com acento no primeiro tempo de cada compasso.
3. Música: pulso em `P + round(t*sr)` para cada beat do `beats.json`; acento se o beat coincide (tol. 1 ms) com um downbeat. Andamento variável é natural: nenhum BPM global.
4. Pulsos com início ≥ comprimento total são descartados; a cauda do último pulso é cortada com fade de 2 ms. Comprimento total = `P + len(base)` exato.
5. Âncora: se a música tem anacruse ou introdução sem batida, o primeiro beat do mapa define o pré-roll por BPM informado (não por `P = primeira batida`). O pré-roll usa o BPM da primeira janela do mapa (mediana dos primeiros intervalos); ainda **a definir na spec** (sugestão: pré-roll com o BPM do primeiro intervalo validado).
6. Formato do click: **seno curto com ataque meio-Hann de 1 ms, queda exponencial (τ=7 ms), fade final, 30 ms**; beat 1000 Hz a −6 dBFS, acento 1500 Hz a −3 dBFS. Ataque e fim em zero, sem estalos nem DC (R_DC ≈ −3,7e-5, −88 dBFS). Mesmo critério de BackingTrackLive (seno exponencial de fase zero, acento 1600 Hz, beat 900 Hz, decay 28 ms), o que valida a escolha. Ruído filtrado é mais difícil de localizar no tempo no retorno e mistura com o ruído do palco; não recomendado. O timbre final é decisão de escuta (ouvir em retorno com bateria acústica ao fundo).
7. Validação (`poc3_click.py`): (a) L[:P] == 0 exato; (b) onset de cada pulso em R = primeira amostra ≠ 0 na janela ±20 amostras da posição esperada, deve ser `pos+1` (o envelope vale 0 em `pos`); erro máximo medido = 0 amostras; (c) acento por razão de pico nos primeiros 5 ms; (d) R sem energia depois do último beat+30 ms; (e) `len(vs) == P + len(base)`; (f) `count_only` zera R depois de P.

Resultados (`out/poc3.txt`): spec 02 §7 ("seção 8" na referência do pedido é a seção 7 "Grade musical e click"): 8 pulsos, P = 176.400 amostras = 4,0 s. **Confirmado**; note que 176.400 é a duração do pré-roll, não do arquivo. Quatro cenários, todos com erro 0 amostras, acento correto, L mudo no pré-roll, comprimento exato: 120 BPM/12 s; 128 BPM (intervalo não inteiro, P=165.375) com fim no meio do compasso; beat a 5 ms do fim + 2 beats além do fim (ignorados); andamento variável 100→110 BPM (P=211.680). Perda por soma mono de L: −0,0004 dB nesse teste (estéreo quase idêntico; não representa música real). Round-trip em WAV PCM16 preservou L mudo.

### 2.5 Pedalboard

- Licença **GPL-3.0** (LICENSE; README:311), com JUCE (GPLv3/comercial), VST3 SDK (GPLv3), Rubber Band (GPL) e FFTW embutidos. Impacto: se o VS Factory distribuir binário/pacote que importa pedalboard, o conjunto fica sujeito à GPL-3 (copyleft). Uso apenas pessoal, sem redistribuição, não obriga, mas fecha a porta para publicar/compartilhar o projeto com outra licença. Como o projeto é de custo zero e uso próprio, o impacto é aceitável só se isolado como dependência opcional (processo/CLI separado), com Natural renderizando sem ele (já exigido na spec 02 §7.2.6).
- Latência medida: **0 amostras** em Limiter, Compressor e Gain (impulso); silêncio inicial preservado (onset 22050 → 22050). Velocidade: 20 s estéreo em 0,02–0,03 s.
- **Problema de qualidade:** `Limiter(threshold_db=-1.5, release_ms=100)` aplicado ao material da amostra elevado em +4 dB: pico de amostra de saída 0,00 dBFS e **TP 4x = +1,26 dBTP**. O limiter não funciona como teto de true peak (aparentemente corta em 0 dBFS, não em −1,5). Para o "teto" de −1,5 dBTP da spec, o ganho linear comum por `plan_gain` é correto e verificável; se um limiter for necessário, usar FFmpeg `alimiter` (com `level=0`/oversampling, **não testado**) ou `loudnorm` de 2 passagens (já usa true peak), e medir depois. Compressor leve (2:1) funciona (pico 1,4→0,815 no teste), mas o ganho musical é decisão de escuta.
- Veredito: **adiar**; não colocar no caminho do Natural. Reavaliar para a mix por referência (spec 02 §7.2) se Breno pedir compressão; alternativa sem GPL: compressor próprio em numpy (envelope follower) ou filtros do FFmpeg (`acompressor`).

### 2.6 Checklist de QC para palco

Automatizável (função `qc_report` em §6 cobre as marcadas com *; as demais ficam como contrato para `quality_report.json`):
1. * Clipping: contagem de amostras |x| ≥ 1,0 no float final (deve ser 0) e rejeição na quantização.
2. * True peak da base (L) ≤ −1,5 dBTP (+0,05 de tolerância), medido no arquivo exportado com ebur128 ou 4x oversampling; repetir após o downmix mono.
3. LUFS integrado da base limpa (sem click/pré-roll): reportar vs alvo −18, `peak_limited` e a diferença.
4. * Silêncio inicial preservado: primeira amostra com |x|>1e-6 da base igual à da fonte (teste: 44.100).
5. * L mudo no pré-roll (exatamente zero) e R com onset em cada posição esperada (erro 0 amostras).
6. * Mono-compatibilidade de L: razão `10·log10(Σmono² / (½Σ(l²+r²)))`; alerta se < −1,5 dB (perda por cancelamento de fase), e correlação entre canais dos stems.
7. * DC offset: |média| < 1e-3 por canal.
8. * Duração dos stems igual (amostras) e igual à base antes do pré-roll; `len(vs) == P + len(base)`.
9. Deriva do click: diferença entre a posição do último pulso de R e `P + round(t_ult·sr)` = 0; e, contra os ataques reais da bateria, erro mediano e máximo em ms por trecho (usando detecção de onsets no stem de bateria; **não implementado**).
10. * Independência de canais: |corr(L,R)| baixa fora do pré-roll (detecta click vazando para L ou base em R).
11. Silêncio digital em R fora dos pulsos e após o último beat; nenhum NaN/Inf; taxa e profundidade esperadas (44,1 kHz, PCM16, 2 canais) via `soundfile.info`.
12. Cauda: nível nos últimos 100 ms da base (não truncou o decay); fades curtos no corte do último pulso.
13. Hash da receita e das fontes no `metadata.json`.

Só a escuta decide: timbre e peso do bumbo com o baixo, vazamento (sílabas fantasma, guitarra), pratos metálicos, caixa sem ataque, naturalidade do corte de decays, se o click é audível/confortável no retorno, se a grade "sente" certa em viradas e paradas (um erro de 20 ms pode ser aceitável ou fatal conforme o ponto), balanço com voz e violão ao vivo, mono no PA real, e o volume relativo entre música e click. Esses itens já estão no gate humano da spec 01 §5/§6.

## 3. EXECUTADO vs LIDO vs NÃO VERIFICADO

**Executado (container):** `poc1_render.py`, `poc1b_float.py` (render numpy vs FFmpeg 6.1.1); `poc2_loud.py`, `poc2b.py` (pyloudnorm vs ebur128/loudnorm, plan_gain); `poc3_click.py` (click, vs_live, 4 cenários); `poc5_pedalboard.py` e teste do Limiter no áudio real; `poc6_qc_librosa.py` (QC e librosa); instalação de torch 2.15, beat-this 1.1.0 e pedalboard 0.9.26 no venv.
**Executado (Windows do Breno, só em `%USERPROFILE%\VSFactory\estudos\musical\`):** venv `venv`, torch CPU, beat-this do git, `poc4_beatthis.py` com `final0` (8, 4 e 1 threads) e `small0`; resultados `poc4_result_final0.json`, `poc4_result_small0.json`; checkpoints em `torch_home\hub\checkpoints\` (~89 MB). Nada fora dessa pasta foi criado ou apagado. O arquivo de teste foi lido, não alterado.
**Lido:** inference.py, postprocessor.py, README e pyproject do beat_this; bt_engine.c, bt_model.h, docs/asio.md e README do BackingTrackLive; README/LICENSE do pedalboard; specs 01, 02, 03.
**Não verificado:** downbeats em música contínua real (3/4, rubato, anacruse); desempenho de Beat This! no stem de bateria de uma música inteira; inferência no container (pesos bloqueados; só extrapolação); madmom, BeatNet, allin1 (não rodados; claims de licença de modelos vêm de memória e precisam ser conferidos); alimiter/loudnorm como limiter; roteamento físico L/R em player real (BackingTrackLive, Reaper etc.) e se o BackingTrackLive aceita um WAV de 2 canais como duas saídas independentes (o código mostra buses mono/estéreo por track, o que sugere que um estéreo vai a uma única bus; **a testar com L/R em stems mono separados**); reprodução com stems reais de Hello Hello; escuta.

## 4. Perguntas e vereditos finais (item 7)

| Item | Veredito | Motivo |
|---|---|---|
| Beat This! | Integrar | MIT, CPU rápida, 50 fps; sempre com revisão humana da grade e `final0` fixado por hash |
| numpy float64 render | Integrar (referência) | Bit-exato com FFmpeg, controle de pico |
| FFmpeg amix | Referência/verificador | Útil como contra-prova; `normalize=0` obrigatório |
| FFmpeg ebur128/loudnorm | Integrar (medidor) | 2 casas via JSON; true peak confiável |
| pyloudnorm | Referência | Sem true peak próprio; −0,04 LU vs FFmpeg |
| Click gerado | Integrar | Código em §6, sem dependência além de numpy |
| Pedalboard | Adiar | GPL-3 e Limiter não respeita teto |
| BackingTrackLive | Referência | Windows-only, click sintetizado interno, tempo de mapa por beat |
| librosa beat_track | Descartar como detector | Erro de oitava medido (166,7 vs 83,3) |
| madmom/BeatNet/allin1 | Adiar | Não executados |

## 5. Onde a spec deve mudar

1. **Spec 02 §7 (Linha de tempo, passo 5) e 03 §7:** declarar o medidor oficial como `loudnorm print_format=json` (2 casas) ou `ebur128=metadata=1`, e proibir ler o Summary do `ebur128` (1 casa; −3,0 em vez de −3,03).
2. **Spec 02 §7 passo 3 e 03 §7:** trocar "FFmpeg amix como render de referência" por "numpy float64 é a referência; amix `normalize=0` é verificação cruzada com tolerância 0 LSB". Registrar que `amix` sem `normalize=0` renormaliza pesos e que `pan`/`amerge` diferem em até 1 LSB. O comando de exemplo funciona no FFmpeg 6.1.1 também (a spec cita 7.1.6; dizer "≥ 6.1").
3. **Spec 02 §7 "Grade e click":** (a) especificar posição = `round(t·sr)` do tempo exato; (b) fixar formato do click (seno com envelope), nível (−6/−3 dBFS), e acento por downbeat; (c) dizer que 176.400 amostras é o comprimento do **pré-roll**; (d) definir o BPM do pré-roll quando a música tem andamento variável ou entrada tardia (sugestão: mediana dos primeiros 4 intervalos do mapa ou BPM informado); (e) indicar que pulsos cujo início ≥ fim são descartados e a cauda é cortada com fade; (f) registrar que Beat This! resolve 20 ms (≈882 amostras), então o click "sample-accurate" é fiel **ao mapa**, não ao ataque real da bateria.
4. **Spec 02 §7 "Grade":** prever que downbeat do Beat This! é frequentemente inconsistente em material difícil; exigir que o downbeat venha **confirmado** pelo Breno (ou por regra de compasso fixo a partir de um downbeat aprovado) antes de acentuar; tratar o stem de baixo solo como fonte proibida de grade; preferir mix original.
5. **Spec 03 §5.2/§6:** acrescentar o SHA-256 e o tamanho do `final0` (81.058.141 B), instruir pré-baixar e passar caminho local, e registrar que o host da JKU não é acessível em todos os ambientes. Corrigir a "tabela de licenças" do Pedalboard: **GPL-3.0** (a spec 03 §7.3 e 02 §7.2 sugerem avaliar sem mencionar a licença) e registrar que o Limiter não serve como teto de true peak.
6. **Spec 02 §7 entregas, `vs_live.wav`:** além de "requer roteamento separado", nomear o teste de aceite (L[:P]==0; R onsets; corr; TP) e prever uma exportação alternativa (stems mono separados `vs_live_L.wav`/`vs_live_R.wav`, mais `beats.json` → mapa `{beat,bpm}` do BackingTrackLive) caso o player trate o arquivo de 2 canais como estéreo.
7. **Spec 02 §7.1:** `plan_gain` está correto; acrescentar a verificação final do arquivo PCM16 (a quantização pode somar ruído de ~0,01 dB no TP; a margem de 0,1 dB cobre) e o aviso de que 0,04 LU de diferença entre medidores é esperado.
8. **Referência cruzada:** o pedido cita "spec 02 seção 8" para os números do click; eles estão na seção 7 (a seção 8 trata do MCP). Corrigir a numeração se houver link.

## 6. Código final de referência

Arquivo `/home/user/estudos/musical-poc/vsfactory_audio.py` (render, click, vs_live, QC). Reproduzido integralmente:

```python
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
```

Exemplo de uso (testado em `poc3_click.py`): `vs, info = build_vs_live(base_float_stereo, 44100, beats_sec, downbeats_sec, bpm=120, beats_per_bar=4, preroll_bars=2)`; `sf.write("vs_live.wav", quantize_pcm16(vs), 44100, subtype="PCM_16")`; `qc_report(vs, 44100, info["preroll_samples"], [len(drums), len(bass)], base_start_silence=44100)`.

Sugestão de CLI de aceite que decorre do trabalho: `vs measure` (loudnorm JSON), `vs render` (numpy), `vs verify-render` (FFmpeg amix, 0 LSB), `vs click`, `vs qc`.

## 7. Arquivos produzidos

- `/home/user/estudos/musical-poc/vsfactory_audio.py` (código de referência)
- `/home/user/estudos/musical-poc/poc1_render.py`, `poc1b_float.py`, `poc2_loud.py`, `poc2b.py`, `poc3_click.py`, `poc4_analise.py`, `poc5_pedalboard.py`, `poc6_qc_librosa.py` e saídas `out/*.txt`, `poc*.txt`
- Windows: `%USERPROFILE%\VSFactory\estudos\musical\poc4_beatthis.py`, `poc4_result_final0.json`, `poc4_result_small0.json`
- Clones: `/home/user/estudos/beat_this`, `BackingTrackLive`, `pedalboard`; venv `/home/user/estudos/envs/musical`
