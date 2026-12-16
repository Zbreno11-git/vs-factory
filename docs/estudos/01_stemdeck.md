# Relatório 01 · StemDeck (investigador 1 de 3)

Escopo: motores de separação, API HTTP local, mixagem, exportação, loudness, fila e integração com o VS Factory.
Base de leitura: specs 01, 02 e seção 4 da 03.

## 1. Tabela de evidências

SHA auditado: `f67b57179e57dddf3db26ef456e295c9bc69903a` (commit de 2026-12-16T15:59:41+00:00, `git clone --depth 1`). Versão reportada pelo servidor: `0.0.1.dev1+gf67b57179`.
Permalink base: `https://github.com/stemdeckapp/stemdeck/blob/f67b57179e57dddf3db26ef456e295c9bc69903a/`
Licença do código: AGPL-3.0-only (`LICENSE`, `pyproject.toml:8`). Licença dos pesos: ver pergunta 1.

| Item | Caminho@SHA (linhas) | Comando / como foi obtido | Tempo | Resultado | Decisão |
|---|---|---|---|---|---|
| Clone e SHA | n/a | `git clone --depth 1` + `git rev-parse HEAD` | segundos | SHA acima | n/a |
| Instalação | `pyproject.toml` | `uv venv --python 3.12` + `uv pip install -e . pytest httpx` (PyPI, torch 2.6 com CUDA libs) | ~4 min | OK. O índice `download.pytorch.org` está bloqueado (403), então foi usado o torch do PyPI | n/a |
| Servidor sobe | `app/main.py` | `uvicorn app.main:app` com `STEMDECK_*_DIR` isolados (igual a `tests/e2e/serve.sh`) | ~15 s | `GET /api/health` 200, `demucs_device=cpu`, `ffmpeg` do PATH, rubberband presente | n/a |
| Suíte (parcial) | `tests/` | `pytest tests/test_click_render.py test_master_export_api.py test_mastering.py test_reaper_project.py test_takes_api.py test_takes_render.py test_beats_api.py test_queue_*.py test_export_limiter.py test_eq_export_api.py test_transpose_export.py` | 90 s | **384 passed, 2 skipped** | A suíte cobre as partes que importam |
| Prova A, parte real | `app/api/jobs.py` L401-L556 (create_job) | `curl -F file=@MVSEP_Teste_Bateria_Baixo.wav -F 'stems=["drums","bass"]' POST /api/jobs` | ~1 s para aceitar | Aceito. Fase analyze (librosa) rodou: LUFS -19,2, pico -3,5 dB, 96,0 s. Fase de separação **falhou**: `model download failed: https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/5c90dfd2-34c22ccb.th` (proxy 403). `SeparationError` em `app/pipeline/separate.py` L683 | **Bloqueio de rede.** Inferência e tempo de CPU **NÃO VERIFICADOS** |
| Prova A, parte mixer | `app/api/stems.py` L2152-L2446 (get_mixdown), L733 (_parse_lane_gains), L271 (_mixdown_cache_key) | Job `done` semeado **sem inferência** com `tests/e2e/seed.py` (script do próprio repo, `_build_job`), 96 s. Depois `GET /mixdown.wav?stems=..&gains=..` | 0,9 s a primeira, 0,15 s repetida | Ver pergunta 2 | Mixer **aprovado** para stems já existentes |
| Prova B | `app/api/takes.py` L1537 (tracks), L801 (takes), L859 (parts), L1064 (finish); `app/api/stems.py` L375-L412 (lane gravada) | Script `/home/user/estudos/stemdeck-poc/provas.py` e `prova_b2.py` | 2,1 s para importar 2 stems de 96 s | **Funciona**, com ressalvas. Ver pergunta 3 | **Viável** como mixer de stems externos, via API de gravação |
| Master/loudness | `app/api/stems.py` L2449; `app/pipeline/mastering.py` | `master=<base64url JSON>` gerado por `encode_master_param`, alvo -14 LUFS, teto -1 | ~2 s | Integrado medido -13,99 LUFS. Pico real medido -0,2 dBTP, **acima do teto de -1** (ver 2) | Usar só com remedição |
| ZIP e REAPER | `app/api/stems.py` L2928; `app/pipeline/reaper_project.py` | `GET /stems/all.zip?stems=<takes>&reaper=1&click=1` | ~3 s | ZIP com 2 WAVs, `click.wav` e `.rpp`; `SAMPLERATE 44100`, `TEMPO 120 4 4`, arquivos relativos, `POSITION 0` | Bom como referência |
| Click e count-in | `app/api/stems.py` L500 (_click_lane); `app/pipeline/click_render.py` L444, L476 | `mixdown.wav?...&click=true&count_in=1` | ~1 s | Duração 98,0 s (96 s + 1 compasso a 120 bpm). Grade usada era a **falsa do seed** | Técnica ok. Detecção real de beats NÃO VERIFICADA |

## 2. Respostas às 6 perguntas

### 1. Motores de separação, licenças, custo em CPU, SC-Former

- Motores (`docs/models.md` L11-L23 e L121-L131; `app/core/stem_models.py`):
  - `htdemucs_6s` (base; vocals, drums, bass, guitar, piano, other). MIT.
  - `htdemucs_ft` (bag de 4 modelos, só para drums e bass). MIT. Pesos baixados do `dl.fbaipublicfiles.com` pelo `torch.hub` (`models.md` L68-L72).
  - `kim_mel_roformer` (só vocais; 913 MB; do Hugging Face, revisão fixada, MIT conforme o model card). O próprio doc relata que o campo de licença do card mudou duas vezes (`unknown`, `gpl-3.0`, `mit`) e que não há arquivo LICENSE.
  - Karaoke 2 (UVR, lead/backing) e Whisper, beat_this, Basic Pitch, YourMT3+ e outros. São auxiliares.
- Em CPU, "Auto" escolhe sempre `htdemucs_6s`. Números de `docs/models.md` L75 e L108, medidos pelo mantenedor em hardware não especificado e "não reproduzidos": fator de tempo real 0,50 para `htdemucs_6s`, 1,84 para `htdemucs_ft` (cerca de 4x), 3,4 para Kim. Isso daria cerca de 48 s, 177 s e 326 s para 96 s de áudio. **Não foi medido por mim** (pesos bloqueados). A doc afirma ganho de ~0,6 dB em drums e bass do ft sobre 6s "em um conjunto de teste do fornecedor".
- SC-Former: `rg -i "sc.?former|scnet|bs.?roformer"` não acha nada nos modelos embutidos. O recurso "My models" (`docs/api.md` L504-L593; `app/core/user_models.py` L62) aceita só `mel_band_roformer` e `bs_roformer`, por arquivo ou link do Hugging Face. O SC-Former (SCNet, outra arquitetura) **não roda**. **Nenhum motor do StemDeck supera ou iguala o SC-Former Medium** na spec 01 seção 4 (baixo 15,5 dB, bateria 14,74 dB). Os Demucs ficam em 12,05 e 11,24 dB nas mesmas tabelas da spec. A comparação é a da spec, não minha.
- "My models" permite declarar stems `vocals, drums, bass, guitar, piano` (`docs/api.md` L538), então um BS-Roformer ou Mel-Roformer de bateria e baixo trazido pelo usuário rodaria, mas "Auto" nunca o escolhe e a licença não é checada (`docs/api.md` L504-L507). Isso **não foi testado** (pesos em Hugging Face bloqueados) e continua sem ser o SC-Former.

### 2. Prova A (POST /api/jobs, stems, mixdown com ganhos)

- Fluxo: `POST /api/jobs` com multipart (`file`, `stems`, `vocal_split`) ou JSON com URL. Extensões aceitas: mp3, wav, flac, mp4, m4a, ogg, opus; limite 400 MB (`app/api/jobs.py` L401-L556; `app/core/config.py` L121). Devolve `{"job_id"}`. Estado em `GET /api/jobs/{id}`. Não há autenticação nem token: a defesa é CSRF e Host (`app/core/csrf.py`). `run.sh` escuta em `0.0.0.0` por padrão (`docs/configuration.md` L59).
- **Parte real executada:** upload aceito, análise rodou, separação falhou por bloqueio de rede (linha da tabela). Logo "POST → stems" ponta a ponta **não foi provado**.
- **Mixdown executado em job semeado:**
  - Unidade de ganho: **linear**, 0 a 4,0 (`stems.py` L124, L733-L757), listas paralelas `stems=a,b&gains=1,0.841395`. Medi a razão de RMS do trecho só com baixo entre as duas receitas: 0,84142, ou **-1,4998 dB**. A conversão `10**(dB/20)` da spec está correta.
  - Taxa e formato: WAV PCM s16le, 44,1 kHz, estéreo, `audio/wav`. 96,0 s. Taxa de exportação vem de `get_export_sample_rate()` (padrão 44,1 kHz). Formatos: wav, mp3, flac, ogg, opus (`flac` e `mp3` testados, 200).
  - Soma: `amix normalize=0` seguida de **limiter de exportação em -1 dBFS** (`app/core/config.py` L836, `app/pipeline/take_render.py` L56; escolha do limiter em `stems.py` L2283). Em nível baixo (pico 0,53) o erro máximo contra a soma de referência foi 3,8e-5, **cerca de 1 LSB de 16 bits**, com atraso 0. Com picos acima de -1 dBFS (soma de bateria e baixo a 0,9), o limiter altera também as amostras vizinhas (erro de até 0,3 numa região abaixo de 0,85) e o pico de saída foi 0,891. **Consequência:** a receita da spec ("ganho linear em cima de stems quentes") precisa prever o limiter.
  - Master: `master=` (base64url JSON `{target, ceiling, comp}`) funciona. Alvo -14 LUFS foi atingido (-13,99), mas o **pico real medido pelo ffmpeg foi -0,2 dBTP com teto declarado de -1**, em sinal sintético com transientes de ruído. Medição própria nas respostas (`X-StemDeck-Loudness-*`, `X-StemDeck-Master-Gain`). Sempre remedir o arquivo exportado.
  - Cache: `_MIXDOWN_CACHE_DIR = CACHE_DIR/"mixdown"` (`stems.py` L185). Chave é hash de versão do render, job_id, extensão, nomes, ganhos com `%.6f`, janela, taxa de exportação, click, pitch, versões dos takes (tamanho e mtime), EQ, master (L271-L330). Segunda requisição igual: 0,15 s contra 0,9 s. O cache tem limite e poda, então é só otimização.
  - Stems servidos: `GET /api/jobs/{id}/stems/{name}.wav` (L1884). Rota `.wav` serve o formato guardado (wav, mp3 ou opus, `STEM_FORMAT_CHOICES` em `config.py` L632). A checagem de PCM com ffprobe ficou para quem tiver separação real.

### 3. Prova B (importar dois WAVs já separados, sem nova inferência)

**Resultado: funciona por um caminho suportado pela API (gravação de takes), mas sem um endpoint de importação.**

Receita executada (`stemdeck-poc/provas.py`):
1. Existir um job com `status=done` (`_job_or_404`, `takes.py` L215-L221). **É a limitação central:** o job só nasce de uma separação ou de um download.
2. `POST /api/jobs/{id}/tracks {"name":..}` → `id` da trilha (L1537).
3. `POST /api/jobs/{id}/takes {"track_id":..}` → `take_id` (L801).
4. `PUT /api/jobs/{id}/takes/{take}/parts/audio?seq=N` com **float32 little-endian intercalado cru**, partes de no máximo 4 MiB (`config.py` L581), `seq` sequencial (L859-L905).
5. `POST .../takes/{take}/finish` com `{"v":1,"timeline":{"first_sample_song_sec":0,"tempo":1.0},"capture":{"rate":44100,"channels":2}}`. Gera `audio.raw.wav` e `audio.wav` alinhado e preenchido ao tamanho dos stems do job (L1064-L1225; `take_render.py` L203-L260, saída `pcm_s16le` 44,1 kHz estéreo).
6. `GET /mixdown.wav?stems=<take1>,<take2>&gains=1,0.84` (lane gravada reconhecida em `stems.py` L375-L412; `_parse_lane_gains` L752).

Medições (stems sintéticos de 96 s com clique de alinhamento em 0,25 s, PCM16 44,1 kHz estéreo, como os do MVSEP):
- Importar dois stems: 2,1 s. Zero inferência (nenhum processo do demucs; só ffmpeg).
- Correlação cruzada do clique: **atraso 0 amostras**. Duração 96,0 s idêntica. Erro máximo de 3,8e-5 (cerca de 1 LSB16) abaixo do limiter.
- `all.zip?stems=<takes>&reaper=1&click=1` aceita takes e gera `.rpp` com uma trilha por arquivo (`stems.py` L2916-L2923, L3039).
- Persistência: após reiniciar o servidor, os 6 takes continuaram no job e mixaram.

Ressalvas que mudam a decisão:
- Precisa de um job `done` de **mesma duração**. Takes mais longos são cortados e mais curtos são preenchidos com silêncio. Sem separação real, a única forma de criar esse job foi o seed do teste, que escreve `registry.json` (mecanismo não suportado para uso). Uma alternativa é subir um job normal do `source` do usuário, o que exige inferência. **Isso derruba o critério "sem nova inferência" para o fluxo real**, a não ser que se aceite o seed.
- O nome dos takes aparece só como `label`, não como `drums`/`bass`. Eles são "lanes gravadas", não stems, e não entram em `lanes=`/Original.
- O take é regravado em 16 bits, 44,1 kHz, estéreo. Um WAV de 24 bits ou 48 kHz perde precisão. Os do MVSEP em 16 bits e 44,1 kHz passam sem perda mensurável (testado só com sintético).
- Pode incluir `latency` e nudge se enviados. Mandei só o mínimo (`placement 0.000 s` no log).
- Isto é a API usada pela interface de gravação. O projeto avisa que a API pode mudar (`docs/api.md` L1-L10).

### 4. Click, count-in e beats

- Motor: **beat_this** (MIT código e pesos, `docs/models.md` L22 e `beat_detect.py` L1-L27) com o downbeat, e **librosa** como reserva offline. Madmom foi rejeitado por licença CC BY-NC-SA. O tracking roda no stem de bateria (`beatgrid.py` L35-L50, preferência `drums`, depois `original`). Saída em `stems/beats.json` com `beats`, `bars`, `bpm`, `detector`, `confidence` e edições do usuário.
- Pesos do beat_this vêm de `https://cloud.cp.jku.at/...final0.ckpt` (`config.py` L1746), 81 MB. **Não testei esse host.** O fallback librosa tem o defeito conhecido de dobrar tempos rápidos.
- Click: `render_click_wav` e `render_count_in_wav` (`click_render.py` L444 e L476) geram WAV mono nos mesmos instantes da grade, com acentos por compasso, grupos (ex.: 3+2+2) e sons predefinidos. `count_in` de 0 a 4 compassos prefixa o áudio e atrasa os stems (`stems.py` L2152 e seguintes). No ZIP o click vem como arquivo próprio e alinhado, **sem** count-in (L2928).
- Executado: click e count-in com grade sintética (+2,000 s, 196 cliques, fórmula bate com 120 bpm). Qualidade da detecção real **não verificada**.
- Reaproveitar: o `beat_this` direto (dependência MIT, sem StemDeck) e `click_render.py` como referência de implementação. Como o código é AGPL, ver pergunta 5.

### 5. AGPL-3.0: HTTP local ou incorporar

- AGPL-3.0 §13: quem modifica e oferece o programa por rede precisa oferecer o código-fonte aos usuários. Usar **o app intacto como processo separado** e falar por HTTP não torna o VS Factory uma obra derivada pela leitura usual (é "comunicação a distância entre programas"), embora isso seja interpretação, não parecer jurídico.
- **Incorporar código** (copiar `click_render.py`, `mastering.py`, `take_render.py`, ou importar `app.*`) faz o VS Factory ser obra derivada e passa a exigir AGPL para ele.
- O produto é de uso pessoal, não distribuído, então o risco prático é baixo, mas a licença da spec (custo zero, sem frontend) fica melhor protegida sem copiar.
- **Recomendação:** nunca importar `app.*` nem copiar trechos. Se usar, só como serviço HTTP local, versão fixada pelo SHA, sem patch. Reimplementar do zero o que for útil (ffmpeg `volume`+`amix`+`alimiter`, conforme spec 02), usando o código apenas como referência de comportamento.
- Atenção: `run.sh` escuta em 0.0.0.0 e a API não tem autenticação (`docs/configuration.md` L59, L173). Subir com `HOST=127.0.0.1`.

### 6. Veredito por parte

| Parte | Veredito | Motivo |
|---|---|---|
| Separação (motores) | **Descartar** como motor principal | Não tem SC-Former nem arquitetura equivalente; htdemucs fica abaixo do SC-Former pelos números da spec. Útil só como reserva offline (MIT, 0,5x tempo real em CPU segundo o mantenedor, não medido) |
| Mixer (ganhos, ffmpeg) | **Referência** | Comportamento correto e testado (linear, `amix normalize=0`, limiter -1 dBFS). Fácil de reimplementar em 30 linhas de ffmpeg |
| Prova B (importar stems externos) | **Adiar** | Funciona, mas exige um job `done` existente e usa API de gravação (float32 cru). Não vale o acoplamento |
| Click e count-in | **Referência**, e usar `beat_this` direto | Boa lógica de grade; pesos fora do bloqueio a confirmar |
| Export (all.zip, .rpp, mixdown) | **Referência** | `.rpp` simples e correto; o VS Factory pode gerar o seu |
| Loudness/master | **Referência com cautela** | Medição ok, mas o teto não foi respeitado no meu teste (-0,2 dBTP contra -1). Remedir sempre |
| Fila (jobqueue) | **Descartar** | Fila serial em memória, acoplada ao StemDeck. A spec já prevê SQLite próprio |

## 3. Executado, lido e não verificado

**EXECUTADO**
- Clone, SHA, instalação em venv, servidor local, 384 testes selecionados.
- Upload real (`POST /api/jobs`) até a falha de download dos pesos.
- Mixdown WAV/FLAC/MP3, ganhos lineares, cache, master e loudness, ZIP com `.rpp`, click, count-in, importação via takes, persistência após reinício, tudo em job semeado com sinais sintéticos de 96 s.

**LIDO** (sem execução)
- `docs/models.md`, `docs/api.md`, `stem_models.py`, `jobqueue.py`, `beat_detect.py`, `beatgrid.py`, `mastering.py` (documentação), `reaper_project.py`, rotas de `jobs.py`, `stems.py`, `takes.py`.
- Taxas de tempo real da separação (do `docs/models.md`).

**NÃO VERIFICADO**
- Qualquer inferência (Demucs, ft, Kim, beat_this): `dl.fbaipublicfiles.com` e `files.stemdeck.app` bloqueados; `cloud.cp.jku.at` não testado.
- Qualidade musical, tempo de CPU real, rota `stems/drums.wav` com saída real do Demucs (PCM ou não).
- Detecção de beats em música real. O servidor ficou na fase `analyzing`/`separating`; os beats do job semeado são sintéticos.
- Importação com stems reais do MVSEP (só sintéticos, 16 bits 44,1 kHz).
- Overshoot do master com música real.
- Ações por `Playwright`/interface, desktop app, Docker.

## 4. Onde a spec deve mudar

1. **Seção 4 da spec 03 (Prova B):** trocar "não confirmou operação dedicada" por "existe via `POST tracks/takes/parts/finish` mas exige job `done`; separar o fluxo em 'StemDeck processa a própria fonte' e 'renderer local com WAVs do MVSEP'". A decisão prática da spec ("dois caminhos") está certa e deve virar o padrão. Marcar a Prova B como **adiada**, não como pré-requisito.
2. **Unidade e limiter:** a spec 02 deve dizer que o render local precisa de limiter, ou um teste de pico, e que ganho linear `10**(dB/20)` está confirmado. No StemDeck o limiter -1 dBFS altera amostras vizinhas ao pico; o VS Factory deve **escolher** se quer isso (recomendo ganhos de saída com folga e medição, não limiter silencioso).
3. **Rotas citadas na spec 03 L4.1:** as linhas de `stems.py` (#L271, #L733, #L2153, #L2450, #L2794) mudaram neste SHA. Usar os números deste relatório: cache L271, ganhos L733, get_mixdown L2152, loudness L2449, zip L2928, click L500. O L2794 citado é `_render_click_stem` (função interna), não rota: o click isolado vem em `all.zip?click=1`.
4. **Mastering:** não prometer teto de pico por causa do StemDeck; remedir o arquivo exportado (a spec já pede). Meu teste mostrou -0,2 dBTP com teto -1.
5. **Custo em CPU:** substituir qualquer estimativa de tempo do StemDeck por medição própria. Ele só entra como reserva MIT.
6. **Beats:** recomendar `beat_this` (MIT) como dependência direta e testar a disponibilidade do host de pesos; librosa só de reserva.
7. **AGPL:** registrar a regra "StemDeck só como processo externo, nunca importar, nunca copiar". Incluir bind em `127.0.0.1`.

Arquivos de prova: `/home/user/estudos/stemdeck-poc/` (`seed_poc.py`, `serve.sh`, `provas.py`, `prova_b2.py`, `prova_c.py`, `ext_*.wav`, `mix_*.wav`, `master.wav`). Ambiente: `/home/user/estudos/envs/stemdeck`. Clone: `/home/user/estudos/stemdeck`.
