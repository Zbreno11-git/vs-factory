# VS Factory | 03 · Auditoria de repositórios e integração de motores

**v3 · 16 de dezembro de 2026 · Guia para a LLM de código no PC de Breno**

Leia primeiro [01 · Visão e decisões](01_Visao_e_Decisoes.md) e [02 · Arquitetura, áudio e MCP](02_Arquitetura_Audio_e_MCP.md). Esta terceira spec orienta a escolha das implementações. A 01 define o que precisa funcionar no palco. A 02 define o que a CLI, o catálogo, os WAVs e o agente entregam. A 03 antecipa a prova dos motores existentes para evitar desenvolver funções que já estão prontas.

## 1. Instrução de partida

> Estude os repositórios abaixo no nível do código. Identifique o ponto de entrada real, siga uma solicitação até os arquivos exportados, leia os testes correspondentes e rode uma prova pequena. Quando um motor existente passar nos critérios musicais e técnicos, integre-o por uma interface estreita. Registre a revisão, os comandos, os artefatos e a decisão. Implemente o caminho mínimo que falta. Comece por uma faixa e termine a primeira sessão com evidência reproduzível.

O caso central é um cantor e violonista que quer transformar um repertório grande, inicialmente sem os áudios locais, em bases de bateria e baixo. O usuário precisa mudar o balanço por linguagem natural, reutilizar as separações, conferir o resultado e tocar offline. A primeira prova pode usar áudio próprio, sinais sintéticos ou arquivos licenciados para o teste.

**Direção após a escuta de Breno.** Priorizar aquisição da gravação certa, criação de um job gratuito no MVSEP e render por FFmpeg. Breno já tem FFmpeg e librosa. Verificar os executáveis e a versão do Python em uso. A prova A/B do StemDeck é uma alternativa posterior, útil quando a API ou a grade local trouxerem um gargalo. A implementação inicial pode avançar sem essa dependência.

**Alcance da v3.** Foram inspecionados código e documentação. Executamos o teste sintético de ganho, baixamos resultados já processados de quatro demos do SC-Former e medimos a soma ao longo das faixas completas. Breno escutou trechos. A API autenticada, o desempenho no Ryzen, o fluxo completo dos outros projetos e o teste de palco continuam pendentes.

## 2. Ordem de estudo e decisão

| Prioridade | Projeto | Pergunta que deve ser respondida | Uso proposto |
|---|---|---|---|
| P0 | [Exportify](https://github.com/pavelkomarov/exportify), [yt-dlp](https://github.com/yt-dlp/yt-dlp) e arquivos locais | Que fração da lista tem a gravação certa e fonte acessível? | Resolução de versão e aquisição conforme a spec 02 |
| P1 | [StemDeck](https://github.com/stemdeckapp/stemdeck) | Consegue renderizar as pistas desejadas, com e sem uma separação própria? | Motor local e referência de edição |
| P0 | [MVSEP Client](https://github.com/matteobarni/mvsep-client) e [API oficial](https://mvsep.com/en/full_api) | A conta gratuita aceita uma faixa no algoritmo 150 e entrega as duas pistas corretas? | Cliente direto inspirado no código Python |
| P0 | [FFmpeg](https://ffmpeg.org/ffmpeg-filters.html) | Conseguimos misturar stems externos com ganhos previsíveis e sincronismo verificável? | Motor de referência e alternativa independente |
| P1 | [Aurora MCP](https://github.com/EricDisero/aurora-mcp) | Quais ferramentas e verificações podem ser usadas individualmente? | Reaproveitar operações de grade e estudar validação de resultados |
| P1 | [Beat This!](https://github.com/CPJKU/beat_this) | Detecta as entradas e os compassos nas gravações de Breno? | Motor de beats e downbeats |
| P1 | [BackingTrackLive](https://github.com/galoryber/BackingTrackLive) | A exportação encaixa no fluxo real de retorno e PA? | Referência de palco e teste de reprodução no Windows |
| P2 | Stemmy, audio-separator-rs, Stem Studio MCP, Guitar Extractor | Existe alguma solução melhor para o gargalo medido? | Consulta dirigida conforme a seção 6 |

P0 é a investigação para a primeira faixa. P1 entra quando a base já está audível. P2 pode esperar uma necessidade concreta. Evite instalar dez aplicativos para produzir dois WAVs.

## 3. Como conduzir a auditoria no PC

1. Inspecionar a pasta e o ambiente. Manter clones de estudo em pasta irmã, fora do repositório do VS Factory. Consultar README, LICENSE, manifests, releases, documentação, testes e issues ligados à função desejada. Identificar quais versões e executáveis o ambiente já possui.
2. Registrar em uma tabela curta o repo, tag ou commit, SHA completo, licença do código e dos pesos, caminhos relevantes, chamada executada, tempo, RAM/VRAM, saída, restrição encontrada e decisão. Criar links permanentes com `https://github.com/OWNER/REPO/blob/SHA/PATH#Lx-Ly` após obter o SHA. Diferenciar commit do repositório e hash de um arquivo.
3. Traçar o fluxo de uma requisição. Confirmar unidade de ganho, taxa de amostragem, atraso de codec, destino, estado de erro e chave do cache. Ler o trecho de implementação antes de assumir o comportamento do README.
4. Rodar a mesma entrada de teste nos dois caminhos comparados. Guardar comandos, versões e relatório técnico. Comparar a escuta em volumes iguais. Medir separação e render em etapas distintas.
5. Classificar cada componente como **integrar**, **referência**, **adiar** ou **descartar**, justificando com evidência. Se uma dependência externa falhar, prosseguir com os testes locais independentes e registrar o bloqueio exato.

Exemplo em PowerShell, a partir de uma pasta de estudo vazia. Usar um clone existente se disponível. O exemplo só baixa o código e localiza pontos de entrada.

```powershell
git clone --depth 1 https://github.com/stemdeckapp/stemdeck.git
git -C stemdeck rev-parse HEAD
git -C stemdeck log -1 --format="%cs %s"
rg -n "get_mixdown|_parse_lane_gains|_render_click_stem|_mixdown_cache_key" stemdeck/app
rg -n "create_job|_create_local_job|_is_recorded_lane|take_id|import_stems" stemdeck/app/api
rg -n "mixdown|count_in|reaper|external.stem|jobqueue" stemdeck/tests
```

Se a referência for adotada, preferir release identificável que contenha os recursos testados. Fixar a versão e manter testes de contrato. Comparar a revisão atual com a auditada quando o nome de uma função mudar. Ler scripts e dependências antes da instalação. Reservar ambientes separados para aplicativos que trazem PyTorch, FFmpeg ou outro Python.

## 4. StemDeck em profundidade · alternativa P1

### 4.1 Roteiro pelo código

| Arquivo ou função | Evidência observada | Como aplicar |
|---|---|---|
| [docs/api.md](https://github.com/stemdeckapp/stemdeck/blob/main/docs/api.md) | HTTP usado pela aplicação web. Inclui health, jobs, eventos, grade, arquivos, reextração e ZIP | Tratar como contrato interno versionado. O projeto avisa que pode mudar entre releases |
| [app/api/jobs.py · create_job](https://github.com/stemdeckapp/stemdeck/blob/main/app/api/jobs.py#L401) | Seleciona o caminho de upload multipart ou URL JSON. O fluxo inicia uma separação | Guardar job_id externo e acompanhar por estado ou eventos |
| [app/pipeline/jobqueue.py](https://github.com/stemdeckapp/stemdeck/blob/main/app/pipeline/jobqueue.py) | Fila serial explícita com enqueue, reorder, discard, snapshot e worker compartilhado | Deixar o motor ordenar sua fila. Persistir a intenção e o vínculo com a execução no SQLite do VS Factory |
| [app/api/stems.py · cache](https://github.com/stemdeckapp/stemdeck/blob/main/app/api/stems.py#L271) | Há cache próprio para mixdown | Guardar um manifesto de render independente. Cache do aplicativo pode expirar |
| [app/api/stems.py · ganhos](https://github.com/stemdeckapp/stemdeck/blob/main/app/api/stems.py#L733) | Valida duas listas paralelas, nomes reconhecidos e valores lineares | Converter dB uma vez, validar números finitos, preservar a ordem |
| [app/api/stems.py · get_mixdown](https://github.com/stemdeckapp/stemdeck/blob/main/app/api/stems.py#L2153) | Exportação por pistas, ganhos, semitons, janela de tempo, click, contagem, efeitos e master | Começar com WAV integral limpo e parâmetros mínimos |
| [app/api/stems.py · loudness](https://github.com/stemdeckapp/stemdeck/blob/main/app/api/stems.py#L2450) e [mastering.py](https://github.com/stemdeckapp/stemdeck/blob/main/app/pipeline/mastering.py) | Planejamento do master, teto e compressão. A medição pede configuração de master | Testar medição e render com a mesma receita. Medir novamente o arquivo exportado |
| [app/api/stems.py · click](https://github.com/stemdeckapp/stemdeck/blob/main/app/api/stems.py#L2794) | Renderiza guia e monta pacote com stems | Investigar click isolado e alinhamento dos arquivos com pré-contagem |
| [app/api/takes.py](https://github.com/stemdeckapp/stemdeck/blob/main/app/api/takes.py) e [resolução das pistas gravadas](https://github.com/stemdeckapp/stemdeck/blob/main/app/api/stems.py#L375) | O mixer também reconhece identificadores de takes e trilhas gravadas | Hipótese para importar arquivos externos. Medir offset e necessidade de projeto anterior |
| [app/main.py](https://github.com/stemdeckapp/stemdeck/blob/main/app/main.py) e [app/core/csrf.py](https://github.com/stemdeckapp/stemdeck/blob/main/app/core/csrf.py) | Aplicação web local e validações de requisição | Seguir o fluxo de cliente suportado pela versão escolhida, com a configuração local padrão |

### 4.2 Prova A · Uma música processada no próprio StemDeck

Seguir o [guia de execução](https://github.com/stemdeckapp/stemdeck/blob/main/docs/build-from-source.md). Preferir o executável ou serviço documentado que exponha a API local. Descobrir a URL e a porta da instalação. Testar com um arquivo local a partir da mesma máquina.

| Passo | Requisição candidata | Conferência |
|---|---|---|
| 1 | GET `/api/health` | Versão, disponibilidade e correspondência com o código estudado |
| 2 | POST `/api/jobs` com multipart file | Guardar job_id. Inicialmente aceitar a configuração padrão de pistas |
| 3 | GET `/api/jobs/{id}` ou GET `/api/jobs/{id}/events` | Acompanhar até o estado final da versão atual. Persistir erro e fase |
| 4 | GET `/api/jobs/{id}/stems/drums.wav` e `bass.wav` | Inspecionar Content-Type e FFprobe. A rota .wav pode servir o formato armazenado. Confirmar PCM ou usar a opção de decodificação documentada |
| 5 | GET `/api/jobs/{id}/beats` | Salvar mapa detectado e distinguir alterações do usuário |
| 6 | GET `/api/jobs/{id}/mixdown.wav?stems=drums,bass&gains=1,1` | Obter uma primeira mix e conferir que omitiu as outras pistas |
| 7 | Repetir o passo 6 com `gains=1,0.841395` | Baixo aproximadamente −1,5 dB em relação à receita anterior. Zero novas separações |
| 8 | GET `/api/jobs/{id}/stems/all.zip?stems=drums,bass&reaper=1` | Conferir caminhos relativos e projeto .rpp caso a versão instalada ofereça esse recurso |

As rotas de mixdown foram localizadas no código. Validar parâmetros, formato de saída e permissões na revisão instalada. Se necessário, comparar com a chamada emitida pela interface local. Um ganho 0,85 representa cerca de −1,41 dB. O cálculo correto para uma indicação em decibéis é `10 ** (db / 20)`. Para reduzir novamente uma mix já alterada, usar a receita base indicada, resolver os valores absolutos e criar nova revisão.

No teste de balanço, deixar master e FX desativados, conferir ausência de clipping e medir o comportamento do ganho comum. Somar apenas drums e bass. Desabilitar inclusão de click no VS limpo. A opção de misturar click na saída exige tratamento separado para o arquivo de palco L/R.

### 4.3 Prova B · Pistas que vieram do MVSEP

**Conclusão da leitura:** o endpoint de criação inspecionado recebe uma gravação ou um link para iniciar separação. O mixer resolve pistas do próprio job e gravações reconhecidas. A documentação consultada não confirmou uma operação dedicada a receber dois WAVs já separados e criar diretamente um projeto de mixagem. Esse é o teste de compatibilidade prioritário.

1. Produzir dois WAVs conhecidos com sinais distintos, início e fim marcados. Repetir depois com dois stems reais do MVSEP. Guardar checksums, canais, amostras e taxa.
2. Procurar na versão instalada por importação de multitrack, stems externos ou criação de projeto com trilhas gravadas. Verificar a possibilidade de inserir as pistas em takes independentes por recurso suportado. Distinguir uma gravação feita na interface de uma importação local de arquivos.
3. Se houver caminho suportado, importar sem separar novamente. Desligar efeitos e alinhamentos automáticos, exportar cada pista em solo e medir a correlação, atraso, duração e alteração de nível. Conferir canais em estéreo e silêncio inicial. Testar de novo após reiniciar o motor.
4. Aprovar como mixer de stems externos somente se o processo for reproduzível, automatizável, sem nova inferência e com sincronismo preservado. Registrar se exige criação prévia de job, interface gráfica ou compressão intermediária.
5. Se depender de editar o banco interno, substituir arquivos escondidos do job ou executar uma separação desnecessária, encerrar a prova e usar o render local. O StemDeck ainda pode resolver o caminho completo para músicas processadas nele.

**Decisão prática.** Se A passar e B falhar, manter dois caminhos válidos. StemDeck processa sua própria fonte e exporta. MVSEP fornece dois WAVs para o renderizador local. Ambos entregam o mesmo contrato de arquivos da spec 02. Essa escolha evita travar o MVP em um recurso incerto.

## 5. MVSEP, validação e agente

### 5.1 Cliente Python e serviço oficial

Ler o [cliente Windows de Matteo Barni](https://github.com/matteobarni/mvsep-client) e acompanhar uma requisição no fonte:

- [create_separation e get_separation](https://github.com/matteobarni/mvsep-client/blob/main/mvsep_client.pyw#L188) montam multipart e consultam o hash. O default da função observado é 2. Para WAV de 16 bits, enviar explicitamente 1. O VS Factory deve passar a política de demonstração privada e validar o perfil conforme a spec 02.
- [parse_stem_files](https://github.com/matteobarni/mvsep-client/blob/main/mvsep_client.pyw#L243) ajuda a entender variações do resultado. Adicionar validação do nome do stem e falhar se houver dois candidatos a baixo ou bateria.
- [worker](https://github.com/matteobarni/mvsep-client/blob/main/mvsep_client.pyw#L1178) e [polling](https://github.com/matteobarni/mvsep-client/blob/main/mvsep_client.pyw#L1257) mostram o ciclo de execução. Preservar o hash em SQLite antes da espera. Filtrar tokens, URLs privadas e dados pessoais dos logs.
- O [catálogo empacotado](https://github.com/matteobarni/mvsep-client/blob/main/algorithms.json) consultado não continha render_id 150. A [API oficial](https://mvsep.com/en/full_api) lista SC-Former em 150. Conferir Get separation types na hora de instalar, guardar a última resposta válida com data e mapear pelo identificador usado no POST. Se houver divergência, avisar antes de escolher outro modelo.

Fazer uma criação real de baixo custo com fonte autorizada e parâmetros da spec 02. O [plano gratuito](https://mvsep.com/en/plans) declara acesso limitado à API. Verificar perfil, modelo, formato e saldo efetivo. Se houver incerteza de cobrança, avançar com arquivos locais. Medir a utilização real sem esgotar cotas de propósito. A decisão de produção deve considerar a possibilidade de processar somente um arquivo remoto por conta.

### 5.2 Aurora MCP e Beat This!

Ler [README e verificações do Aurora](https://github.com/EricDisero/aurora-mcp#separation-checks) e [routes.ts](https://github.com/EricDisero/aurora-mcp/blob/main/packages/shared/src/separation/routes.ts#L56). A rota split-bass observada usa sepType 41 e opções do baixo especializado. A operação de sete pistas orquestra várias rotas. Comparar o número de requisições com a passada única do SC-Former. Uma solicitação de duas pistas ao agente pode gerar várias chamadas cobradas pelo provedor.

Aplicações concretas:

- Descobrir rotas por `aurora_list_separation_routes` e verificar as opções de estimativa. Avaliar `aurora_beat_grid` de forma independente, com um arquivo local e dependências de análise instaladas.
- Inspirar a validação em identidade do job, rótulo exato, duração e família sonora. Mais transientes sugerem bateria e energia de baixa frequência pode sugerir baixo. Os dois sinais contêm graves. Resultados inconclusivos vão para escuta.
- Medir reconstrução apenas quando houver todos os componentes necessários da mesma extração, mesma referência, ganho e alinhamento compatíveis. A soma bateria + baixo deixa voz e harmonia de fora por definição. Uma boa soma dos quatro também não comprova separação limpa.
- O README do Aurora descreve mixagem e exportação finais como operações interativas. Preferir comando direto do motor escolhido para render em lote.

Se o objetivo imediato for somente detectar batidas, experimentar [File2Beats no código de Beat This!](https://github.com/CPJKU/beat_this/blob/main/beat_this/inference.py#L306) e seguir os [exemplos de inferência](https://github.com/CPJKU/beat_this). Testar o processamento em CPU, separando tempo de aquisição de pesos, inicialização e inferência. Rodar na referência inteira e comparar ataques da bateria. Sempre permitir corrigir a grade. Evitar manter simultaneamente Aurora, Beat This! direto e grade do StemDeck se um deles resolver o caso.

## 6. Outros projetos e pontos de aprendizado

| Projeto e fonte | O que estudar | Uso no VS Factory |
|---|---|---|
| [BackingTrackLive](https://github.com/galoryber/BackingTrackLive) | Click separado, saídas para mesa e retorno, transições e andamento informado pelo músico | Ensaiar exportação com instrumentos e click. Conferir se a versão do player aceita a grade pretendida. Um BPM fixo pode derivar em gravações livres |
| [Stemmy](https://github.com/pgotta/Stemmy) | Aplicação Windows, sessões persistentes, fila de playlists, recuperação de falhas e kit de bateria | Consultar antes de construir um frontend ou acrescentar DrumSep. Avaliar recursos exigidos pelo hardware |
| [audio-separator-rs](https://github.com/delusion-lab/audio-separator-rs) | CLI asep, motor local, cliente MVSEP e servidor com fila e semáforo | Se o cliente Python se tornar gargalo, testar a CLI com o modelo exato. Confirmar se expõe todas as opções necessárias e se respeita custo zero |
| [Stem Studio MCP](https://github.com/wassermanproductions/stem-studio/blob/main/mcp/README.md) | Servidor stdio, inspeção de mídia e execução de FFmpeg e worker Python sem abrir Electron | Referência para manter cliente de agente pequeno. Seus alvos de separação são diálogo, música e efeitos de cinema |
| [Guitar Extractor](https://github.com/Haig012/guitar-extractor) | Arquivo ou link, separação, play-along e saídas por faixa | Referência de organização e uso musical. Projeto voltado a guitarra |
| [Demucs](https://github.com/facebookresearch/demucs) e [modelos ZFTurbo](https://github.com/ZFTurbo/Music-Source-Separation-Training/releases) | Inferência offline, modelo por fonte e diferenças de pesos | Usar como alternativa se houver indisponibilidade. Registrar a versão utilizada e medir o tempo em CPU |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp), [Exportify](https://github.com/pavelkomarov/exportify) e [Chromaprint](https://github.com/acoustid/chromaprint) | Aquisição autorizada, catálogo, deduplicação por áudio | Reutilizar utilitários existentes no fluxo da spec 02. Medir a cobertura sobre a lista real antes de prometer escala |

### Licenças e limites de reaproveitamento

A tabela registra evidência da leitura para seleção de dependências. Revalidar a revisão efetivamente adotada, pacotes empacotados, modelos, permissões de áudio e termos do serviço antes de redistribuir.

| Projeto | Evidência | Conduta de engenharia |
|---|---|---|
| StemDeck | [AGPL-3.0](https://github.com/stemdeckapp/stemdeck/blob/main/LICENSE) e [inventário dos modelos](https://github.com/stemdeckapp/stemdeck/blob/main/docs/models.md) | Preferir experimentar a aplicação intacta. Para fork, incorporação, modificação ou oferta em rede, avaliar obrigações da licença e manter rastreabilidade |
| MVSEP Client | [MIT](https://github.com/matteobarni/mvsep-client/blob/main/LICENSE) | Ao reutilizar partes substanciais, conservar o aviso e a licença aplicáveis |
| Aurora | [Manifest do pacote shared](https://github.com/EricDisero/aurora-mcp/blob/main/packages/shared/package.json) declara MIT | Conferir cada pacote, arquivos gerados, código de origem e pesos antes de incorporar |
| Beat This! | [MIT para o código](https://github.com/CPJKU/beat_this/blob/main/LICENSE) | Confirmar as condições dos checkpoints escolhidos |
| Stemmy | [MIT com aviso sobre modelos externos](https://github.com/pgotta/Stemmy/blob/main/LICENSE) | Identificar a licença de cada modelo ativado |
| BackingTrackLive e Stem Studio | [Apache-2.0 no player](https://github.com/galoryber/BackingTrackLive/blob/main/LICENSE) e [no Stem Studio](https://github.com/wassermanproductions/stem-studio/blob/main/LICENSE) | Preservar atribuição e avisos aplicáveis se incorporar código |
| Outros componentes | Termos ainda por conferir na revisão escolhida | Estudar a funcionalidade e confirmar permissões antes de copiar ou distribuir código |

## 7. Render de referência testado com FFmpeg

O teste abaixo foi executado em ambiente Debian com FFmpeg 7.1.6. A operação combina dois arquivos já alinhados. Na primeira execução, usar níveis baixos para preservar margem de pico. A opção normalize=0 mantém os pesos explícitos e a soma pode clipar em material alto. Para música real, calcular em float, medir pico verdadeiro e aplicar ganho comum segundo a spec 02 antes de quantizar.

```powershell
ffmpeg -v error -i drums.wav -i bass.wav -filter_complex "[0:a][1:a]amix=inputs=2:weights=1 0.841395:normalize=0:duration=longest[m]" -map "[m]" -c:a pcm_s16le mix.wav
```

[Referência oficial de amix](https://ffmpeg.org/ffmpeg-filters.html#amix). Usar um caminho novo para cada render. Recusar discrepância de duração relevante antes da soma. A opção longest preserva a maior duração e, sozinha, não detecta uma pista incompleta.

**Protocolo reproduzível.** Criar dois WAVs PCM16 estéreo de 1 segundo, 44.100 Hz, canais iguais. Usar seno de 880 Hz para representar drums e de 110 Hz para bass, amplitude 3.500 em escala inteira, fase inicial zero e amostras ativas no intervalo [4410, 39690). Inserir zero no restante. São frequências de controle, sem pretensão de simular o timbre dos instrumentos. Medir cada variação por projeção de mix sobre o sinal de referência x, em dB, com `20 * log10(dot(mix, x) / dot(x, x))`. Os sinais desse teste são ortogonais. Para músicas com conteúdo correlacionado, testar ganhos por pistas em solo e comparar contra uma soma calculada separadamente.

| Medida no teste executado | Esperado | Observado |
|---|---:|---:|
| Componente 880 Hz | 0 dB | 0,00000 dB |
| Componente 110 Hz | −1,5 dB | −1,49998 dB |
| Amostras por canal | 44.100 | 44.100 |
| Canais | 2 | 2 |
| Máximo absoluto nas margens silenciosas | 0 | 0 |

Esse ensaio valida os coeficientes e a duração do comando. Para o teste musical, acrescentar uma faixa com intro silenciosa e marcações ao longo de toda a música. Medir deriva, preservação estéreo, caudas e transientes. Ouvir as duas pistas, a soma estéreo e a versão mono. Na saída dividida, comparar L com a referência mono e R com o click esperado. Confirmar roteamento físico no ensaio.

### 7.1 Ensaio com quatro separações públicas

**Decisão de produto.** Breno ouviu a montagem e considerou a qualidade profissional no geral, sem perceber vazamento. Escolha para a primeira entrega: usar SC-Former, preservar as pistas e trabalhar a mix separadamente. Não exigir nova comparação de separadores para começar a aquisição.

**Proveniência.** Em 16/12/2026, a [vitrine do SC-Former](https://mvsep.com/en/demo?algorithm_id=150) e o GET de resultados públicos permitiram obter a entrada e quatro saídas por música. Foram 20 arquivos analisados, incluindo as quatro entradas. A última demo está identificada como instrumental. A disponibilidade dos links pode mudar. Nenhum arquivo de áudio é necessário para ler as specs.

| Demo pública e resultado | Formato das saídas | Início do trecho na gravação | Na montagem de 96 s, bateria / baixo / soma |
|---|---|---|---|
| [Hello Hello · Elton John e Lady Gaga](https://mvsep.com/result/20261215060630-63df4805e9-elton-john-hello-hello-ft-lady-gaga.mp3) | MP3 320 kbps | 01:36 | 00:00 / 00:08 / 00:16 |
| [I Get Wet · Andrew W.K.](https://mvsep.com/result/20261216065913-b5cb5cb621-i-get-wet-andrew-wk.mp3) | MP3 320 kbps | 01:04 | 00:24 / 00:32 / 00:40 |
| [In The Street · Big Star](https://mvsep.com/result/20261216052916-ff8531a3ed-in-the-street-single-mix-big-star.mp3) | MP3 320 kbps | 01:28 | 00:48 / 00:56 / 01:04 |
| [Stay Alive · Emilia, instrumental](https://mvsep.com/result/20261215220909-361a06dda9-2-emilia-cv-rie-takahashi-stay-alive-regain-instrumental.flac) | FLAC 16 bits | 01:20 | 01:12 / 01:20 / 01:28 |

A montagem de avaliação MVSEP_Teste_Bateria_Baixo.wav foi entregue separadamente. Cada trecho de oito segundos aparece em solo de bateria, solo de baixo e soma no mesmo ponto musical. Ganho comum de 0,63 e fades de 10 ms, saída WAV estéreo PCM16 a 44,1 kHz. Os valores das tabelas abaixo são das pistas completas sem os fades e o ganho dessa montagem.

| Faixa | Amostras por canal em cada stem do par | Energia do baixo abaixo de 250 Hz | Redução nas regiões de voz forte | Pico de amostra da soma |
|---|---:|---:|---:|---:|
| Hello Hello | 10.844.160 | 98,1% | 33,7 dB | +1,43 dBFS |
| I Get Wet | 9.419.760 | 98,3% | 31,0 dB | +0,92 dBFS |
| In The Street | 7.944.468 | 95,3% | 20,6 dB | +0,57 dBFS |
| Stay Alive | 12.965.390 | 99,9% | Instrumental | −0,26 dBFS |

**Como interpretar.** As duas pistas de cada par eram estéreo a 44,1 kHz e tinham o mesmo número de amostras após decodificação. Esse teste detecta diferenças de comprimento. O alinhamento musical, as viradas e a deriva do click precisam de conferência independente. Os picos acima de zero descrevem a soma em float e indicam risco de saturação ao converter diretamente para PCM inteiro.

A análise espectral auxiliar usou cópias mono a 16 kHz alinhadas à entrada, janela Hann de 1.024 amostras e passo de 512. Para energia grave, somar potências dos bins com centros abaixo de 250 Hz e dividir pela potência de todos os bins do baixo. Para voz, selecionar o 1% de células tempo-frequência mais fortes da pista vocal estimada entre 312,5 Hz e 4 kHz. Para cada música com voz, calcular 10 log10 da energia da gravação original dividida pela energia da base nas mesmas células. Os números indicam redução nessas regiões, incluindo outros instrumentos. A máscara depende da própria estimativa do modelo. Essa análise não determina o vazamento vocal isolado, o SDR nem a fidelidade à sessão de estúdio. O relato de Breno é a evidência perceptiva disponível.

### 7.2 Verificação adicional da mix Natural

**Medição executada na v3.** Em Debian, com os arquivos completos de bateria e baixo, usar FFmpeg amix com pesos unitários e normalize=0. Na primeira passagem, registrar input_i, input_tp e input_lra do loudnorm sobre a soma. Na segunda, aplicar apenas o ganho escolhido pela regra da spec 02, converter em PCM16 a 44,1 kHz em memória e medir novamente as entradas do loudnorm. A saída processada do loudnorm foi descartada. A tabela mede o efeito do ganho comum, sem compressor ou limiter.

| Faixa | LUFS antes | Pico real antes (dBTP) | LRA antes (LU) | Ganho aplicado | LUFS após | Pico real após (dBTP) |
|---|---:|---:|---:|---:|---:|---:|
| Hello Hello | −18,47 | +1,43 | 3,20 | −3,03 dB | −21,50 | −1,60 |
| I Get Wet | −12,40 | +1,00 | 2,70 | −5,60 dB | −18,00 | −4,60 |
| In The Street | −12,97 | +0,80 | 2,20 | −5,03 dB | −18,00 | −4,23 |
| Stay Alive | −14,00 | −0,21 | 8,90 | −4,00 dB | −18,00 | −4,21 |

Duas chamadas reproduzíveis para Hello Hello. Usar as pistas integrais fornecidas pelo resultado com exatamente os nomes de entrada abaixo. O destino null descarta a saída. Ler os campos input_* da medição no stderr.

```powershell
ffmpeg -nostats -i drums.wav -i bass.wav -filter_complex "[0:a][1:a]amix=inputs=2:normalize=0,loudnorm=I=-18:TP=-1.5:LRA=11:print_format=json" -f null -
ffmpeg -nostats -i drums.wav -i bass.wav -filter_complex "[0:a][1:a]amix=inputs=2:normalize=0,volume=-3.03dB,aformat=sample_fmts=s16:sample_rates=44100,loudnorm=I=-18:TP=-1.5:LRA=11:print_format=json" -f null -
```

**Decisão para o piloto.** O ganho linear levou três músicas a −18 LUFS. Hello Hello ficou 3,5 LU abaixo para manter margem de pico. Comparar essa faixa no ensaio com uma versão de dinâmica controlada e, se necessário, um alvo de set mais baixo. Deixar Breno escolher. Comparar ambas em volume equivalente antes de escolher o timbre. Os números de −18 LUFS e −1,5 dBTP são parâmetros de engenharia para o piloto. A aprovação das amostras foi anterior a este segundo ensaio.

### 7.3 Experimento de referência sonora

Começar com [librosa](https://librosa.org/doc/latest/feature.html) para descritores e [FFmpeg](https://ffmpeg.org/ffmpeg-filters.html#loudnorm) para medir e renderizar. Avaliar [Spotify Pedalboard](https://github.com/spotify/pedalboard) com seus efeitos nativos antes de depender de VST3 externos. Medir latência, caudas, ganho de saída e repetibilidade. Fixar versões, parâmetros e taxa de amostragem.

Escolher com Breno uma revisão do próprio repertório como referência. Repetir o teste em três candidatas, uma leve, uma densa e uma de dinâmica variável. Para cada candidata, começar em Natural e aplicar a sugestão limitada da spec 02 em outra revisão. Comparar no mesmo trecho e volume. Registrar preferência, motivo e necessidade de ajuste. Se Breno preferir Natural, manter o preset simples e anotar o que a referência deixou de capturar. Não confundir o WAV de demonstração com o perfil que Breno ainda vai escolher.

## 8. Contratos e decisões para o VS Factory

### Manter o motor substituível

Implementar primeiro o menor conjunto de operações em uso. O próprio manifesto conecta os módulos. A LLM opera por IDs e o worker resolve arquivos. Conservar apenas um responsável por cada efeito e por cada submissão.

| Operação lógica | Entrada | Resultado mínimo |
|---|---|---|
| inspect | fonte local | codec, taxa, canais, duração, amostras, hash e avisos |
| separate | fonte e opções | job externo se houver, modelo efetivo, stems e manifesto |
| analyze_grid | referência e marcadores opcionais | beats, downbeats, origem, alertas e versão |
| render | stems, ganhos absolutos, preset e grade opcional | WAV identificado, métricas e receita |
| export_set | revisões aprovadas, modo e ordem | cópia offline validada, manifesto e pendências |

Implementar os nomes das ferramentas MCP previstos na spec 02. Em vs_plan mostrar explicitamente motor, número de criações, arquivos reutilizados, custo conhecido e pendências. Em vs_mix resolver ganhos relativos contra uma revisão base e conferir que a contagem de separações novas é zero. Se o StemDeck estiver desligado, continuar com os WAVs existentes quando o render solicitado tiver equivalente local. Informar mudança de motor na revisão. Evitar rebaixar qualidade silenciosamente.

### Roteiro de validação

| Cenário | Evidência mínima | Decisão |
|---|---|---|
| Arquivo original → StemDeck → VS | Dois stems, render, nova mix, tempos e número de inferências | Adotar motor local se atender no hardware disponível |
| Dois stems externos → StemDeck | Entrada suportada, sem nova separação, ganho correto e sincronismo | Integrar mixer externo se passar B. Caso contrário adotar FFmpeg |
| Arquivo autorizado → MVSEP → WAVs | Hash persistido, perfil gratuito verificado, nomes e formato corretos | Habilitar o provedor remoto só para operações confirmadas |
| Remixar −1,5 dB duas vezes com mesmo request_id | Uma única revisão nova, mesmo áudio e zero uploads | Corrigir idempotência se repetir o ajuste |
| Encerrar cliente MCP no meio e reiniciar worker | Mesmo hash remoto consultado e fila local recuperada | Corrigir retomada antes de ampliar o lote |
| Música ao vivo e click variável | Downbeats revisáveis e última virada alinhada | Se a grade falhar, manter export estéreo e sinalizar click pendente |
| Cinco faixas em ensaio de aproximadamente 20 minutos | Transições, entradas, volume e roteamento aprovados por Breno | Usar como subconjunto inicial do piloto de dez da spec 01 |

### Resultado esperado da primeira sessão de código

Entregar a menor prova funcional, a tabela de decisões, os comandos exatos para repeti-la e os arquivos produzidos. Incluir um exemplo de pedido a um agente, como “na mix 1, abaixa o baixo em 1,5 dB, preserva a bateria e gera uma nova versão sem chamar o separador”. Comparar a revisão resultante com a referência e indicar o que foi executado, lido ou simulado. Se o acesso externo ainda estiver pendente, deixar o render, o catálogo e os testes de retomada rodando com fixtures.

O primeiro ciclo termina com uma lista importada, cobertura de aquisição medida, uma fonte válida processada até o ponto permitido pela conta e uma comparação de ganho sem nova separação. Se faltar conta ou fonte real, concluir os passos independentes com fixtures e indicar o que ainda precisa de prova. O próximo marco é a calibração com Breno, seguida de ensaio em cinco faixas e do piloto de dez.
