# Catálogo de erros — VS Factory

> Erros que **o agente** cometeu neste projeto e consegue citar, por classe. Ao achar um defeito, abra este
> arquivo antes de atacar: de que classe daqui isto é uma instância?

## Índice

| Nº | Classe | Ocorrências | Antídoto em uma linha |
|---|---|---|---|
| 1 | Recortei trechos de áudio por tempo arredondado nas duas pontas | 1 | Recorte = início arredondado + comprimento fixo em amostras |
| 2 | Assumi que um arquivo do container existia no PC | 1 | Caminho de dado vem de `VS_DATA_DIR`/inbox, nunca de pasta de estudo |
| 3 | Medi altura pelo pico do espectro num sinal processado | 1 | Altura = média ponderada pela energia na faixa, tolerância em cents |
| 4 | Resumi a saída do detector de batidas pela mediana | 1 | Andamento = nível que cobre mais tempo; conferir troca de nível por trecho |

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

### 3. Medi altura pelo pico do espectro num sinal processado

**17/12/2026 — teste de transposição.** `argmax` do espectro deu 92 Hz onde o alvo era 98 Hz (−2 st de 110 Hz). O
Rubber Band estava certo: num tom puro, o phase vocoder oscila ±3 Hz em torno do alvo (medido em janelas de 0,5 s:
94,8–100,2 Hz), e o pico do espectro inteiro cai em qualquer ponto dessa faixa. O teste é que media mal.

> **Em áudio processado, o pico é instável; a média ponderada pela energia é a medida.**

**O antídoto:** frequência média na faixa da fundamental e tolerância em cents (50 = meio semitom), testada em −4, −2 e +4.

### 4. Resumi a saída do detector de batidas pela mediana

**17/12/2026 — grade de By and By, Paradise City e Tennessee Whiskey.** `bpm_mediana` deu 188 BPM numa música a
~100: o Beat This! (sem DBN) marca colcheias em alguns trechos e perde tempos em outros, e a mediana dos intervalos
caiu no nível rápido. Contar intervalos favorece o nível rápido (o dobro de intervalos no mesmo tempo); os inícios de
compasso também viram meio compasso nesses trechos. Pego quando o Breno pediu confiança nos andamentos.

> **Saída de detector de batida é por trecho; um número só esconde a troca de nível.**

**O antídoto:** BPM local em janelas de 10 s antes de concluir; nível pelo tempo coberto; compasso só com inícios de
trechos sem correção; arquivo de conferência (música + click) para o ouvido do Breno.

**Mesma classe, 17/12 (26, Caamp):** a mediana dos intervalos deu 166,7 BPM numa música estável a ~171: o modelo
marca em quadros de 20 ms e os intervalos só valem 0,34 ou 0,36 s. Andamento agora é batidas por tempo decorrido.
