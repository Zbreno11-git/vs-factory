# Diário de bordo — VS Factory

> Uma entrada por sessão, a mais nova no topo. Narrativa: feito, decidido e por quê, aprendido.

## 17/12/2026 — Sessão 2: primeira música real, separada pelo MVSEP e no PC

**Feito.** Uso de créditos premium do MVSEP desligado pela API (`/app/disable_premium`; `premium_enabled` 1 → 0).
Tennessee Whiskey (Traveller, 4:53) achada por ytmusicapi (candidato único) e baixada com yt-dlp (Opus 118 kbps,
com perdas) → FLAC. Primeiro job real no MVSEP: 1 POST, 159 s. Separação local: 256 s. Mix Natural −18,00 LUFS.
Teste de −2 semitons só no baixo (Rubber Band no FFmpeg): 9 s, mesmo comprimento, ~3 ms de atraso.

**Decidido.** D12: separação local vira padrão (Breno preferiu levemente a local no A/B). D13 proposto: tom só no baixo.

**Achado.** Beat This! deu 150 BPM em 12/8 (contou colcheias): click errado; métrica precisa de correção humana.
yt-dlp no Windows precisou de `yt-dlp[default]` + `deno` (pip). MSST recebia FLAC renomeado para `input.wav` (corrigido).

**Depois.** Breno ouviu −2, −4 e +4 só no baixo e aprovou para palco: D13 aceito. Comparado o Signalsmith Stretch
(com autorização dele): perde 3,6–6,8 dB de ataque contra ±0,9 dB do Rubber Band `crisp`. Entrou `vs mix
--semitones N` (CLI e MCP), com baixo transposto em cache e atraso compensado. Teste de altura media pelo pico do
espectro e falhou à toa (ERROS 3). 30 testes no container.

**Não verificado.** `--semitones` rodado no PC pela CLI; A/B em rock denso e pop.

## 16/12/2026 — Sessão 1: do zero a uma base validada no PC do Breno

**Feito.** Lidas as três specs v3 (o pedido citava v2; o arquivo enviado era v3). Repositório público criado com o
`gh` do PC. Três investigações paralelas com relatórios em `docs/estudos/` (StemDeck, MVSEP/aquisição, processamento
musical), com provas de conceito no container e no Windows. Pacote `vs_factory` com catálogo SQLite, importador,
cliente MVSEP, separação local, render, medição, click, vs_live, QC, CLI e MCP; 25 testes offline. Validação de ponta
a ponta no Windows: setlist (876) importado, montagem separada localmente em 77 s, v1 e v2 a −18,00 LUFS, remix
idempotente sem nova separação, grade em 2,8 s, vs_live com L mudo no pré-roll. Números em
`docs/VALIDACAO-2026-12-16.md`.

**Decidido.** D1–D11 em `docs/DECISOES.md`. A principal mudança de direção proposta: separação local como trilha de
custo zero para prévias, MVSEP reservado ao que vai para o palco (D2).

**Achado.** A montagem do Breno permite medir SDR real (solos e soma do mesmo trecho): ~20 dB de concordância entre
o SC-Former Small local e o Medium do MVSEP. A regra de seleção de versão de ±2 s falha em 3 de 5 músicas reais.
Com normalização a −18 LUFS, baixar o baixo 1,5 dB subiu o ganho comum de +1,31 para +1,91 dB: o balanço muda, o
volume percebido do conjunto fica.

**Não verificado.** Job real no MVSEP (sem chave); qualquer música do repertório; escuta do Breno; roteamento L/R
na mesa e no player; yt-dlp.

**Próximo.** Sessão 2: primeira música real (fonte autorizada) por MVSEP e local, comparação A/B na escuta.
