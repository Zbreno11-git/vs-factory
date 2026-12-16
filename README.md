# VS Factory

Bases de **bateria e baixo** para tocar ao vivo com voz e violão: da lista de músicas até WAVs organizados para
ensaio e palco. CLI Python (`vs`) e servidor MCP local sobre as mesmas operações. Custo zero por padrão.

- Separação: MVSEP SC-Former (API gratuita) ou SC-Former Small local (CPU)
- Mix em float com alvo −18 LUFS / −1,5 dBTP, revisões reaproveitando os stems
- Grade com Beat This!, click com pré-contagem, `vs_live.wav` (L = base mono, R = click)

Comece por [`CLAUDE.md`](CLAUDE.md) e [`PROGRESSO.md`](PROGRESSO.md). Specs em [`docs/specs/`](docs/specs/),
estudos em [`docs/estudos/`](docs/estudos/), validação em [`docs/VALIDACAO-2026-12-16.md`](docs/VALIDACAO-2026-12-16.md).

```powershell
uv venv --python 3.12 .venv
uv pip install -p .venv -e ".[dev,mcp,grid]"
copy .env.example .env   # preencher caminhos e, se houver, MVSEP_API_KEY
.\.venv\Scripts\vs.exe doctor
```

Áudio, banco e segredos nunca entram no Git.
