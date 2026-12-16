# Relatório 02 · MVSEP, clientes, Aurora, aquisição e fallback local

Investigador 2 de 3 · 16/12/2026 · escopo: contrato MVSEP, clientes existentes, Aurora MCP, aquisição de áudio, separação local de custo zero, processamento em lote.

## 0. Resumo executivo

1. O contrato MVSEP foi confirmado com a documentação viva (full_api, baixada em 16/12/2026 pelo PC do Breno) e com o catálogo vivo `/api/app/algorithms` (atualizado em 16/12/2026 09:59). **150 continua sendo SC-Former (vocals, drums, bass, other)**, sem `add_opt`, `price_coefficient` 1, e a saída pode trazer 6 chaves (vocals, bass, drums, other, instrum, other-predicted).
2. **Escrever um cliente fino próprio com httpx** (PoC pronto, 7 testes passam). Nenhum cliente existente serve como dependência: o MIT (mvsep-client) é um app Tk de 1 arquivo com token na query string do GET; os exemplos oficiais não têm licença; o Aurora é TypeScript. Reaproveitar só o conhecimento do formato de `data.files`, confirmado por três clientes independentes: `{type, url, download, bytes, size}`.
3. **Aurora MCP: referência, não dependência.** Para duas pistas ele faria 2 jobs (Drums 44 + Bass 41), contra 1 job do SC-Former 150. Vale copiar a ideia de nunca repetir POST pago (`MVSEP_UNCERTAIN_SUBMIT`) e `aurora_beat_grid` (Beat This!) como teste isolado.
4. **Fallback local medido no 7840HS** (clipe de 30 s, CPU, torch 2.16 cpu): SC-Former Small 32,6 s; htdemucs 18,1 s; htdemucs_ft 57,9 s; SCNet XL 311 s. Extrapolado para 4 min: ~4,3 min, ~2,4 min, ~7,7 min e ~41 min. **Melhor relação qualidade/CPU para bateria+baixo: SC-Former Small (pesos ZFTurbo v1.0.24, 40 MB).** Não é o SC-Former Medium do MVSEP.
5. **A regra de seleção da spec 02 (duração ±2 s, um único candidato) falha ou cai em revisão em pelo menos 3 das 5 músicas testadas** (Alabama, Cash, Chattahoochee; Hotel California depende do filtro de artista) com dados reais do YouTube Music e MusicBrainz. Proposta de algoritmo na seção 5.
6. Cota: 876 músicas a 50 por dia = 18 dias corridos, se a API gratuita aceitar a cota cheia. Isso é hipótese: a página de planos só diz "Limited API access".

## 1. Tabela de repositórios, execução e decisão

SHAs completos dos clones em `/home/user/estudos/<nome>` (git clone --depth 1).

| Repo | SHA | Licença (evidência) | Caminhos lidos (permalink) | Comando / execução | Tempo | Resultado | Decisão |
|---|---|---|---|---|---|---|---|
| matteobarni/mvsep-client | `d086c6dbe544365018f13aa22d30f046be7a5571` (25/11/2026) | MIT ([LICENSE](https://github.com/matteobarni/mvsep-client/blob/d086c6dbe544365018f13aa22d30f046be7a5571/LICENSE)) | [create_separation L188](https://github.com/matteobarni/mvsep-client/blob/d086c6dbe544365018f13aa22d30f046be7a5571/mvsep_client.pyw#L188), [get_separation L200](https://github.com/matteobarni/mvsep-client/blob/d086c6dbe544365018f13aa22d30f046be7a5571/mvsep_client.pyw#L200), [parse_stem_files L243](https://github.com/matteobarni/mvsep-client/blob/d086c6dbe544365018f13aa22d30f046be7a5571/mvsep_client.pyw#L243), [_worker L1178](https://github.com/matteobarni/mvsep-client/blob/d086c6dbe544365018f13aa22d30f046be7a5571/mvsep_client.pyw#L1178) | Lido. `algorithms.json` analisado com Python | n/a | `algorithms.json` empacotado: 117 algoritmos, última atualização 28/07/2026, sem render_id 150; vivo hoje: 132 com 150. `get_separation` coloca `api_token` na query string (vaza em logs). Default `output_format=2` | **Referência** |
| ZFTurbo/MVSep-API-Examples | `8657182fb8bba23fc6edb6a5a5bbb85aef15e88b` (21/06/2025) | **Sem arquivo de licença** (o README não declara) | [api_example2.py create L11](https://github.com/ZFTurbo/MVSep-API-Examples/blob/8657182fb8bba23fc6edb6a5a5bbb85aef15e88b/python_example2/api_example2.py#L11), [get_result L48](https://github.com/ZFTurbo/MVSep-API-Examples/blob/8657182fb8bba23fc6edb6a5a5bbb85aef15e88b/python_example2/api_example2.py#L48), [example3 retry 400](https://github.com/ZFTurbo/MVSep-API-Examples/blob/8657182fb8bba23fc6edb6a5a5bbb85aef15e88b/python_example3/mvsep_client.py#L26) | Lido | n/a | Exemplo oficial: GET `get` só com `hash`; usa `file_info['url']` e `file_info['download']`. O example3 reenvia em 400 com sleep (`continue`), padrão que pode duplicar jobs | **Referência** (sem licença, não copiar) |
| delusion-lab/audio-separator-rs | `a6124cb0e4e73d8b86ddd8bce88cc2463a849ba0` (29/09/2026) | MIT OR Apache-2.0 declarado em `Cargo.toml` L12; **sem arquivo LICENSE** no repo | [mvsep.rs L44 (MvsepFile)](https://github.com/delusion-lab/audio-separator-rs/blob/a6124cb0e4e73d8b86ddd8bce88cc2463a849ba0/crates/audio-separator-core/src/backend/mvsep.rs#L44) | Lido | n/a | Local só faz vocal/acompanhamento (mdx, bs_roformer, mel_band, bs_polarformer): **não separa bateria/baixo**. Cliente MVSEP em Rust confirma `data.files[]={type,url,size,bytes,download}` | **Descartar** como motor; referência do schema |
| EricDisero/aurora-mcp | `30f835ecad587010b7991e4a56e72d0a0328a485` (09/12/2026) | MIT nos `package.json` de cli, mcp e shared; **sem arquivo LICENSE** | [routes.ts](https://github.com/EricDisero/aurora-mcp/blob/30f835ecad587010b7991e4a56e72d0a0328a485/packages/shared/src/separation/routes.ts#L68), [providers/mvsep.ts create L101](https://github.com/EricDisero/aurora-mcp/blob/30f835ecad587010b7991e4a56e72d0a0328a485/packages/shared/src/providers/mvsep.ts#L101), [fetchSeparationStatus L124](https://github.com/EricDisero/aurora-mcp/blob/30f835ecad587010b7991e4a56e72d0a0328a485/packages/shared/src/providers/mvsep.ts#L124), [run-route.ts L95](https://github.com/EricDisero/aurora-mcp/blob/30f835ecad587010b7991e4a56e72d0a0328a485/packages/shared/src/separation/run-route.ts#L95) | Lido | n/a | 56 tools. Split de 7 stems = 3 jobs (40, 37, 41). Drums+Bass = 2 jobs. Usa `output_format: '4'` (WAV 32 bits). Nunca repete POST pago. Beat grid precisa do app Aurora ao lado | **Referência**; `aurora_beat_grid` **adiar** (testar isolado) |
| ZFTurbo/Music-Source-Separation-Training | `629c103b1344de50521bf86881f96a1a1ee14098` | MIT ([LICENSE](https://github.com/ZFTurbo/Music-Source-Separation-Training/blob/629c103b1344de50521bf86881f96a1a1ee14098/LICENSE)) | [docs/pretrained_models.md L68-72](https://github.com/ZFTurbo/Music-Source-Separation-Training/blob/629c103b1344de50521bf86881f96a1a1ee14098/docs/pretrained_models.md#L68) | `inference.py --model_type sc_former` / `scnet` no PC do Breno | ver seção 4 | Funciona em CPU Windows após instalar `matplotlib`, `pedalboard`, `torch_log_wmse`, `loralib`, `transformers` além do requirements enxuto | **Integrar como fallback opcional** (processo separado) |
| PoC 1, `/home/user/estudos/mvsep-poc/` | n/a | código nosso | `mvsep_thin.py`, `fake_server.py`, `test_poc.py` | `python -m pytest -q` (venv `/home/user/estudos/envs/mvsep`) | 4,5 s | 7 passed | **Adotar como base do cliente** |
| PoC 2, ytmusicapi 1.12.4 | n/a | MIT (pip) | `mvsep-poc/poc_ytm.py` | Container: bloqueado (music.youtube.com: 403 do proxy). Repetido no PC do Breno em `%USERPROFILE%\VSFactory\estudos\mvsep\poc_ytm_win.py` | ~20 s | 5 músicas, candidatos com duração, seção 5 | **Integrar** só para candidatos |
| PoC 3, pesos locais | n/a | pesos: ver seção 4 | `bench.py` no PC do Breno | seção 4 | seção 4 | medido em CPU Windows, não no container | **Integrar como fallback** |

Observação sobre licenças: três dos projetos declaram MIT só em manifesto (sem arquivo LICENSE). Para reuso substancial de código, pedir confirmação ao autor ou não copiar.

## 2. Pergunta 1: contrato exato da API MVSEP hoje

Fonte: `https://mvsep.com/en/full_api` (HTML de 349 KB baixado pelo PC do Breno em 16/12/2026 e convertido em texto) e `https://mvsep.com/en/plans` (WebFetch, cópia de 16/12/2026 12:42 UTC). A documentação **não traz** limite de taxa, cabeçalho Retry-After, nem a estrutura interna de `data.files`.

### Endpoints
| Método e URL | Parâmetros | Observação |
|---|---|---|
| POST `/api/separation/create` | `api_token`, `audiofile` (binário) ou `url`, `remote_type` (direct, mega, drive, dropbox), `sep_type` (inteiro, default 20), `preset_id`, `add_opt1..3` (strings), `output_format` (default 0), `is_demo` (default false), `webhook_url` (opcional) | `preset_id` anula `sep_type`, `add_opt*` e `output_format`. Resposta: `success`, `data.link`, `data.hash`; em falha `data.message`. Erros: 400 e 401 |
| GET `/api/separation/get` | `hash`; `mirror=1` (exige `api_token` e cobra 1 crédito); `api_token` opcional | **Não precisa de token** para consultar. O exemplo oficial usa só `hash` |
| POST `/api/separation/delete` e `/cancel` | `api_token`, `hash` | Delete não reembolsa crédito. Job em processamento precisa ser cancelado antes |
| GET `/api/separation/get-remote` | `hash` | não explorado |
| GET `/api/app/algorithms` | `scopes` | Catálogo vivo (132 algoritmos em 16/12/2026) |
| GET `/api/app/user` | `api_token` | `data.premium_enabled` (0 = não permite gastar créditos; 1 = permite), `premium_minutes`, `current_queue`, `long_filenames_enabled`, `name`, `email`, `api_token` |
| GET `/api/app/queue` e `/api/app/queue/summary` | `api_token` opcional | `queued`, `processing`, `ahead`, `estimated_wait_seconds` (null = desconhecido), `throughput_per_min` |

### Novidades que a spec 02 não trata
- **Hosts regionais**: apex `mvsep.com` é geo-roteado (de, de2, sg; hk deprecado). Cada job é guardado na região que o criou. **As URLs de download são absolutas e apontam para a região dona**: seguir a URL devolvida, nunca montar host a mão. Qualquer região consulta qualquer hash.
- **`webhook_url`** existe, mas exige endereço público: não serve para um PC doméstico sem túnel. Manter polling.
- **`output_format`**: 0 mp3 320, 1 wav 16 bits, 2 flac 16 bits, 3 m4a, 4 wav 32 bits, 5 flac 24 bits. A spec 02 (valor 1) está correta.
- **`is_demo`**: "publicar na página demo", default false. O exemplo curl da própria doc usa `is_demo=1`; mandar `0` sempre, explicitamente.
- **Estados** de `get`: `not_found`, `waiting`, `processing`, `done`, `failed`, `distributing`, `merging`. `success=false` quando o hash não existe, foi removido ou expirou. A doc não diz por quanto tempo os arquivos ficam.
- **Concorrência**: não premium = 1 job simultâneo (texto literal da doc).

### Algoritmo 150 (catálogo vivo)
`render_id` 150, nome "SC-Former (vocals, drums, bass, other)", `is_active` 1, `price_coefficient` 1, **sem `algorithm_fields`** (nenhum `add_opt`), `outputs`: vocals, bass, drums, other, instrum, other-predicted. Logo a resposta pode ter até 6 arquivos e o parser deve escolher Drums e Bass por rótulo exato, ignorando o resto (testado no PoC). Comparação: 63 chama-se "BS Roformer Multi" hoje (era "SW" no catálogo de julho), 44 (Drums, add_opt1 default 6, add_opt2 0, add_opt3 0) e 41 (Bass, add_opt1 default 5, add_opt2 0, add_opt3 0), todos com `price_coefficient` 1 e sem `registered_only_keys`.

### Estrutura de `data.files` (três fontes independentes)
- Exemplo oficial: `file_info['url']` e `file_info['download']`.
- Aurora (`fetchSeparationStatus`): `files.map(f => ({url: f.url, filename: f.download, label: f.type}))`.
- audio-separator-rs: `{type, url, size?, bytes?, download?}`.
- mvsep-client (`parse_stem_files`): tenta `url|link|file` e `download|filename|name`; também aceita string pura.

Conclusão: item = `{type: "Drums", url, download: "<arquivo>", bytes, size}`. **Não existe exemplo real do arquivo `type` do SC-Former** (não foi enviada nenhuma separação; não há chave). Por isso o PoC usa `type` e, na falta dele, o sufixo do nome (`_drums.wav`), e falha em caso de ambiguidade.

### Plano gratuito (página /plans)
Registrado grátis: 10 min, 100 MB, 50 separações por dia, 1 job simultâneo, **"Limited API access"** (não define o que é limitado), saída MP3/WAV/FLAC/M4A, prioridade média. Não registrado: sem API, só MP3. Premium (crédito, a partir de US$ 3): 100 min, 1000 MB, ilimitado, lote. **NÃO VERIFICADO**: se `create` com `sep_type=150` e WAV é aceito na conta gratuita, se os 50 por dia valem via API, e rate limit HTTP. Só se descobre com uma chave.

## 3. Pergunta 2: qual cliente reaproveitar

Escrever **cliente fino próprio com httpx** (`/home/user/estudos/mvsep-poc/mvsep_thin.py`, ~90 linhas). Motivos, com evidência:

| Cliente | Problema |
|---|---|
| mvsep-client (MIT) | App Tkinter monolítico, urllib; token na query do GET (L202) e do perfil (L184); catálogo empacotado defasado (sem 150); default `output_format=2` |
| MVSep-API-Examples | Sem licença; example3 reenvia o POST quando recebe 400 (retry loop); exemplos usam o hash direto sem persistência |
| audio-separator-rs | Rust, sem 4 stems local; só o schema vale |
| Aurora | TypeScript; bom desenho de erro (`MVSEP_UNCERTAIN_SUBMIT`), mas preso ao SQLite do app |

Parsing de `data.files` (trecho do mvsep-client, MIT, L243-256, para registro):
```python
for item in files:
    if isinstance(item, str): out.append((item, basename(urlparse(item).path)))
    elif isinstance(item, dict):
        url = item.get("url") or item.get("link") or item.get("file")
        name = item.get("download") or item.get("filename") or item.get("name") or ...
```
Parsing do PoC (rótulo exato, unicidade): `stem_label()` usa `type` em minúsculas, senão regex no sufixo do nome; `pick_stems()` exige exatamente 1 candidato por rótulo e levanta `AmbiguousStems` caso contrário.

### PoC 1: resultado (executado)
Servidor falso local (respostas inventadas no formato acima; 6 arquivos fora de ordem incluindo `Other (predicted)` e `Instrumental`; sequência waiting, processing, done). `python -m pytest -q`: **7 passed**.

| Teste | Prova |
|---|---|
| seleção fora de ordem | Drums e Bass corretos; 1 POST; 3 GET; nenhum `api_token` em query; form com `sep_type=150`, `output_format=1`, `is_demo=0` |
| retomada | cliente "morre" após salvar hash; novo cliente com o mesmo estado: 0 POST novo |
| POST derrubado (conexão fechada) | `SubmissionUnknown`; segunda tentativa bloqueada; 1 POST total |
| 429 com Retry-After | respeita e segue consultando o mesmo hash; 1 POST |
| Drums duplicado | `AmbiguousStems` |
| sem campo `type` | usa sufixo do nome do arquivo |
| 401 | `MvsepError`, sem repetição |

Limites do PoC: o servidor é meu; ele prova a lógica do cliente, não o comportamento real do MVSEP.

## 4. Pergunta 4: fallback local custo zero no Ryzen 7 7840HS

### Medições (executado no PC do Breno, CPU, sem GPU, pasta `%USERPROFILE%\VSFactory\estudos\mvsep\`)
Máquina: Ryzen 7 7840HS, 12,8 GiB visíveis ao Windows. Entrada: trecho de 30 s (10 s a 40 s) de `MVSEP_Teste_Bateria_Baixo.wav` (44,1 kHz estéreo). Torch 2.16.0+cpu. Wall inclui carga do modelo; segunda execução com pesos já em cache.

| Modelo | Origem dos pesos | Wall (30 s) | Pico de RAM | Extrapolado 4 min | SDR publicado (4 stems, Multisong; bass / drums) |
|---|---|---:|---:|---:|---|
| htdemucs | Demucs 4.1.0, dl.fbaipublicfiles | 18,1 s | 1,01 GiB | ~2,4 min | n/d aqui |
| htdemucs_ft | Demucs (4 modelos) | 57,9 s | 1,75 GiB | ~7,7 min | 12,05 / 11,24 (spec 01, fonte MVSEP) |
| SC-Former Small (`sc_former`, `scformer_fp16_musdb_only_sdr_9.0584.ckpt`, 40 MB, release v1.0.24) | GitHub releases ZFTurbo | **32,6 s** | 1,89 GiB | ~4,3 min | 11,14 / 10,84 (docs/pretrained_models.md L72) |
| SCNet XL IHF (`scnet`, `model_scnet_ep_36_sdr_10.0891.ckpt`, 214 MB, v1.0.15) | GitHub releases ZFTurbo | 311 s | 4,92 GiB | ~41 min | 11,94 / 11,58 (L68) |

Na primeira execução o htdemucs_ft levou 94 s por incluir o download dos pesos. A extrapolação é linear (inferência em janelas); não medi uma música inteira.

**Qualidade não foi medida.** O arquivo de teste já é uma mistura bateria+baixo sem referência isolada: não há SDR. Os SDRs acima são números publicados (benchmark de terceiros) e servem só para ordenar.

### Leitura
- Melhor relação qualidade por CPU: **SC-Former Small**: SDR de baixo e bateria acima do htdemucs_ft segundo a tabela publicada, em 56% do tempo e com a mesma ordem de RAM.
- SCNet XL é um pouco melhor no papel, mas 10x mais lento que real time: inviável em lote.
- htdemucs (sem ft) é a opção mais rápida, qualidade inferior.
- Lote de 876 músicas de 4 min: SC-Former Small ≈ 63 h de CPU (~2,6 dias seguidos, sem GPU); htdemucs_ft ≈ 112 h; htdemucs ≈ 35 h.
- **BS-Roformer / MelBand com pesos públicos para bateria+baixo**: no release do ZFTurbo os Roformer de uso geral são vocais ou 4 stems de SDR mais baixo (`model_bs_roformer_ep_17_sdr_9.6568.ckpt` 527 MB; `sub_roformer_base_4stem.ckpt` 207 MB; `mvsep_mega_model_bs_roformer_53_stems_v1.ckpt` 1,37 GB). **NÃO EXECUTADO**: nenhum Roformer foi medido. Há também `dttnet_drumsg32` (20 MB) e `dttnet_bassg32` (16 MB) para extração dedicada, não testados.
- **python-audio-separator 0.49.1**: instalado no venv do PC, **não executado**; sua vantagem seria o catálogo de modelos e download automático, mas para 4 stems ele repassa a Demucs. O MSST direto é mais controlável.
- Peso do SC-Former Small (fp16, treinado em MUSDB) é **menor e diferente** do SC-Former do MVSEP (Medium, treinado com mais dados). Não prometer o mesmo som: a aprovação de Breno foi sobre o modelo do MVSEP.
- Dependências do MSST no Windows: `matplotlib`, `pedalboard`, `torch_log_wmse`, `loralib`, `transformers` além do básico; o `requirements.txt` do repo tem pins antigos (torch>=2.6, `wxpython`, `pyaudio`) que não devem ser instalados em bloco. Saída do MSST é WAV de 32 bits float (10,6 MB por 30 s); Demucs gera 16 bits.

PoC 3 no container Linux: **não executado**. O container bloqueia `download.pytorch.org` e a API de releases do GitHub; as medidas úteis são as do PC com o 7840HS.

## 5. Pergunta 5: aquisição para 876 músicas

### Dados do setlist
O arquivo tem 876 músicas e 371 artistas (cabeçalho). Alguns artistas concentram muito: John Mayer 38, Elvis 21, Stapleton 18, Beatles 16, George Strait 13, Zach Bryan 12. 26 títulos têm parênteses ("Save A Horse (Ride A Cowboy)", "(feat. ...)", "(Acoustic Live)"). Oldies (62) incluem gravações mono dos anos 50/60: separação de mono pior e versão ambígua (mono/stereo/remaster).

### PoC 2 (executado no PC do Breno, ytmusicapi 1.12.4 sem login)
| Música (setlist) | Candidatos (filtro songs) | Problema |
|---|---|---|
| Chris Stapleton - Tennessee Whiskey | `l6_w3887Rwo` 4:54, álbum Traveller | único candidato correto; MusicBrainz: 3 gravações 4:48 (288000 ms), 4:53 (293000), 4:54 (294000); ±2 s falharia contra a mediana de 4:53 por pouco |
| Alabama - Dixieland Delight | `Cz_9IsO0i4Y` 5:23 (The Closer You Get) e `WAaEluiLI1o` 5:18 (coletânea) | duas edições a 5 s uma da outra; vídeo oficial 3:56 é outra edição |
| Alan Jackson - Chattahoochee | `V9dkylrNq1g` e `5-07GBnaudo` 2:29; "(Extended Mix)" 3:57; vídeo oficial 4:05 | os dois "songs" principais têm 2:29, provável edição curta; a versão de álbum está sob o rótulo "Extended Mix" |
| Eagles - Hotel California | `BciS5krYL80` 6:32 (Legacy); "Hotel California (Live)" 6:45; cover "Rock Classic Hits Allstars" 6:34 | cover de banda tributo com duração quase igual à original |
| Johnny Cash - Ring of Fire | `1WaV2x8GXj0` 2:36 e `3yflYJ1zuos` 2:39 | duas masterizações, 3 s de diferença |

MusicBrainz (HTTP direto, 1 requisição por segundo, User-Agent genérico): "Tennessee Whiskey" devolveu 4 recordings com score 88 a 100, ISRC só em 2 deles (`USUM71418088`; um segundo é outra gravação de 3:16).

### Algoritmo de seleção proposto (substitui o item 3 da seção 3 da spec 02)
1. Normalizar artista e título (minúsculas, sem acento; separar qualificadores entre parênteses: feat., live, acoustic, remix, remaster, mono, extended, radio edit).
2. Referência de duração: se houver ISRC (Exportify), consultar MusicBrainz por ISRC. Senão buscar por artista + título e usar o **cluster modal** das durações dos recordings com score ≥ 95 (agrupar por ±3 s). Guardar `ref_ms` e o tamanho do cluster.
3. Candidatos do YouTube Music (`filter=songs`, 5 a 10 resultados). Pontuar: artista exato (peso alto), título exato sem qualificador não pedido, álbum presente, ausência de "live/remix/karaoke/tribute/cover" no título ou artista não pedido.
4. Tolerância de duração: **±3% ou ±6 s, o maior**, não ±2 s. Dentro da tolerância os candidatos formam um "grupo de mesma gravação" (mesma música, edições equivalentes).
5. Seleção automática só se: exatamente um grupo elegível, artista exato, e a duração do melhor candidato dentro da tolerância do cluster do MusicBrainz. Entre membros do grupo, preferir o que tem álbum original (data mais antiga) e vídeo de tipo ATV/art track.
6. Caso contrário, `review` com os 3 melhores candidatos e a diferença de duração.
7. Escolha manual do Breno é gravada e nunca sobrescrita por nova busca.

### Onde o algoritmo falha (com os casos acima)
- **Edições curtas dominam a busca** (Chattahoochee 2:29): a primeira resposta está certa no texto e errada no conteúdo; só a duração denuncia, e só se a referência do MusicBrainz for confiável.
- **Remasters e coletâneas** de durações próximas (Alabama, Cash): cairão em `review` com ±2 s; com ±6 s viram o mesmo grupo e o algoritmo escolhe pelo álbum mais antigo, que pode não ser o que Breno ouviu e tocou.
- **Covers e bandas tributo** com a mesma duração (Hotel California): só o filtro de artista exato ajuda.
- **ISRC ausente** no setlist (a lista vem do Ultimate Guitar e do Cifra Club, não do Spotify): o Exportify só exporta playlists do Spotify, então a cobertura de ISRC exige criar a playlist ou buscar ISRC pelo MusicBrainz, que tem lacunas (2 de 4 acima).
- **Títulos do repertório que o catálogo chama diferente** (parênteses, "feat."); gravações mono de oldies.
- O vídeo é o mesmo conteúdo? Chromaprint deduplica áudio, mas **não prova que é a versão certa** (já dito na spec).

### Ordem prática (custo zero)
1. Biblioteca local do Breno, compras (iTunes, Bandcamp), arquivos já existentes: melhor qualidade, sem ToS de terceiros.
2. Metadados: MusicBrainz por artista+título para duração e ISRC (876 consultas a 1 por segundo ≈ 15 min), cache SQLite.
3. Candidatos: ytmusicapi (sem login; 5 buscas em segundos no PoC), com tolerância e `review` acima.
4. Download: yt-dlp só para o candidato escolhido, lento e individual.
5. `missing_sources.csv` para o resto.

### yt-dlp: o que entrega e riscos
**NÃO EXECUTADO** (instrução: não baixar de YouTube; hosts bloqueados no container). Conhecimento a confirmar no PC: YouTube serve áudio apenas com perdas: Opus (~130 a 160 kbps) e AAC m4a (128 kbps; 256 kbps só com cookies de assinante Premium); nunca lossless. Para o objetivo (bateria e baixo para palco) o limite é a fonte com perdas, não a conversão para WAV. Pela documentação vigente (wiki EJS, cópia de 10/11/2026), YouTube exige runtime JavaScript externo (Deno 2.3+ recomendado, ou Node 22+, QuickJS) e os scripts `yt-dlp-ejs`: dependência a instalar no PC. spotDL (MIT) usa YouTube como fonte de áudio e declara 128 kbps (256 para assinantes), então não melhora a qualidade: **descartar**. Risco de termos: baixar áudio de YouTube costuma violar os termos de serviço do YouTube; enviar o arquivo ao MVSEP depende dos termos do MVSEP (**NÃO LIDOS**). Decisão de uso é do Breno; o sistema deve manter a fonte opcional e desligada por padrão, como a spec 02 já prevê.

## 6. Pergunta 3: Aurora MCP

- **Rotas** (`routes.ts`): `split-vocals` (sepType 40, add_opt1 171), `split-drumsep` (37), `split-bass` (41, add_opt1 5, add_opt2 0); grupos como `drums_full` (44, opções 6/0/0). Cada rota declara `delivers`, `sums` e família de conteúdo para validação.
- **Chamadas por pedido**: split de 7 stems = 3 jobs. Duas pistas bateria+baixo pelo Aurora = **2 jobs** (`drums_full` 44 + `split-bass` 41; o README diz que "extraction shares bundled calls", então pode ficar em 2). Com SC-Former 150 = **1 job**. Dobra o consumo de cota gratuita (50 por dia) e de upload.
- **Gasto**: o README avisa "MVSEP submissions spend premium minutes per planned call" e "status advancement may initiate that spend". `estimateOnly: true` não envia nada. Nenhuma checagem de `premium_enabled` antes de criar, só leitura via `getMvsepUserInfo` (L169); a spec 02 exige bloquear se ligado ou indeterminado.
- **Formato**: fixa `output_format: '4'` (WAV 32 bits); o dobro do tamanho de 16 bits e 100 MB é o teto da conta gratuita (4 min estéreo 44,1 kHz 32 bits float = ~85 MB; música de 5 min estoura).
- **Beat grid** (`aurora_beat_grid`): Beat This!, tempo por ajuste de mínimos quadrados, downbeats, residual de tempo constante, offset para kicks; local e gratuito; mas precisa do venv `~/.venvs/aurora-beats` e do script "no checkout do app ao lado", ou seja, do repositório do app Aurora, que não está neste repo. Melhor chamar Beat This! direto (como a spec 03 já sugere).
- **Validações** (`content-check.ts`): "drums mais transientes, baixo mais energia abaixo de 150 Hz" e somas de reconstrução (-150 dB para modelo único, -37 dB para ensembles). Ideias úteis, não código.
- **Dependência de SQLite e projetos do app Aurora**: o MCP escreve no mesmo banco do app desktop. Não combina com um catálogo próprio.

Veredito: não integrar. Copiar para a nossa spec: (a) estados de erro `uncertain_submit`, (b) política de nunca repetir POST pago, (c) `estimateOnly` como `vs_plan`, (d) testes de soma. Não usar como motor.

## 7. Processamento em lote (fila, cotas, idempotência)

- **Chave de idempotência** do job: SHA-256 dos bytes enviados + `sep_type` + `add_opt*` + `output_format`. O PoC usa `key` externa e grava `submitting` ANTES do POST, `remote_pending` + hash depois; reinício com estado `submitting` e sem hash vira `SubmissionUnknown` (teste passa).
- **Concorrência**: 1 job simultâneo na conta grátis; cliente com 1 worker. O `get` pode ser feito de qualquer região, o download não: seguir a URL absoluta.
- **Cota**: 50 por dia, contador local conservador em janela móvel; ao receber recusa, `quota_wait`. Estimativa condicional: 876 / 50 = 17,5 dias. Cada arquivo respeita 10 min e 100 MB: WAV 16 bits estéreo de 4 min = 42 MB (ok); acima de ~9,5 min estoura o tamanho antes da duração. Enviar FLAC reduz bytes e o tempo de upload (a conversão deve ser sem perdas).
- **Polling**: backoff exponencial com teto e jitter; respeitar `Retry-After`. Rate limit HTTP real: **NÃO VERIFICADO**.
- **Segurança de log**: nunca token na URL (mvsep-client e `getMvsepUserInfo` do Aurora colocam `api_token` na query do `app/user`; a doc oficial não oferece alternativa para `app/user`, mas o `get` não precisa). Redigir `api_token` em exceções.
- **Fallback**: se um item falhar por cota, seguir com o resto e, opcionalmente, rodar SC-Former Small local (≈4,3 min por música) mantendo `provider` e `model` no manifesto para não rebaixar em silêncio.
- **Disco**: o MSST grava 32 bits float; converter para 16 bits ao publicar.

## 8. Pergunta 6: veredito por componente

| Componente | Veredito | Justificativa |
|---|---|---|
| Cliente httpx próprio (PoC 1) | **Integrar** | 7 testes, sem token em query, zero POST duplicado |
| mvsep-client (MIT) | Referência | monolítico, token em query, catálogo defasado |
| MVSep-API-Examples | Referência | sem licença; example3 repete POST em 400 |
| audio-separator-rs | Descartar | local só vocal; MVSEP em Rust é redundante |
| Aurora MCP | Referência (+ beat grid adiado) | 2 jobs em vez de 1; 56 tools; precisa do app; sem LICENSE no repo |
| MVSEP SC-Former 150 | **Integrar** (principal) | catálogo vivo confirma; acesso gratuito via API não verificado |
| SC-Former Small local (MSST) | **Integrar como fallback** | 32,6 s por 30 s; 1,9 GiB; 4,3 min por música de 4 min |
| htdemucs_ft | Referência / fallback secundário | 57,9 s por 30 s; mais lento e pior no papel |
| htdemucs | Adiar | rápido, qualidade menor |
| SCNet XL | Descartar para lote | 311 s por 30 s |
| BS-Roformer/MelBand 4 stems públicos | Adiar | não medidos |
| python-audio-separator | Adiar | instalado, não medido |
| yt-dlp | Integrar como adaptador opcional, desligado por padrão | só áudio com perdas; JS runtime; termos |
| spotDL | Descartar | mesma fonte (YouTube, 128 kbps) sem vantagem |
| ytmusicapi | **Integrar** só para busca | PoC no PC funcionou sem login; container bloqueado |
| MusicBrainz | **Integrar** (duração e ISRC) | 1 req/s; ISRC incompleto |
| Exportify | Adiar | só exporta playlists Spotify; o setlist não vem de lá |
| Chromaprint/pyacoustid | Adiar | deduplicação, não prova versão (não testado) |

## 9. Onde a spec deve mudar

1. **Spec 02, seção 3, seleção de versão, item 3**: trocar "duração dentro de dois segundos" por tolerância max(3%, 6 s) + cluster modal do MusicBrainz + agrupamento de "mesma gravação"; ±2 s mandaria Alabama e Cash para revisão sem critério de desempate, e com um único candidato aceitaria edições curtas (Chattahoochee 2:29).
2. **Spec 02, seção 5**: documentar `data.files[]={type,url,download,bytes,size}`; esperar até 6 saídas do 150 (inclui `instrum` e `other-predicted`) e escolher só Drums e Bass; seguir URLs absolutas (regiões); `get` sem `api_token`; não usar `mirror`.
3. **Spec 02, seção 5**: "o ID 150 identifica SC-Former" está confirmado (catálogo de 16/12/2026). Acrescentar a regra de buscar o catálogo vivo e comparar `render_id` 150 antes de cada lote; o catálogo do mvsep-client está defasado.
4. **Spec 02, seção 8 e spec 03, seção 5**: trocar "Aurora pode reutilizar rotas" por referência: ele usaria 2 jobs para bateria e baixo, fixa WAV 32 bits e depende do app. Remover o Aurora das opções de motor.
5. **Spec 03, seção 5.1**: "default da função observado é 2" no mvsep-client está correto (`output_format=2` = FLAC 16 bits), mas o `get_separation` envia o token na URL; incluir na lista de itens a evitar.
6. **Spec 01, seção 4**: a linha "SC-Former Small com MoisesDB 11,98 / 11,33" provavelmente se refere ao peso `scformer_fp16_musdb_moises_sdr_9.3759` (v1.0.24; associação não confirmada na tabela do repo); o que foi medido aqui é o `musdb_only` (11,14 / 10,84 em Multisong). Citar qual peso. Dizer claramente que o fallback local é um modelo menor que o do MVSEP.
7. **Spec 01, seção 4 e spec 02, seção 6**: estimativa de cota: 876 músicas = 17,5 dias a 50 por dia, e dois limites de arquivo (10 min, 100 MB); enviar FLAC. Estimar o fallback local: ~63 h de CPU para 876 músicas de 4 min.
8. **Spec 02, seção 4**: yt-dlp precisa de runtime JavaScript; áudio sempre com perdas. Colocar em "Ordem prática" o passo 2 (MusicBrainz) antes de buscar candidatos e a limitação de que o Exportify exige playlist Spotify.
9. **Spec 02, seção 5, custos**: `premium_enabled` é 0/1 (0 = não gasta crédito). A checagem da spec está certa; manter e adicionar `app/queue/summary` para estimar espera.

## 10. EXECUTADO vs LIDO vs NÃO VERIFICADO

**Executado**
- PoC 1 (container): cliente httpx contra servidor falso, 7 testes passam.
- Download de `full_api` (HTML) e de `/api/app/algorithms` (1,39 MB) pelo PC do Breno, análise com Python; confirmação de 150, 63, 44, 41.
- PoC 2 (PC do Breno): ytmusicapi 1.12.4 com 5 buscas songs + videos; MusicBrainz por HTTP direto.
- PoC 3 (PC do Breno): Demucs htdemucs e htdemucs_ft, MSST sc_former e scnet em CPU, 30 s, tempo e RAM de pico. Arquivos de trabalho em `%USERPROFILE%\VSFactory\estudos\mvsep\` (venv local `.venv`, `msst/`, `w/`, `in/`, `out/`, logs). Nada enviado ao MVSEP.
- Análise do setlist (contagens).

**Lido**
- Código dos quatro repositórios clonados (SHAs na seção 1), release list de ZFTurbo via API do GitHub (pelo PC), `docs/pretrained_models.md`, README do Aurora, wiki EJS do yt-dlp, README do spotDL, página de planos.

**Não verificado**
- Criação real de job no MVSEP com conta gratuita e `sep_type=150` (sem chave): aceitação, cota diária via API, "Limited API access", rate limit, Retry-After, retenção dos arquivos, `type` literal do 150.
- Qualidade (SDR) dos modelos locais e do MVSEP sobre as músicas do Breno; BS-Roformer/MelBand/DTTNet/python-audio-separator.
- Duração real em música inteira (extrapolação linear).
- yt-dlp: formatos e bitrate reais; termos do YouTube e do MVSEP; Chromaprint; Exportify; MusicBrainz por ISRC em lote; cobertura sobre as 876 músicas.
- PoC 3 no container: bloqueado (download.pytorch.org, API de releases).
