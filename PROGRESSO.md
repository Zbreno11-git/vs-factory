# VS Factory — progresso em curso

> Arquivo de trabalho: descreve a sessão atual. Atualizado a cada etapa.

## ▶️ RETOMAR AQUI — 17/12/2026, noite (America/Sao_Paulo)

**Estado:** sessão 2 com a música real feita; troca de tom no produto (`vs mix --semitones`). Execuções em
background: nenhuma.

**Próximo passo exato:** Sessão 2b, item 2: métrica. Tennessee Whiskey (`r0f8165dc`) saiu a 150 BPM em 12/8; o
click e o pré-roll estão errados. Implementar `vs grid --beats-per-bar/--bpm` (correção humana) e detectar
meio/dobro/triplo antes de gerar o `vs_live` dela.

**Pendência achada em 17/12:** `mix` usa a separação mais recente, não a do provedor padrão (D12). Paradise City
(`r886b5953`) tem local `b0c6bcbe…` e MVSEP `8e999ea1…`; a v3 (Ré, R3) saiu da MVSEP. Falta escolher a separação por
preferência/aprovação.

**Grade (17/12 noite):** By and By 100 BPM 4/4 (detector); Paradise City 100 BPM, 94→113, 4/4 informado por mim
(o detector achou 2); Tennessee Whiskey 50 BPM 4/4 informado por mim (12/8, pulso na semínima pontuada). Nenhuma
confirmada: aguardando o Breno ouvir os arquivos de conferência.

**Não esquecer (só existe aqui):**
- Tennessee Whiskey: separação local `a1a789d3…`, MVSEP `b3bdd801…`; prévias em `dados\previas` e MP3 nos arquivos do projeto.
- Estudo Signalsmith em `%USERPROFILE%\VSFactory\estudos\signalsmith` (pode apagar; resultado em D13).

**Checkpoints da sessão 1:**
| C | Fecha quando | Estado |
|---|---|---|
| C1 | `vs import` do setlist devolve 876 válidas e 0 ruins | ✅ |
| C2 | `pytest` verde no container e no Windows | ✅ 25 passed / 24 passed + 1 skipped |
| C3 | Separação local da montagem com stems de mesmo comprimento | ✅ 4.233.600 amostras, 77,2 s |
| C4 | v2 com baixo −1,5 dB, 0 jobs novos, request_id idempotente | ✅ |
| C5 | vs_live com 8 pulsos de pré-roll e L mudo | ✅ |
| C6 | Job real no MVSEP | ⏳ sem chave |

**Não esquecer (só existe aqui):**
- No Windows, a montagem é `r8df96943`; separação `275bfffa12d5ecfda10905fa`; renders em `dados\renders\r8df96943\v1|v2`.
- Os venvs de ML (MSST e Beat This!) estão em `%USERPROFILE%\VSFactory\estudos`; o `.env` do PC aponta para eles.

**Depende do Breno:**
- Chave da conta gratuita do MVSEP → libera a Sessão 2.
- Uma música do repertório com fonte autorizada → primeira escuta real.
- Ouvir `v1`, `v2` e `vs_live.wav` da montagem → confirma que o encadeamento soa igual ao que ele aprovou.

## Provas desta sessão

| Prova | Comando | Resultado (literal) | Quando |
|---|---|---|---|
| Testes container | `.venv/bin/pytest` | `25 passed in 5.83s` | 16/12 |
| Testes Windows | `.\.venv\Scripts\pytest.exe` | `24 passed, 1 skipped in 19.56s` | 16/12 |
| Separação local | `vs separate --provider msst_local` | `"wall_s": 77.2`, `"ok": true` | 16/12 |
| Reuso | mesmo comando | `"reused": true, "new_remote_jobs": 0` | 16/12 |
| Mix v2 idempotente | `vs mix ... --request-id val-r01-ajuste-01` (2×) | `"revision": 2`, `"idempotent_replay": true` | 16/12 |
| Grade | `vs grid` | `"infer_s": 2.78`, 205 beats | 16/12 |
| Palco | `vs live --revision 2 --bars 2` | `"preroll_pulses": 8`, `"L_mudo_no_preroll": true` | 16/12 |
