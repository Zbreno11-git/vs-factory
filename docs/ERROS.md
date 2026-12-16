# Catálogo de erros — VS Factory

> Erros que **o agente** cometeu neste projeto e consegue citar, por classe. Ao achar um defeito, abra este
> arquivo antes de atacar: de que classe daqui isto é uma instância?

## Índice

| Nº | Classe | Ocorrências | Antídoto em uma linha |
|---|---|---|---|
| 1 | Recortei trechos de áudio por tempo arredondado nas duas pontas | 1 | Recorte = início arredondado + comprimento fixo em amostras |
| 2 | Assumi que um arquivo do container existia no PC | 1 | Caminho de dado vem de `VS_DATA_DIR`/inbox, nunca de pasta de estudo |

---

### 1. Recortei trechos de áudio por tempo arredondado nas duas pontas

**16/12/2026 — avaliação da montagem.** `a[int(t0*sr):int(t1*sr)]` em dois sinais deu 348.390 contra 348.391
amostras e o script quebrou no primeiro trecho. Pegou na primeira execução no Windows.

> **Em áudio, dois recortes "do mesmo intervalo" só têm o mesmo tamanho se o comprimento for fixado em amostras.**

**O antídoto:** `i0 = round(t0*sr); a[i0:i0+L]` com `L` único; o mesmo vale para pré-roll e click.

### 2. Assumi que um arquivo do container existia no PC

**16/12/2026 — `vs import --file ...\estudos\setlist.md`.** O setlist só existia nos arquivos do projeto; a CLI
morreu com traceback porque não tratava `OSError`. Corrigido: a CLI devolve `erro:` e código 2; o setlist foi
copiado para `dados\inbox`.

> **Entrada do usuário vive em `inbox/`; a CLI trata arquivo ausente como erro legível.**
