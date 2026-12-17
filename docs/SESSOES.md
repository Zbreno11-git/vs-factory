# Roadmap — VS Factory

Cada sessão é um pacote de 1 a 2 h com fim verificável e entrada no diário.

**Progresso: 1 de 7 fechadas por completo.**

> **Notas de ordem.** (16/12) A fila persistente (spec 02 ordem 4) foi para depois da primeira música real: com uma
> conta gratuita de 1 job simultâneo, o gargalo medido ainda é a aquisição, não a concorrência.

## ▶️ Começar a próxima sessão por aqui

- Sessão: 2
- Primeiro passo: `vs doctor` no PC; conferir `mvsep_api_key_presente: true`
- Ler antes: `CLAUDE.md`, `PROGRESSO.md`, `docs/VALIDACAO-2026-12-16.md`, `docs/estudos/02_mvsep_aquisicao.md`
- Depende do Breno: **sim** — chave do MVSEP no `.env` do PC e uma música do repertório com fonte autorizada

---

## Bloco A — Primeira base real

### ✅ Sessão 1 — Estrutura, estudos e validação de ponta a ponta (16/12)
- [x] Repositório, CLAUDE.md e documentos da software-build
- [x] Três investigações com provas de conceito e decisões
- [x] Catálogo, importador, separadores, render, click, vs_live, QC, CLI e MCP com 25 testes
- [x] Validação no PC com a montagem: separação local, v1/v2, grade, vs_live

### ⬜ Sessão 2 — Primeira música real pelo MVSEP gratuito
- [ ] Perfil gratuito conferido (`premium_enabled == 0`) e catálogo vivo com 150
- [ ] Um job real com faixa autorizada de 30–60 s; hash persistido; interromper e retomar pelo hash
- [ ] Mesma faixa pelo SC-Former Small local; A/B no mesmo volume com o Breno
- [ ] Fixture sanitizada da resposta real em `tests/fixtures/`

### ⬜ Sessão 2b — Tom e métrica (aberta em 17/12 a pedido do Breno)
- [x] `vs mix --semitones N`: Rubber Band só no baixo, atraso compensado por correlação, chave de render inclui N
- [ ] Grade: detectar 12/8 e meio/dobro/triplo do tempo; `vs grid --beats-per-bar/--bpm` para correção humana
- [ ] Tom original por música (estimativa + confirmação do Breno) no catálogo

### ⬜ Sessão 3 — Aquisição e cobertura
- [ ] Provedor de pasta local com leitura de tags; MusicBrainz para duração/ISRC
- [ ] Regra de seleção nova (max(3 %, 6 s), duração modal) com testes das 5 músicas medidas
- [ ] Busca de candidatos (ytmusicapi) só como metadado; `missing_sources.csv` com candidatos

### ⬜ Sessão 4 — Fila recuperável
- [ ] Worker com reserva por lease, `next_attempt_at`, um job remoto por conta, `vs worker --until-idle`
- [ ] Reiniciar no meio e retomar o mesmo hash sem POST novo

## Bloco B — Palco

### ⬜ Sessão 5 — Grade editável e confirmação de downbeat
### ⬜ Sessão 6 — Perfis de mix por referência (A/B em 3 músicas) e aprovação
### ⬜ Sessão 7 — Exportação de set offline, MCP completo e piloto de dez músicas

> **Gatilho escrito:** DrumSep, transposição e painel local só entram quando o piloto apontar o gargalo.
