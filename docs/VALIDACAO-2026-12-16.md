# Validação técnica de ponta a ponta · 16/12/2026

Executada no PC Windows do Breno (Ryzen 7 7840HS, 16 GB, sem GPU dedicada, Python 3.12.10, FFmpeg 9.1), commit
`701d345`, pasta de dados `%USERPROFILE%\VSFactory\dados`. Comandos literais e saídas: ver "Como repetir".

## Fonte usada

`MVSEP_Teste_Bateria_Baixo.wav` (96,0 s, PCM16 estéreo 44,1 kHz, SHA-256 `26c6bab3…05f47`). É a montagem da spec 03
§7.1: para 4 músicas, 8 s de bateria solo, 8 s de baixo solo e 8 s da soma no mesmo ponto musical. **Não é uma
música do repertório**: valida o encadeamento do software e permite uma medida objetiva da separação, mas não
substitui a primeira faixa real.

## Resultado por critério do plano

| # | Etapa | Critério | Resultado | Estado |
|---|---|---|---|---|
| 1 | Importação | setlist.md vira catálogo, duplicatas e posições preservadas | 876 linhas válidas, 876 gravações, 0 linhas ruins; reimportar dá 876 repetidas e 0 novas. `missing_sources.csv` gerado | ✅ |
| 2 | Inspeção | ffprobe + SHA-256 + decodificação integral + cópia atômica | `sources/26c6…/original.wav`, pcm_s16le, 2 canais, 96,0 s | ✅ |
| 3 | Separação | stems com mesmo nº de amostras; repetir não cria job | SC-Former Small local: **77,2 s** para 96 s de áudio (0,8× tempo real); 4.233.600 amostras nos dois stems; 2ª chamada reaproveitou em 0,35 s com 0 jobs | ✅ local · ⏳ MVSEP sem chave |
| 4 | Mix Natural | soma float, `plan_gain`, −18 LUFS, teto −1,5 dBTP | v1: ganho comum +1,31 dB → **−18,00 LUFS, −2,18 dBTP** no arquivo exportado; teste do caso −18,47/+1,43 ⇒ −3,03 dB passa | ✅ |
| 5 | Remix | baixo −1,5 dB gera v2 sem nova separação; mesmo request_id devolve v2 | v2 (bass −1,5 dB sobre v1): **−18,00 LUFS, −1,65 dBTP**, `new_remote_jobs: 0`; repetição devolveu v2 com `idempotent_replay: true`. Render em ~6 s | ✅ |
| 6 | Grade e click | Beat This!, 2 compassos de contagem, L = base mono, R = guia, L mudo no pré-roll | Beat This! `final0` em CPU: carga 0,23 s, inferência **2,78 s** para 96 s; 205 beats. vs_live: 8 pulsos de pré-roll, L mudo no pré-roll, correlação L×R −0,0002, 0 amostras ≥ 0 dBFS, TP do L −1,87 dBTP | ✅ técnico · downbeat não confirmado |
| 7 | QC e entrega | relatórios JSON e testes offline | `metadata.json`, `quality_report.json`, `live_report.json`, `beats.json`; pytest 25 passed (container) e 24 passed + 1 skipped (Windows) | ✅ |

## Medida objetiva da separação local (nova nesta sessão)

Como a montagem traz os solos e a soma do mesmo trecho, comparamos a separação local da soma com os solos
(`scripts/avaliar_montagem.py`, bordas de 50 ms descartadas):

| Música | SDR bateria | SDR baixo | Baixo vazando no trecho de bateria solo | Bateria vazando no trecho de baixo solo |
|---|---:|---:|---:|---:|
| Hello Hello | 23,65 dB | 24,51 dB | −55,8 dB | −61,2 dB |
| I Get Wet | 18,65 dB | 18,06 dB | −63,3 dB | −58,5 dB |
| In The Street | 20,71 dB | 22,48 dB | −61,3 dB | −53,3 dB |
| Stay Alive (instr.) | 18,58 dB | 19,43 dB | −43,9 dB | −52,0 dB |
| **Mediana** | **19,68 dB** | **20,95 dB** | | |

**Como ler, com honestidade:**
- A referência são os solos que o próprio MVSEP (SC-Former Medium) estimou, não multitracks de estúdio. O número mede
  concordância do modelo local com o resultado que o Breno aprovou.
- O trecho "soma" contém **só bateria e baixo**: não há voz, guitarra ou teclado para vazar. Numa música inteira a
  tarefa é bem mais difícil; esses SDRs são um teto otimista, não uma previsão.
- Mesmo assim, o resultado diz duas coisas úteis: o encadeamento preserva amostras e alinhamento (senão o SDR
  desabaria), e o modelo local não confunde bumbo com baixo nesses quatro timbres.

## O que ficou pendente e por quê

| Item | Motivo | Próximo passo |
|---|---|---|
| Criação real de job no MVSEP | Sem `MVSEP_API_KEY` da conta gratuita | Breno coloca a chave no `.env` do PC; rodar `vs separate --provider mvsep` em uma faixa autorizada de 30–60 s |
| Música real do repertório | Nenhum áudio do repertório disponível ainda | Escolher 1 música e uma fonte autorizada (arquivo próprio ou comprado) |
| Downbeat/acento | Downbeat do Beat This! não é confiável em material difícil; montagem tem quebras a cada 8 s (75 alertas de salto, esperado) | Confirmação humana do primeiro tempo na faixa real |
| Escuta | Aprovação é do Breno | Ouvir `renders/r8df96943/v1` e `v2` (`vs_stereo.wav`) e `vs_live.wav` |

## Como repetir (PowerShell, na pasta do repositório)

```powershell
vs import --file ..\dados\inbox\validacao.csv
vs import --file ..\dados\inbox\setlist.md
vs add-source --recording r8df96943 --file ..\dados\inbox\MVSEP_Teste_Bateria_Baixo.wav
vs separate --recording r8df96943 --provider msst_local
python scripts\avaliar_montagem.py ..\dados\inbox\MVSEP_Teste_Bateria_Baixo.wav <sep>\drums.wav <sep>\bass.wav
vs mix --recording r8df96943
vs mix --recording r8df96943 --base 1 --bass-db -1.5 --relative --request-id val-r01-ajuste-01
vs grid --recording r8df96943
vs live --recording r8df96943 --revision 2 --bars 2
```
