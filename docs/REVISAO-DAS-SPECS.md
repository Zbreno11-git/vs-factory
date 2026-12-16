# Onde as specs v3 devem mudar

Consolidado das três investigações (`docs/estudos/`) e da validação de 16/12/2026. Cada item traz a evidência.
Recomendação primeiro; o que mudaria a recomendação no fim da linha.

## Mudanças de direção (questionam decisões)

1. **Separação local deixa de ser "alternativa remota"; vira trilha paralela de custo zero.** A spec trata Demucs
   local como plano B. Medido no Ryzen: SC-Former Small (pesos públicos MIT, 40 MB) separa a 0,8× tempo real e, na
   montagem, concorda com o SC-Former Medium do MVSEP a ~20 dB de SDR com vazamento abaixo de −44 dB. Proposta:
   rodar local em toda faixa nova como prévia imediata e mandar ao MVSEP só o que for para o palco. Isso protege a
   cota gratuita (876 músicas = 17,5 dias a 50/dia, se a API aceitar a cota cheia) e elimina a dependência do MVSEP
   para ensaiar. *Muda se:* na primeira música real o Small tiver vazamento audível que o Medium não tem.
2. **Render de referência em numpy float64, não FFmpeg `amix`.** `amix` sem `normalize=0` renormaliza pesos (erro de
   até 551 LSB) e satura PCM16 sem avisar. Com `normalize=0` deu bit a bit igual: fica como verificação cruzada.
3. **Aurora MCP sai das opções de motor.** Bateria + baixo custaria 2 jobs (44 + 41) contra 1 do SC-Former 150,
   fixa WAV 32 bits e depende do app Aurora. Fica como referência de política (nunca repetir POST pago).
4. **StemDeck: adiar, não "P1".** Prova B funciona (importa WAVs externos por tracks/takes), mas exige job `done`
   pré-existente. Motores dele (htdemucs) são inferiores ao SC-Former para o caso. AGPL só como processo externo.
5. **Regra de seleção de versão (±2 s, candidato único) é estreita demais.** Falhou ou caiu em revisão em 3 de 5
   músicas reais testadas. Proposta: tolerância max(3 %, 6 s) sobre a duração modal do MusicBrainz e agrupamento
   de "mesma gravação" antes de decidir.
6. **Pedalboard não entra na cadeia padrão.** É GPL-3.0 e o `Limiter(-1,5)` deixou passar +1,26 dBTP. Dinâmica
   opcional, se vier, precisa de um limiter true-peak próprio ou do FFmpeg, sempre remedido.

## Correções de contrato

7. **MVSEP (confirmado em 16/12/2026):** 150 = SC-Former, sem `add_opt`; pode devolver 6 arquivos (vocals, bass,
   drums, other, instrum, other-predicted); `data.files[] = {type, url, download, bytes, size}`; `separation/get`
   não precisa de token (não enviar); URLs de download são absolutas e regionais (seguir a devolvida); não há
   Retry-After documentado; não premium = 1 job simultâneo; `webhook_url` existe mas exige endereço público.
8. **Medidor:** declarar `loudnorm print_format=json` (2 casas) como oficial. O Summary do `ebur128` tem 1 casa e
   transforma −3,03 em −3,0.
9. **Click:** posição `round(t·sr)` do tempo exato; seno curto com envelope; 176.400 amostras é o comprimento do
   **pré-roll**, não do arquivo; BPM do pré-roll em andamento variável = mediana dos primeiros intervalos ou informado;
   Beat This! resolve 20 ms, então o click é fiel ao mapa, não ao ataque real.
10. **Downbeat precisa de confirmação humana** antes de acentuar. Grade nunca a partir do baixo solo; a mix original
    é mais estável.
11. **Checkpoint do Beat This!:** fixar `final0` por hash (81.058.141 bytes) e caminho local: o host da JKU não é
    acessível em todo ambiente.
12. **yt-dlp** exige runtime JavaScript e entrega sempre áudio com perdas; o Exportify exige playlist do Spotify.
13. **Referências de linha do StemDeck** na spec 03 §4.1 mudaram no SHA `f67b571`; usar as do relatório 01.
14. **Numeração:** os números do click estão na spec 02 §7, não §8.

## Mantido como está (conferido)

- SC-Former 150, saída WAV 16 bits (`output_format=1`), `is_demo=0` explícito, `premium_enabled` como trava.
- `plan_gain` (−18 LUFS, −1,5 dBTP, margem 0,1 dB): reproduzido no teste e no render real.
- Contrato de entregas por música (vs_stereo, click, vs_live L/R, beats.json, metadata.json, quality_report.json).
