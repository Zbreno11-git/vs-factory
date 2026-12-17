# VS Factory — instruções para o agente

> Leia isto primeiro, em toda sessão. Carrega **o que não está no código**. Teto: sessão atual e anterior; a mais
> velha desce para `docs/HISTORICO-DO-PRIMER.md`, com corte por tipo (restrição sobe para "Fronteiras", lição vai
> para `docs/ERROS.md`, só narrativa desce). Estrutura de documentos da skill `software-build` do Breno.

## O que é

Ferramenta pessoal do Breno (cantor e violonista profissional) para transformar um repertório grande (876 músicas em
`setlist.md`, ainda sem áudio) em **bases de bateria e baixo** para tocar ao vivo com voz e violão. Uma CLI Python
(`vs`) e um servidor MCP fino chamam as mesmas operações (`src/vs_factory/ops.py`). Catálogo SQLite local, arquivos
fora do Git em `VS_DATA_DIR`. Estado em 16/12/2026: primeiro corte funcional, validado de ponta a ponta no PC
Windows do Breno com a montagem de teste; nenhuma música do repertório processada ainda.

Specs de origem: `docs/specs/` (v3). Estudos que embasam as decisões: `docs/estudos/`.

## O requisito que decide empates

> "Quero entregar minha lista uma vez, escolher como a base deve soar, sair do PC e voltar com arquivos organizados
> para ensaiar. Se eu pedir menos baixo em uma música, quero ouvir a alteração em segundos, usando as pistas que já
> tenho." — Breno, spec 01

E: **custo inicial zero**, arquitetura modular, foco em uso profissional ao vivo, reaproveitar motores existentes.

## Regras invioláveis

- **Custo zero por padrão.** `free_only=true`, `max_paid_credits=0`. O MVSEP só cria job se `premium_enabled` for
  `0` numérico/string; indeterminado bloqueia. Gasto exige configuração explícita do Breno.
- **Nunca reenviar POST de separação.** Hash remoto é salvo antes do polling; falha de transporte no POST vira
  `submission_unknown` e bloqueia reenvio até conciliar (spec 02 §5).
- **Segredos fora do Git e fora do contexto do agente.** `MVSEP_API_KEY` só em `.env` local/ambiente; diagnóstico
  mostra presença booleana; token nunca em query string do `separation/get` nem em log.
- **Stems originais são imutáveis**; toda mudança de ganho cria revisão nova; a anterior fica até passar na escuta.
- **Aprovação é do Breno.** Verificação técnica libera para ensaio; "aprovado" só por decisão expressa dele.
- **Nunca apagar original para liberar espaço.** Escrita atômica (`.part` → valida → renomeia).
- **StemDeck é AGPL:** só como processo HTTP externo em 127.0.0.1, versão fixada; nunca importar `app.*` nem copiar código.
- **Pedalboard é GPL-3.0:** não entra na cadeia padrão. O Limiter dele não respeitou teto de true peak (+1,26 dBTP).
- **Medir antes de virar regra; não afirmar causa que não se mediu.**

## Sessão atual

⚠️ **Sessão 1 (16/12/2026): estrutura, estudos e validação de ponta a ponta.** Concluída. Ver `PROGRESSO.md` e
`docs/VALIDACAO-2026-12-16.md`. Bloqueios que dependem do Breno: chave da conta gratuita do MVSEP e primeira música
real do repertório com fonte autorizada.

## Fronteiras e gatilhos em vigor

| Fronteira | Regra (e o gatilho que a reabre) |
|---|---|
| Separador padrão | **Local, SC-Former Small no PC (custo zero)**, decisão do Breno em 17/12 (D12). MVSEP SC-Former 150 só quando ele reprovar uma faixa na escuta. Conta MVSEP com premium desligado via API |
| Render | numpy float64 é a referência; FFmpeg `amix normalize=0` só como verificação cruzada. Reabre se precisar de efeitos com latência |
| Medidor | FFmpeg `loudnorm print_format=json` (2 casas). Nunca o Summary do `ebur128` (1 casa) |
| Alvo de nível | −18 LUFS integrados, teto −1,5 dBTP, ganho comum linear (`plan_gain`). Reabre após a passagem de som real |
| Grade | Beat This! `final0` na mix original (nunca no baixo solo). O detector troca de nível no meio da música: a grade é normalizada para um período só (`grid.normalize_level`), compasso por pares de inícios em trecho limpo, nota de confiança. `vs grid --bpm/--beats-per-bar/--confirmar` (correção do Breno, sem rodar o modelo de novo); `vs click-check` = música + click para conferir. `vs live` recusa confiança baixa não conferida. Downbeat só acentua após confirmação humana |
| Click | Seno curto com envelope; pulsos em `round(t·sr)`; pré-roll com BPM do início da grade ou informado |
| Tom | Transpor só o baixo (Rubber Band), bateria intocada, compensar atraso medido (D13). `vs mix --semitones N` (±7). Motor R3 com formante (CLI do Rubber Band 4, `VS_RUBBERBAND_BIN`); R2 do FFmpeg se faltar o binário. Transcrição para MIDI foi testada e reprovada ("sem feeling"). Reabre se a escuta reprovar o timbre |
| Frontend | Nenhum nesta etapa (decisão do Breno). Reabre quando ele pedir |
| Fila/worker | Ainda síncrono na CLI. Entra na sessão 3, antes de processar mais de uma música por vez |

## Onde está o quê

| | |
|---|---|
| `PROGRESSO.md` | estado agora e "▶️ retomar aqui" |
| `docs/SESSOES.md` | roadmap em sessões de 1–2 h |
| `docs/DIARIO.md` | uma entrada por sessão |
| `docs/DECISOES.md` | decisões com gatilho de reabertura |
| `docs/ERROS.md` | catálogo de erros por classe — abrir ao achar um defeito |
| `docs/BARRA-DE-PROGRESSO.md` | estado para o Breno, sem jargão |
| `docs/REVISAO-DAS-SPECS.md` | onde as specs v3 devem mudar, com evidência |
| `docs/estudos/` | relatórios das 3 investigações (StemDeck, MVSEP/aquisição, processamento musical) |
| `src/vs_factory/` | `ops.py` (regras), `catalog.py`, `importers.py`, `audio/`, `separators/`, `grid.py`, `cli.py`, `mcp_server.py` |

## Ambientes

- **PC do Breno (alvo):** Windows, Ryzen 7 7840HS, 16 GB, Python 3.12, FFmpeg 9.1, uv. Repo em
  `%USERPROFILE%\VSFactory\vs-factory`, dados em `%USERPROFILE%\VSFactory\dados`, estudos e venvs de ML em
  `%USERPROFILE%\VSFactory\estudos` (MSST com pesos SC-Former Small; checkpoint `final0` do Beat This!).
- **Container de nuvem:** mvsep.com, huggingface.co, dl.fbaipublicfiles.com e cloud.cp.jku.at bloqueados no ambiente
  padrão; existe o ambiente "vs-factory" com esses hosts liberados para sessões novas. Testes rodam offline.

## Comandos

```powershell
uv venv --python 3.12 .venv ; uv pip install -p .venv -e ".[dev,mcp,grid]"
.\.venv\Scripts\pytest.exe                     # portão: 25 testes offline (1 pulado fora do container)
vs doctor | vs import --file X | vs coverage | vs add-source --recording R --file F
vs separate --recording R --provider mvsep|msst_local|import
vs mix --recording R [--base 1 --bass-db -1.5 --relative --request-id ID]
vs grid --recording R | vs live --recording R --revision N --bars 2 | vs review --recording R | vs status
python -m vs_factory.mcp_server                # MCP stdio
```

## Protocolo

- Abrir: ler este arquivo, `PROGRESSO.md` e o trecho de `docs/SESSOES.md` → `git status` → `vs doctor`.
- Fechar: `pytest` lido → duas passadas de revisão com perguntas diferentes → diário, progresso, roadmap, barra →
  commit com o porquê → push.
- Ao achar um defeito: abrir `docs/ERROS.md` antes — de que classe isto é uma instância?
