# VS Factory | 01 · Visão do produto e decisões

**Breno Zamponi · 16 de dezembro de 2026 · v3 · Direção após a escuta de Breno**

Leia em seguida [02 · Arquitetura, áudio e MCP](02_Arquitetura_Audio_e_MCP.md) e [03 · Auditoria e ensaios](03_Auditoria_de_Repositorios_e_Motores.md). A v3 incorpora a avaliação das amostras públicas e a proposta de uma sonoridade própria para o repertório.

## 0. Ponto de partida para quem vai implementar

**Breno aprovou a qualidade da separação nas quatro amostras.** Na escuta de bateria, baixo e da soma, considerou o resultado profissional e não percebeu vazamento. Seu próximo objetivo musical é ajustar a mix ao próprio gosto. O SC-Former passa a ser a primeira escolha para o piloto. Reabrir a comparação de modelos apenas quando houver uma razão concreta, como falha de acesso, perda de ataque ou voz residual audível em outra faixa.

| Etapa | Resultado conhecido | Próxima evidência |
|---|---|---|
| Escuta | Quatro trechos de oito segundos, cada um em três apresentações. Arquivo de teste de 96 s | Faixas inteiras do repertório tocadas com voz e violão |
| Análise | Pistas de bateria e baixo com o mesmo número de amostras em cada par. Três somas excederam 0 dBFS | Conferir alinhamento musical e comportamento após render e soma mono |
| Aquisição | Breno ainda precisa obter os áudios das músicas | Importar a lista e obter uma versão correta em qualidade adequada |
| MVSEP | Leitura de resultados públicos e download dos stems funcionaram | Criar e acompanhar um job do próprio usuário em modo gratuito |
| Mix | Breno já possui FFmpeg e librosa. Ganho linear testado em quatro bases | Definir a primeira mix de referência com Breno |
| Palco | Formato de entrega proposto | Aprovar grade, retorno, click, mono e transições no equipamento real |

As demos são evidência de viabilidade. As aprovações de separação, referência sonora e revisão de palco são decisões distintas. O primeiro set continua vazio até a seleção e aprovação das faixas reais. As medições, limitações e fontes estão na [seção 7.1 da auditoria](03_Auditoria_de_Repositorios_e_Motores.md).

## 1. O show que queremos viabilizar

Breno canta e toca violão profissionalmente. Quer levar para o palco a bateria e o baixo de gravações que já conhece, preservando o groove, as viradas, as pausas e a dinâmica. A voz e o violão entram ao vivo. Aqui, **VS** é a base de acompanhamento reproduzida durante a apresentação. **Stems** são as pistas estimadas pela separação de áudio. Elas podem carregar resíduos de outros instrumentos.

O acervo inicial é um repertório grande, ainda sem os áudios baixados. A quantidade e o formato da lista ainda estão em aberto. Conseguir cada gravação, ouvir se é a versão certa, abrir um separador, baixar os resultados, ajustar a mix e organizar os arquivos pode consumir semanas. O produto deve assumir esse trabalho repetitivo e mostrar a Breno onde sua escuta muda a decisão.

> Quero entregar minha lista uma vez, escolher como a base deve soar, sair do PC e voltar com arquivos organizados para ensaiar. Se eu pedir menos baixo em uma música, quero ouvir a alteração em segundos, usando as pistas que já tenho.

Primeiro destino de execução sugerido é o mini PC Windows com Ryzen e 16 GB. Os WAVs também precisam abrir na DAW do Mac Intel com Ventura. O notebook Debian pode assumir a fila no futuro. A reprodução do show deve funcionar offline, inclusive com o agente e o serviço de separação desligados.

## 2. O que já está definido e o que testar

| Assunto | Direção | Estado |
|---|---|---|
| Utilização | Preparar bases de bateria e baixo para voz e violão, em lote | Necessidade de Breno |
| Entrada | Começar pela lista, localizar a gravação e obter o áudio na melhor qualidade viável | Necessidade de Breno |
| Custo | Priorizar ferramentas abertas e operação gratuita. Prever custo zero como configuração inicial | Preferência de Breno |
| Controle | Permitir pedidos em português a uma LLM de código, incluindo ajustes em músicas já processadas | Necessidade de Breno |
| Separação | SC-Former do MVSEP como motor principal e armazenamento dos dois stems originais | Qualidade aprovada nas amostras. Acesso gratuito autenticado a validar [1–3] |
| Aplicação | Projeto independente, CLI em Python, catálogo local e MCP fino sobre a mesma lógica | Recomendação para o primeiro build |
| Musicalidade | Preservar tempo e tom da gravação por padrão. Fazer balanço leve e reversível | Recomendação a validar tocando |
| Saída ao vivo | Estéreo para ensaio. Canal esquerdo com base mono e direito com click apenas se a mesa e o retorno aceitarem essa ligação | Proposta dependente do equipamento |
| Escala | Piloto de dez versões antes de processar o acervo inteiro | Recomendação, tamanho ajustável |

Decisões ainda abertas incluem a origem do repertório, a DAW e interface de palco, o orçamento para faixas ausentes, a necessidade de click contínuo ou só contagem e o padrão de volume. Escolher valores de teste versionados para avançar. Registrar o que foi testado e o que foi aprovado.

## 3. Como deve ser usar

### 3.1 A primeira sessão começa sem arquivos de música

Breno informa artista, título e, quando souber, versão. Um CSV exportado pelo Exportify pode acrescentar álbum, ISRC e duração [4]. Aceitar também texto simples, planilha convertida em CSV ou pasta local. A mesma música pode aparecer em dois sets. O sistema preserva a ordem dos dois e reutiliza a gravação correspondente.

O primeiro resultado útil é um inventário. Ele mostra quantas gravações foram identificadas, quais têm fonte acessível, quais têm opções conflitantes, quais exigem aquisição e quantas separações novas seriam necessárias. Mostrar a causa de cada pendência e uma ação curta. Exemplo de tela em texto, com dados fictícios:

| Faixa desejada | Achado | Ação |
|---|---|---|
| Maré Baixa · Estúdio | Arquivo FLAC da coleção, duração compatível | Pronta para processar |
| Farol · Ao vivo 2019 | Apenas edição de estúdio | Escolher outra fonte |
| Rua de Pedra · Original | Duas versões com duração semelhante | Ouvir e escolher |
| Maré Baixa · Segundo set | Mesmo arquivo do primeiro set | Reaproveitar |
| Volta ao Sul | Metadados localizados, sem arquivo disponível | Adicionar fonte ou deixar pendente |

A seleção manual de uma versão fica guardada. Se uma música estiver pendente, o restante do repertório continua andando.

### 3.2 Encontrar uma gravação que sirva

Há três perguntas distintas. É a gravação desejada? O arquivo é acessível para baixar e processar? A qualidade serve no palco? Resolver nessa ordem. Um excelente FLAC de uma versão errada causa mais retrabalho que um AAC correto e bem gravado.

1. Procurar em cache, pasta, coleção adquirida, arquivos do artista e links diretos liberados. Valorizar originais sem perdas. O BandcampSync automatiza coleções disponíveis na conta [5]. O SoundCloud entrega o original quando o artista habilita o download [6].
2. Para fontes compatíveis e autorizadas, integrar yt-dlp como opção com tratamento de falhas [7]. O spotDL usa o YouTube como origem do áudio. Uma playlist do Spotify serve de catálogo [8]. Uma URL pesquisável pode oferecer somente reprodução. Respeitar as condições da fonte, inclusive as de acesso automatizado [9].
3. Se faltar uma gravação comercial, emitir a lista de faltantes com os candidatos encontrados. Compra avulsa pela iTunes Store é uma possibilidade no Brasil [10]. Não há cobertura integral gratuita em FLAC comprovada. Preservar o histórico de origem e as permissões aplicáveis à utilização em show e ao envio para separação [11].

Uma conversão de AAC para WAV facilita a compatibilidade. A qualidade continua limitada ao áudio de origem. Evitar classificar a fidelidade pelo sufixo do arquivo, pelos bits ou por um corte no espectro isoladamente. Testar uma faixa em duas fontes quando possível.

### 3.3 Produzir, ouvir, ajustar e guardar

Para cada gravação válida, baixar ou importar uma vez, obter bateria e baixo, verificar o sincronismo e gerar uma primeira mix estéreo. Sempre manter silêncio inicial e pausas. Breno deve poder ouvir os stems em solo e juntos, entrar cantando sobre eles e ajustar volumes. Manter a mix anterior até a nova versão passar na escuta.

Exemplos de pedidos para a interface por agente:

- “Mostra quais músicas têm mais de uma versão possível. Prioriza as que abrem o show.”
- “Processa as dez primeiras fontes confirmadas com custo zero. Continua de onde parou se o PC reiniciar.”
- “Na Maré Baixa, reduz o baixo em 1,5 dB em relação à mix 1 e guarda uma mix 2 com os mesmos stems.”
- “Gera uma versão com dois compassos de contagem só no retorno e uma estéreo limpa para ensaio.”
- “Exporta só o set aprovado de sábado, na ordem da lista. Me avisa quais músicas ainda estão faltando.”

O uso da palavra “aprovado” é intencional. Verificação técnica libera a faixa para ensaio. Breno aprova uma revisão específica para o show. Uma revisão nova começa como candidata.

## 4. Por que o SC-Former é a primeira escolha

O modo MVSep Drums entrega bateria e o restante da música. Para obter as duas pistas em uma rodada, escolher **SC-Former (vocals, drums, bass, other)**, saída WAV 16 bits e divulgação pública desativada. Recolher Drums e Bass. A interface e a API são dois caminhos para a mesma intenção. A disponibilidade efetiva deve ser verificada com a conta gratuita.

| Modelo | SDR baixo | SDR bateria | Onde comparar |
|---|---:|---:|---|
| SC-Former Medium | 15,50 dB | 14,74 dB | Benchmark do MVSEP [1, 2] |
| BS Roformer Multi | 14,62 dB | 14,11 dB | Alternativa no MVSEP [1] |
| Demucs htdemucs_ft | 12,05 dB | 11,24 dB | Alternativa local [1, 12] |
| SC-Former Small com MoisesDB | 11,98 dB | 11,33 dB | Pesos publicados no GitHub [13] |

Valores arredondados do conjunto Multisong de 100 faixas. SDR maior indica maior proximidade da referência nessa medição. É um critério para ordenar testes. A escuta da música específica decide o aproveitamento. Os pesos Small publicados têm resultados diferentes do Medium do ranking. Confirmar o modelo efetivamente retornado pelo serviço.

A conta registrada gratuita anuncia 50 separações por dia, um trabalho simultâneo, 10 minutos e 100 MB por arquivo, WAV ou FLAC de 16 bits. O acesso API consta como limitado e o lote nativo como premium [3]. Projetar fila local sequencial e medir o que é permitido. Se 50 criações forem de fato possíveis por janela, 500 gravações únicas exigem dez cotas completas antes de tentativas extras. É uma projeção condicional. Nunca prometer uma data só com esse cálculo.

## 5. O que significa soar bem no palco

| Trecho | O que ouvir | O que fazer se falhar |
|---|---|---|
| Intro com voz ou violão | Sílabas ou acordes fantasmas, entrada no tempo certo | Comparar outra separação e preservar a espera inicial |
| Verso leve | Ataque e final das notas, ruído pulsando com o baixo | Conferir stem solo e testar outra fonte |
| Refrão cheio | Pratos metálicos, caixa sem ataque, guitarra vazando | Comparar modelo alternativo no mesmo trecho e volume |
| Virada e parada | Notas cortadas, cauda de prato, click atravessando o PA | Rever grade, roteamento e cortes |
| Final | Deriva do click e decay truncado | Corrigir marcações ou manter versão estéreo sem click |
| Passagem de som | Peso do bumbo junto do baixo e espaço para a voz | Ajustar balanço com violão e voz ao vivo, conferir mono |

### 5.1 Construir a sonoridade do show

**Natural** é o ponto neutro de comparação. Preservar o balanço das pistas e aplicar o ganho comum necessário para evitar picos excessivos. Breno escolhe uma música que conheça muito bem, ajusta o equilíbrio tocando e cantando junto e salva a revisão que soou melhor. Anotar também o trecho e o contexto da escolha, por exemplo, refrão cheio, violão de aço e retorno de ouvido.

**Mixagem por referência** é uma funcionalidade proposta para o piloto. Salvar a revisão escolhida como perfil com nome e versão, por exemplo, “Acústico Breno v1”. Usar o balanço relativo, o volume integrado, a dinâmica e a distribuição espectral como guias. Ouvir uma comparação A/B no mesmo volume em três músicas de arranjos diferentes. Dar prioridade a baixo definido, bumbo presente, prato natural e espaço para o violão.

- “Usa a mix 3 de Maré Baixa como referência para o set acústico. Gera prévias e mantém a versão Natural disponível.”
- “Nos refrões a caixa ficou forte. Me mostra as faixas afetadas antes de mudar o set.”
- “Na faixa 4, mantém minha correção manual do baixo, mesmo se o preset mudar.”

Salvar edições manuais por música com prioridade sobre o perfil. Perfis futuros como Pop ou Lounge dependem da escuta. A decisão sobre qual som é profissional continua com Breno.

## 6. Piloto de dez músicas

Selecionar dez músicas reais do repertório que cubram as situações abaixo. Uma faixa pode cobrir mais de uma. Se a coleção ainda não estiver pronta, usar uma gravação própria curta para confirmar a integração e deixar clara a cobertura restante.

| Grupo | Quantidade sugerida | Pergunta |
|---|---:|---|
| Pop com andamento estável | 2 | A entrada e o click fecham até o fim? |
| Rock com guitarras e pratos densos | 2 | Os pratos resistem ao refrão? |
| Voz e violão com entrada tardia da banda | 2 | O silêncio inicial e a contagem funcionam? |
| Gravação com andamento variável | 2 | O mapa acompanha o baterista? |
| Grave complexo ou fonte imperfeita | 2 | Vale refazer um stem ou buscar fonte melhor? |

Em cada faixa, ouvir de 15 a 30 segundos de intro, refrão e final. Reproduzir pelo menos uma vez inteira com voz e violão antes da aprovação de palco. Comparar A/B com volumes equivalentes. Registrar nota de 1 a 5 para bateria, baixo e uso ao vivo, com marcações de tempo dos defeitos. Uma falha grave como click no PA bloqueia a versão de palco, mesmo com notas altas.

**Meta inicial proposta.** Pelo menos oito das dez gravações utilizáveis após, no máximo, ajuste de volumes. Medir a cobertura de aquisição separadamente. Se só seis fontes estiverem disponíveis, reportar seis de dez localizadas e quantas das seis passaram na escuta. Registrar minutos de intervenção por faixa, duração total da fila, custo real, falhas e separações extras. Um novo processamento do mesmo lote deve criar zero jobs para resultados válidos já presentes.

## 7. Escopo em ordem de retorno

1. **Aquisição e primeira execução real.** Importar a lista, resolver uma fonte, testar a criação gratuita no MVSEP, gerar Natural e demonstrar remix sem novo envio. Se a fonte ou a API travar, avançar com dois stems locais.
2. **Piloto repetível.** Fila recuperável, mix de referência candidata, comparação em três faixas, dez músicas do repertório e relatório de exceções.
3. **Uso no show.** Grade editável, contagem, mix de retorno, aprovação e exportação offline. MCP para comandar a mesma biblioteca.
4. **Expansão conforme necessidade.** Transposição apenas de elementos tonais, DrumSep para controle de peças, presets por estilo, integração com DAW, painel local e execução no Debian. Adiar essas escolhas até identificar o gargalo do piloto.

A medida de sucesso é o tempo que Breno economiza para chegar a um set tocável. Conservar autonomia para trocar de fonte, serviço de separação ou assistente de código.

## 8. Fontes para a próxima sessão

Consultadas para o desenho em 16/12/2026. Revalidar planos, disponibilidade regional e modelos antes do primeiro lote.

1. [MVSEP · algoritmos e métricas](https://mvsep.com/en/algorithms)
2. [Multisong · ficha do SC-Former Medium](https://www.mvsep.com/quality_checker/entry/11473)
3. [MVSEP · planos](https://mvsep.com/pt/plans) e [API oficial](https://mvsep.com/en/full_api)
4. [Exportify · campos do CSV](https://github.com/pavelkomarov/exportify)
5. [BandcampSync · aquisição incremental](https://github.com/meeb/bandcampsync)
6. [SoundCloud · arquivos originais](https://help.soundcloud.com/hc/pt-br/articles/115003448787-Baixando-faixas)
7. [yt-dlp · documentação e formatos](https://github.com/yt-dlp/yt-dlp)
8. [spotDL · origem e qualidade do áudio](https://github.com/spotDL/spotify-downloader/blob/master/README.md)
9. [YouTube · condições de uso](https://www.youtube.com/t/terms?hl=pt&gl=BR)
10. [Apple · compras de músicas no PC](https://support.apple.com/pt-br/118286) e [disponibilidade no Brasil](https://support.apple.com/pt-br/118205)
11. [MVSEP · conteúdo e uso dos resultados, seções 6 e 7](https://mvsep.com/en/terms)
12. [Demucs · modelos e saída](https://github.com/facebookresearch/demucs/blob/main/README.md)
13. [ZFTurbo · pesos públicos e métricas de SC-Former Small](https://github.com/ZFTurbo/Music-Source-Separation-Training/releases)
