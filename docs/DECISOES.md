# Decisões — VS Factory

> O quê, por quê, quem decidiu e o **gatilho escrito** que reabre. Não se reabre sem o gatilho disparar. Produto,
> mercado e dinheiro são do Breno. Restrições vigentes também ficam em "Fronteiras e gatilhos" do `CLAUDE.md`.

| # | Decisão | Por quê (medido) | Quem, quando | Alternativa recusada e por quê | Gatilho para reabrir |
|---|---|---|---|---|---|
| D1 | SC-Former 150 do MVSEP como separador principal | Breno aprovou a escuta das 4 amostras sem vazamento perceptível | Breno, spec v3 | BS Roformer 63, Demucs: menor SDR publicado | API gratuita recusar o 150, perda de ataque ou voz residual audível |
| D2 | SC-Former Small local (ZFTurbo, MIT) como reserva e prévia de custo zero | 0,8× tempo real no Ryzen; SDR mediano ~20 dB contra o Medium na montagem | agente, 16/12 (proposta ao Breno) | htdemucs (2,4 min/4 min, menor qualidade publicada), SCNet XL (~41 min/música) | Vazamento audível na 1ª música real |
| D3 | Projeto independente: CLI Python + catálogo SQLite + MCP fino sobre `ops.py` | Spec 02; uma fonte de regras para CLI e agente | Breno (spec) + agente | Usar StemDeck/Aurora como núcleo: AGPL, acoplamento, jobs extras | Segundo usuário ou necessidade de interface gráfica |
| D4 | Render de referência em numpy float64; FFmpeg amix só como verificação | Bit a bit igual com `normalize=0`; amix sem isso erra até 551 LSB e satura calado | agente, 16/12 | amix como motor | Efeitos com latência na cadeia |
| D5 | Medidor oficial FFmpeg `loudnorm` JSON | 2 casas; pyloudnorm difere 0,04 LU (fica como conferência) | agente, 16/12 | Summary do ebur128 (1 casa) | — |
| D6 | Alvo −18 LUFS / −1,5 dBTP com ganho comum linear | Spec 02 §7.1; v1 e v2 atingiram −18,00 LUFS sem limitar pelo pico | Breno (spec) | Limiter/compressão por padrão | Passagem de som real indicar outro alvo |
| D7 | Beat This! `final0` na mix original; downbeat só com confirmação humana | 2,8 s para 96 s em CPU; downbeats instáveis em material difícil | agente, 16/12 | librosa (erro de oitava: 166,7 vs 83,3 BPM), grade do StemDeck, Aurora | Falha em música com andamento variável |
| D8 | Cliente MVSEP próprio com httpx | Clientes existentes: token na query (MIT), sem licença (oficial), TypeScript (Aurora) | agente, 16/12 | mvsep-client como dependência | — |
| D9 | Sem frontend na primeira etapa | Pedido do Breno | Breno, 16/12 | — | Breno pedir |
| D10 | Repositório público no GitHub | Pedido do Breno ("pode ser público por enquanto") | Breno, 16/12 | Privado | Entrar dado sensível ou áudio (nunca entra) |
| D12 | **Separação padrão passa a ser local (SC-Former Small no PC), custo zero.** MVSEP vira 2ª opção por faixa | Tennessee Whiskey (17/12): A/B no mesmo volume, Breno achou a local "um pouquinho melhor"; medição: volume igual (0,1 dB), grave idêntico, diferença só no baixo 350 Hz–8 kHz (local 1–2 dB a menos) | Breno, 17/12 | MVSEP como padrão (D1): gasta cota sem ganho audível nesta faixa | Breno ouvir uma faixa com equalização ruim ou vazamento; repetir A/B num rock denso e numa pop |
| D13 | Troca de tom só no baixo; bateria intocada | Bateria não tem altura definida; o artefato de pitch shift fica restrito ao baixo. Teste −2 semitons com Rubber Band (filtro do FFmpeg): 9 s para 4:53, mesmo número de amostras, atraso medido ~3 ms a compensar . Em ±4: tremor +0,54/+0,91 dB, ataque +0,55/−0,85 dB, atraso ±4 ms. Comparado com Signalsmith Stretch (MIT): perde 3,6–6,8 dB de ataque; Rubber Band R2 `crisp` fica. **17/12 noite:** em −4 (Paradise City) o R2 tremia e escurecia; R3 com formante tirou o tremido e ficou mais perto do timbre (brilho −2,7 dB contra −3,3/−5,4) e o Breno achou natural → R3+formante é o padrão. Baixo regravado por MIDI (Basic Pitch + FluidSynth) foi reprovado na escuta: as notas ficam, o feeling some | Breno, 17/12 (ouviu −2, −4 e +4: "bom para palco") | Transpor a mix inteira (artefatos em pratos e caixa); procurar gravação no tom (raramente existe) | Escuta do Breno reprovar o timbre do baixo transposto |
| D11 | Pedalboard fora da cadeia padrão | GPL-3.0; Limiter deixou +1,26 dBTP passar | agente, 16/12 | — | Necessidade de VST3 e licença compatível |

## Formato de um gatilho bom
Mensurável, com quem mede, nunca "quando der".
