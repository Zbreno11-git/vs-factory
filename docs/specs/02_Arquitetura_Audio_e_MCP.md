# VS Factory | 02 · Arquitetura, áudio e MCP

**v3 · Especificação de implementação · 16/12/2026 · Windows primeiro**

Leia [01 · Visão e decisões](01_Visao_e_Decisoes.md) e [03 · Auditoria e ensaios](03_Auditoria_de_Repositorios_e_Motores.md). As interfaces VS são propostas. O teste já realizado recuperou resultados públicos do SC-Former, analisou quatro bases e validou seu potencial por escuta de Breno. A criação de separações com a conta de Breno, o orçamento gratuito real e a execução completa do produto ainda precisam ser comprovados.

## 1. Primeira sessão com a LLM de código

Crie um projeto independente em uma pasta escolhida para VS Factory. Inspecione o diretório, instruções locais, Git e programas disponíveis antes de alterar arquivos. Se já existir implementação, aproveite o que atende aos contratos. Trabalhe com caminhos configuráveis. Código, cache, gravações e entregas têm ciclos de vida distintos.

**Primeira entrega útil.** Descobrir quanto da lista já pode ser obtido em qualidade adequada. Levar uma gravação autorizada desde a aquisição até a mix Natural. Medir o tempo humano, verificar a conta gratuita e mostrar que uma alteração de ganho reutiliza os stems. Rodar sinais sintéticos como regressão local durante esse trabalho. A investigação de motores alternativos pode esperar a primeira falha observada.

| Ordem | Entrega | Evidência para avançar |
|---|---|---|
| 0 | Verificar Python, Git, FFmpeg, FFprobe, espaço, caminhos e acesso a segredos | Diagnóstico sem revelar segredo. Lista de dependências opcionais ausentes |
| 1 | CLI, SQLite, importador e primeiro provedor de aquisição | Medir cobertura, obter e validar uma fonte, identificar duplicatas e gerar missing_sources.csv |
| 2 | Inspeção de perfil e render local independente | Confirmar pré-condições de custo zero. Rodar fixture de áudio ou importar dois WAVs e testar o cache |
| 3 | Adaptador MVSEP e uma faixa real autorizada | Verificar modo gratuito, medir fila, validar saída, ouvir, interromper e retomar por hash |
| 4 | Fila recuperável, novas fontes e perfis de mix | Repetir o lote sem novos envios e comparar Natural com uma referência em três músicas |
| 5 | Grade de tempo, pré-contagem, QC, MCP e exportação | Mesmo resultado por CLI e agente. Conferir canais e revisão aprovada |
| 6 | Piloto de dez músicas | Relatório de cobertura, custo, taxa de aproveitamento e escuta de Breno |

Se faltar a chave ou arquivo real, concluir a trilha local e registrar a integração como pendente. Uma simulação bem-sucedida comprova o encadeamento do software. A eficácia da separação exige a faixa real.

## 2. Desenho do sistema

Um único pacote Python com uma CLI e um servidor MCP local. Ambos chamam as mesmas operações de domínio. Um processo de trabalho separado consome a fila persistente. O LLM traduz o pedido e apresenta o resultado. O código local calcula hashes, processa amostras, controla o orçamento e decide se pode repetir uma operação. O trabalho segue quando o usuário fecha a conversa, desde que o processo continue em execução. Ao reiniciar o PC, reiniciar o worker e recuperar os jobs.

```mermaid
flowchart TD
    A["CSV, texto, pasta ou link"] --> B["Catálogo local"]
    C["Claude Code ou outro cliente"] --> D["Servidor MCP via stdio"]
    D --> E["Operações da aplicação"]
    F["CLI"] --> E
    E --> B
    B --> G["Fila SQLite"]
    G --> H["Worker local"]
    H --> I["Localizar e obter a gravação"]
    I --> J{"Fonte verificada?"}
    J -->|Sim| K["Cache ou separador"]
    J -->|Dúvida| L["Revisão da fonte"]
    K --> M["Bateria e baixo originais"]
    M --> N["Mix, grade e click"]
    N --> O["Validação e ensaio"]
    O --> P["Revisão aprovada e set offline"]
```

### Escolhas de implementação

| Parte | Primeira escolha | Critério |
|---|---|---|
| Ambiente | Python 3.11 ou 3.12, venv ou uv, pyproject e arquivo de trava | Verificar wheels no Windows antes de fixar a versão. Isolar dependências de ML se houver conflito |
| CLI e contratos | Typer ou argparse, Pydantic, JSON para automação | Comandos reutilizáveis em PowerShell e Debian |
| Persistência | sqlite3, migrações numeradas, foreign_keys ativado por conexão | Um host, transações curtas, baixo custo de operação |
| Rede | httpx com timeout, streaming e política de retry por operação | Separar POST de criação das leituras repetíveis |
| Mídia | FFprobe, FFmpeg, NumPy e SoundFile | Inspeção objetiva e áudio em ponto flutuante |
| Análise local | librosa e NumPy | Extrair descritores espectrais, pulso e energia. Registrar versão e parâmetros. Conferir o ambiente existente antes de instalar [13] |
| DSP complementar | Spotify Pedalboard, SciPy, Beat This! | Avaliar Pedalboard para EQ, compressor, limiter ou VST3 quando a escuta exigir. Beat This! para grade e primeiro tempo [13–14] |
| Agente | SDK oficial MCP para Python, transporte stdio | Aderir à API da versão fixada [16] |
| Verificação | pytest, fixtures geradas localmente, respostas HTTP sanitizadas | Rodar sem conexão e sem consumir cota |

Organização sugerida em `src/vs_factory/` com módulos `catalog`, `sources`, `separators`, `queue`, `audio`, `qc`, `exports`, `cli` e `mcp_server`. Comece por módulos simples. Introduza interfaces extras ao surgir o segundo provedor.

Use uma pasta de dados local, por exemplo `D:\VSFactoryData`, fora do Git. Estrutura por função:

| Caminho relativo | Função |
|---|---|
| `catalog.sqlite3` | Estado oficial, jobs, revisões, decisões e eventos |
| `inbox/` | CSVs e arquivos oferecidos pelo usuário |
| `sources/<sha256>/original.ext` | Conteúdo original imutável e metadados mínimos |
| `separations/<key>/` | drums.wav, bass.wav e manifesto de extração |
| `renders/<recording_id>/<revision>/` | Mix, grade, click, relatório e parâmetros |
| `sets/<set_id>/<snapshot_id>/` | Cópia exportada ordenada com manifesto conferível |
| `tmp/` | Downloads parciais, decodificações e diretórios de preparação |

Em Windows, normalizar nomes reservados, Unicode e caracteres inválidos. Usar IDs estáveis para evitar colisões entre títulos. Validar que todo destino resolvido permanece na raiz prevista. Gravação atômica no mesmo volume, validar antes de renomear. Nunca apagar um original para liberar espaço automaticamente.

## 3. Dados de entrada e catálogo

### Contrato mínimo de importação

```csv
artist,title,version,album,duration_ms,isrc,source_ref,set_name,position
Banda Exemplo,Maré Baixa,studio,Primeiro Disco,240000,,local:mare-baixa.flac,Sabado,1
Banda Exemplo,Farol,live 2019,,268000,,,Sabado,2
Banda Exemplo,Maré Baixa,studio,Primeiro Disco,240000,,local:mare-baixa.flac,Domingo,4
```

Exemplo fictício. Apenas artista e título são obrigatórios no caminho por lista. Preservar texto original e criar colunas normalizadas para busca. Tratar CSV UTF-8 com BOM, delimitador vírgula ou ponto e vírgula, aspas, campos ausentes e nomes com acentos. Mapear cabeçalhos Exportify para o esquema acima e preservar o identificador Spotify quando presente [4]. Para texto livre, aceitar uma linha por música no formato `Artista - Título` e devolver linhas ambíguas para revisão. Para pasta local, extrair tags antes de tentar interpretar o nome do arquivo.

### Modelo relacional mínimo

| Tabela | Identidade e dados relevantes |
|---|---|
| recordings | id, artista, título, versão, duração esperada, ISRC opcional, IDs externos, seleção de fonte |
| set_items | set_id, posição, recording_id, revisão aprovada opcional. Chave única por set e posição |
| candidates | recording_id, provedor, ID externo ou referência, metadados, evidências, motivo de escolha ou rejeição |
| assets | SHA-256 único, caminho relativo, bytes, codec, taxa, canais, duração, procedência, escopo permitido |
| separations | chave única, asset, provedor, modelo, versão conhecida, opções, hash remoto, caminhos e checksums |
| jobs | id, tipo, chave de operação, estado, tentativas, lease, próxima execução, última falha, vínculo ao lote |
| mix_profiles | id, versão imutável, revisão de referência, hashes, métricas, regiões, regras, parâmetros e aprovação |
| renders | id, recording_id, separação, parent_id, parâmetros efetivos, grade, versão DSP, QC, aprovação |
| events | job_id, momento UTC, estado anterior e novo, razão sanitizada, custo conhecido ou desconhecido |

Persistir o vínculo entre o arquivo recebido e o arquivo de envio se houver conversão. Distinguir identidade da gravação, conteúdo binário e posição no repertório. SHA-256 detecta os mesmos bytes. Chromaprint ajuda a localizar áudios quase idênticos em contêineres diferentes [6]. Uma impressão digital sem referência não garante a versão correta.

### Seleção de versão

1. Verificar fontes já escolhidas pelo usuário e o cache. Buscar metadados adicionais por ISRC no MusicBrainz quando disponível. A consulta pode devolver várias gravações [5].
2. Avaliar artista, título, álbum, versão e duração. Preservar qualificadores como live, acoustic, remix, radio edit, instrumental, remaster e medley. Interpretar os termos em relação ao pedido, inclusive em português.
3. Regra inicial testável para seleção automática de candidato externo: correspondência inequívoca de artista e título, versão compatível, apenas um candidato elegível e duração dentro de dois segundos se houver referência. Sem duração nem identificador confiável, apresentar as opções. Arquivo explicitamente vinculado pelo usuário tem prioridade, sinalizando conflitos evidentes.
4. Entre fontes da mesma gravação, preferir a de melhor procedência, sem perda adicional. Um conflito de versão prevalece sobre bitrate. Gravar a justificativa e impedir que uma atualização da busca substitua uma decisão manual.

## 4. Aquisição dos arquivos

Não pressupor biblioteca já baixada. Cada provedor deve expor busca de candidatos, inspeção de disponibilidade e obtenção. Retornar estado `metadata_only`, `downloadable`, `requires_purchase`, `unavailable` ou `review`. Modelar permissão de processamento externo separada do acesso local.

**Ordem prática para o build**

1. Pasta, arquivo já disponível e HTTP(S) direto de origem configurada. Consumir por streaming com timeout, limite em bytes e validação do conteúdo. Rejeitar página HTML servida como áudio. Usar checksum do fornecedor quando houver.
2. Coleção adquirida. BandcampSync em processo separado pode alimentar uma pasta observada [7]. SoundCloud pode fornecer o original em faixas liberadas [8]. Conservar autenticação no computador. Evitar copiar cookies para o agente.
3. yt-dlp para URLs em que a fonte permite o processamento automatizado. Conferir a documentação vigente e dependências, como Deno e EJS quando aplicáveis [9]. A busca por metadados pode usar ytmusicapi conforme as condições da fonte. SpotDL usa o YouTube como origem [10]. Um resultado de pesquisa é um candidato. Conferir as condições do fornecedor antes de habilitar o adaptador [11].
4. Sem fonte adequada, emitir `missing_sources.csv` com música, versão, duração, motivo, opções e campo para vínculo manual. Reimportar esse arquivo resolve só as pendências indicadas.

Exemplo de inspeção e aquisição para uma URL elegível já escolhida. No aplicativo, passar argumentos em lista por subprocess, sem shell, com pasta temporária exclusiva. O comando de áudio exige um formato somente de áudio. Se ausente, tratar explicitamente o contêiner audiovisual e a extração.

```powershell
yt-dlp --no-playlist --list-formats "URL_AUTORIZADA"
yt-dlp --no-playlist --format bestaudio --output "%(extractor)s-%(id)s.%(ext)s" "URL_AUTORIZADA"
ffprobe -v error -show_format -show_streams -of json "arquivo.ext"
```

O banco é a fonte de verdade da fila. Ao usar arquivo de histórico externo, reconciliar entrada de histórico com arquivo efetivamente presente. Rejeitar arquivos truncados por decodificação integral com FFmpeg. Registrar taxa e bitrate como desconhecidos quando ausentes. Preservar o original. Para incompatibilidade de contêiner, decodificar uma vez para formato aceito, mantendo os canais úteis. WAV aumenta o tamanho de fontes comprimidas. Preferir FLAC quando o limite de upload exigir e ele couber. Evitar ciclos de compressão com perdas.

## 5. Integração MVSEP

### O que o teste público já demonstrou

GET com hash público devolveu status done e data.files com type, url, bytes e download. Mapear Bass e Drums pelo tipo, com comparação insensível a caixa e validação de unicidade. Gerar um fixture mínimo com nomes fictícios e URLs locais. Tratar mudança de schema com erro legível. As saídas incluíram MP3 e FLAC. Conferir codec real antes de preparar WAV e guardar formato de origem. Um GET público bem-sucedido não comprova autorização de criação.

### Contrato a validar na primeira submissão autenticada

O serviço documenta API com token, parâmetros multipart e consulta por hash [1]. A disponibilidade pode variar por plano [2]. Ler a tabela vigente, checar o ID do algoritmo e fixar o mapeamento usado no manifesto. Para o primeiro teste, usar um arquivo próprio ou autorizado com baixo e bateria reconhecíveis, idealmente 30 a 60 segundos.

| Etapa | Operação | Comportamento |
|---|---|---|
| Perfil | GET `https://mvsep.com/api/app/user` com api_token | Verificar sucesso e data.premium_enabled. Ocultar query string de logs, traces e erros |
| Criar | POST `https://mvsep.com/api/separation/create` | Multipart com os campos abaixo. Conferir success e persistir data.hash imediatamente |
| Consultar | GET `https://mvsep.com/api/separation/get` com hash | Consultar a mesma tarefa até estado terminal. Omitir mirror, pois a alternativa paga consome crédito |
| Baixar | Ler data.files no resultado done | Identificar Drums e Bass pelos rótulos e nomes observados. Baixar URLs devolvidas pelo serviço. Inspecionar cada áudio |

Campos do POST em modo normal, sem preset do site:

```json
{
  "api_token": "<injetado localmente>",
  "audiofile": "<parte binaria do multipart>",
  "sep_type": 150,
  "output_format": 1,
  "is_demo": 0
}
```

O bloco descreve campos, não o corpo HTTP em JSON. Enviar `audiofile` como arquivo. Serializar os demais conforme o contrato vigente. O ID 150 identifica SC-Former, quatro saídas. O formato 1 é WAV 16 bits. Manter demonstração pública desligada. Não enviar preset_id junto, pois o preset substitui os parâmetros do modelo. Não assumir a ordem das saídas. Guardar um fixture sanitizado de sucesso antes de fixar o parser dos objetos internos em data.files. Se os rótulos estiverem ambíguos, parar a seleção dessa faixa.

### Custo e limites

- Configuração inicial `free_only=true`, `max_paid_credits=0`, uma criação em andamento por conta. Validar `premium_enabled` como zero numérico ou string zero antes de criar. Se estiver ligado ou indeterminado, bloquear a criação paga em potencial e informar como resolver. Preservar configurações da conta. Conferir se o plano realmente libera modelo e formato.
- Conta gratuita registrada anuncia 50 separações, 10 minutos e 100 MB por arquivo. Usar contador local apenas como teto conservador em janela móvel, considerando outros clientes da conta. A cota efetiva da API é uma hipótese de teste. Se exceder tamanho ou duração, retornar pendência. Evitar cortes automáticos no meio da música.
- Consultar após cerca de 10 segundos, espaçar progressivamente até 60 segundos, aplicar variação aleatória e respeitar Retry-After. Esses tempos são proposta de cliente. Em pausa por limite, guardar next_attempt_at conforme indicação real ou recuar e reavaliar. Continuar atividades locais.
- Se o plano não aceitar SC-Former, manter o item pendente e oferecer importação dos stems obtidos na interface ou Demucs local. Registrar o provedor escolhido para cada faixa. Uso pago e reprocessamentos extras exigem configuração explícita.

### Estados remotos e falhas

| Retorno | Tratamento |
|---|---|
| waiting, distributing, processing, merging | Registrar estado e posição quando disponível. Reagendar leitura do mesmo hash |
| done | Conferir algoritmo, formato e arquivos, baixar cedo, validar e guardar checksums |
| failed, not_found ou resultado expirado | Registrar motivo. Verificar cache e histórico antes de considerar nova submissão |
| 400 ou erro de parâmetro | Corrigir configuração ou fonte. Evitar repetição cega |
| 401 | Suspender chamadas autenticadas, sinalizar credencial inválida |
| 429, indisponibilidade ou falha de rede em GET | Recuo progressivo com tentativas limitadas. Preservar o hash |
| POST com timeout ou interrupção antes de salvar o hash | Marcar submission_unknown e conciliar com histórico da conta. Impedir segundo envio até esclarecer |
| Download parcial | Repetir somente o download afetado a partir do resultado existente |

Um HTTP 200 ainda pode carregar success=false. Verificar payload, limpar mensagens antes de registrar e falhar de forma explícita em schema desconhecido. Tratar links de resultado e hash remoto como dados privados. O modo is_demo desligado evita publicação na vitrine. O processamento continua sendo externo.

### Segunda tentativa por qualidade

Comparar **BS Roformer Multi** (63) ou versões especializadas usando a mesma fonte original. Para reprodução da configuração do print de Breno, MVSep Drums usa `sep_type=44, add_opt1=6, add_opt2=0, add_opt3=0`. MVSep Bass usa `sep_type=41, add_opt1=5, add_opt2=0, add_opt3=0`. Os zeros selecionam extração direta e conjunto padrão. Revalidar opções e eventual custo antes de usar [1–3]. Comparar apenas a pista problemática quando possível. Se combinar modelos, confirmar defasagem, fase, ataque e soma em mono. Registrar a separação de origem de cada stem.

## 6. Fila, cache e retomada

Usar uma transação curta para reservar o próximo item elegível. Registrar dono, expiração e renovação da reserva. Índice único por operação ativa impede dois clientes de criar o mesmo trabalho. Não manter transações durante chamadas externas. Um bloqueio por conta deve abranger toda a vida do job remoto, inclusive espera e retomada. Reconciliar o estado remoto ao vencer a reserva. No início, um único worker basta.

**Fluxo local** — imported → resolving → ready → submitting → remote_pending → downloading → stems_ready → rendering → review → approved → exported. Estados auxiliares incluem needs_source, needs_choice, quota_wait, submission_unknown, failed e paused. Jobs locais podem saltar as etapas remotas. Aprovação é atributo da revisão. Um mesmo recording_id pode ter uma versão aprovada e outra em revisão.

| Alteração | O que recalcular |
|---|---|
| Mesma gravação em outro set | Somente a relação com o set |
| Novo caminho com SHA-256 igual | Atualizar localização e preservar cache |
| Novo arquivo com outra masterização | Nova fonte, separação e derivados após seleção |
| Mudança de modelo ou parâmetros da extração | Nova separação. Preservar a antiga |
| Alteração de ganho, preset ou mix mono | Render e QC |
| Correção de primeiro tempo ou compasso | Grade, click e saídas com pré-contagem |
| Reordenação do repertório | Novo snapshot de exportação |

Calcular chave de separação sobre bytes enviados, versão do preparo, provedor, modelo, revisão conhecida e opções efetivas em JSON canônico. Guardar a data e a versão observada se o serviço não expuser revisão estável. A chave de render usa checksums dos dois stems, parâmetros absolutos, grade efetiva quando aplicável e versão da cadeia DSP. Um novo nome de arquivo não invalida conteúdo.

**Recuperação.** Gravar primeiro em arquivo temporário, validar leitura integral, tamanho e checksum e publicar por renomeação. Na inicialização, reconciliar arquivos completos sem registro finalizado. Uma entrada no banco com arquivo ausente requer recuperação. Reutilizar resultados remotos válidos. Solicitações repetidas com a mesma chave de idempotência devolvem a primeira resposta, inclusive ao ajustar ganhos relativos.

**Disco.** WAV estéreo PCM 16 a 44,1 kHz e quatro minutos ocupa 42.336.000 bytes mais cabeçalho. Quinhentas faixas com cinco arquivos desse porte ocupam aproximadamente 106 GB decimais antes de originais, temporários e versões. Calcular previsão por duração real, canais e profundidade. Pausar escrita ao faltar espaço e preservar os itens válidos. No Debian futuro, executar SQLite no host dono da fila e copiar snapshots prontos para outros computadores.

## 7. Áudio e acabamento musical

### Linha de tempo e stems

1. Decodificar em float para cálculo. Usar inicialmente 44.100 Hz e preservar canais. O serviço descreve modelos otimizados para 44,1 kHz [18]. Manter metadados da taxa original. Converter em uma etapa controlada caso necessário.
2. Comparar taxa, número de amostras e duração das duas pistas. Preservar o zero comum, pausas e caudas. Diferenças podem indicar atraso de codec, corrupção ou fontes distintas. Conferir com a gravação de referência. Só compensar atraso conhecido ou medido e documentar o deslocamento. Evitar alinhar baixo ao ataque de bumbo por aproximação.
3. Conservar os stems recebidos imutáveis. Para o primeiro render, usar o preset Natural com ganho relativo de 0 dB em cada stem, sem EQ ou compressão. Calcular a soma em float com espaço de pico antes de converter para PCM. Manter ganho comum na saída para preservar a relação musical.
4. Fórmula por amostra e canal, aplicada a stems já compatíveis:

```text
mix = drums * 10**(drums_db / 20) + bass * 10**(bass_db / 20)
output = mix * 10**(common_gain_db / 20)
```

5. Medir loudness integrado, faixa dinâmica e pico verdadeiro com FFmpeg [12]. Referência experimental para o set de ensaio: −18 LUFS integrados e teto de −1,5 dBTP. Validar em palco. Priorizar ganho linear comum limitado pelo teto de pico. Se ficar abaixo do alvo, registrar a diferença. Aplicar dinâmica só por preset explícito. Medir o arquivo final novamente, inclusive depois da soma mono. Desabilitar normalização independente dos stems e dos canais do arquivo dividido.
6. Guardar receita de mix em JSON, versão de ferramentas e medidas. Se aplicar efeitos que introduzam latência, compensar antes de validar sincronismo. Exportar WAV PCM 16 estéreo 44,1 kHz no piloto. Quando reduzir profundidade, aplicar dither uma vez na última quantização, respeitando silêncio digital no canal isolado.

### 7.1 Controle de nível já ensaiado

Nas quatro somas originais, os níveis integrados variaram entre −18,47 e −12,40 LUFS. Três excederam 0 dBFS em amostras. Processar em float desde a decodificação. Evitar converter a soma intermediária para PCM inteiro antes de reduzir o nível. Medir a base limpa, excluindo o click e a pré-contagem. Para o preset Natural, usar a seguinte regra experimental com margem de 0,1 dB para arredondamento e conversão.

```python
from math import isfinite

def plan_gain(integrated_lufs, true_peak_dbtp, target=-18.0, ceiling=-1.5):
    if not all(isfinite(v) for v in (integrated_lufs, true_peak_dbtp, target, ceiling)):
        raise ValueError("Revisar áudio silencioso ou medição inválida")
    desired_db = target - integrated_lufs
    allowed_db = ceiling - 0.1 - true_peak_dbtp
    gain_db = min(desired_db, allowed_db)
    return gain_db, desired_db > allowed_db
```

Aplicar o ganho em dB ou seu equivalente linear uma única vez à soma. Para a base de Hello Hello, o alvo pediria +0,47 dB, mas o pico de +1,43 dBTP limita o ganho a −3,03 dB. O render de teste chegou a −21,50 LUFS. Gravar peak_limited=true e sinalizar o desvio para escuta. Se a dinâmica impedir o alvo, comparar um preset opcional com compressão leve em revisão separada. Ao final, medir o arquivo exportado. Se exceder o teto, corrigir o ganho na fonte float e conferir novamente. Medir novamente após downmix, efeitos ou mudança de balanço.

### 7.2 Mixagem por referência e perfis versionados

A biblioteca de referências é uma extensão proposta para o piloto. Implementar em dois passos. Primeiro salvar receitas explícitas e prévias A/B. Depois avaliar sugestões guiadas por descritores, com os limites abaixo como parâmetros de teste.

1. Selecionar uma revisão de bateria e baixo que Breno aprovou como referência. Salvar identidade dos stems, regiões de verso e refrão, cadeia, ganho por pista em dB, taxa e revisão DSP. Se houver só uma mix estéreo externa, restringir o perfil a métricas globais. Não inferir faders individuais a partir desse arquivo.
2. Extrair loudness integrado, LRA e pico verdadeiro com FFmpeg. Com librosa, medir energia por bandas (40–120 Hz, 120–350 Hz, 350 Hz–2 kHz, 2–8 kHz e acima de 8 kHz até Nyquist), centroide e ataques. Registrar taxa, FFT, janela, hop, canais e unidades. Usar a taxa nativa, preservar estéreo e agregar potências por canal para evitar cancelamento de fase. Comparar seções de densidade semelhante, excluindo silêncio. Manter a versão de análise no perfil.
3. Quando houver pistas individuais de ambas as músicas, calcular a mediana de 20 log10(RMS_baixo / RMS_bateria) em janelas de 1 s com ambas ativas. Usar a referência após seus ganhos de pista e o candidato antes da sugestão. Limiar inicial por pista de −40 dB relativo ao maior RMS de janela. Se houver menos de dez janelas úteis, pedir escuta e manter Natural. Ignorar divisões por zero.
4. Sugerir no baixo metade da diferença entre as medianas de referência e de destino, limitada a ±2 dB por música em relação a Natural. Exemplo: referência −1 dB, candidato −4 dB, sugestão +1,5 dB. O ganho comum vem depois. Conservar ajustes manuais explícitos. Diferença espectral gera diagnóstico antes de aplicar filtros. Evitar transferir o tom da música, envelopes ou dinâmica do arranjo inteiro.
5. Gerar A e B do mesmo trecho, usando para escuta o nível comum que ambos conseguem atingir dentro do teto. Manter os renders de entrega separados das prévias. Registrar preferência, motivo, versão e valores finais. A aceitação de um perfil em uma música não aprova automaticamente as demais.
6. Incluir no hash da receita o ID e a versão do perfil, descritores, alterações manuais, cadeia efetiva e configuração dos plugins. Nova versão invalida apenas derivados selecionados. Um projeto deve poder renderizar Natural sem plugin proprietário. Se um efeito da receita estiver ausente, reportar qual e oferecer uma versão distinta sem ele.

**Exemplo de regra de precedência.** Natural começa com baixo em 0 dB. O perfil sugere +1,5 dB. Breno define manualmente −0,5 dB absoluto. O valor efetivo deve ficar em −0,5 dB até a remoção do ajuste manual. Registrar separadamente sugestão, override e ganho final.

### Grade musical e click

Usar Beat This! como candidato para beats e downbeats da mix original [14]. Conferir os eventos com a bateria separada. Registrar tempos em segundos e posições em amostras, origem do mapa, primeiro tempo, compasso, trechos de confiança baixa e correções humanas. Calcular BPM indicativo pela mediana dos intervalos válidos. A lista de batidas determina o click em gravação com andamento variável.

- Permitir editar downbeat, multiplicação ou divisão do pulso, compasso e marcadores. Suspeitar de meio/dobro do tempo, anacruses, introduções livres, fermatas e troca de métrica. Sinalizar saltos abruptos para revisão. Um BPM global nunca deve forçar time stretch nos stems.
- Para dois compassos de 4/4 a 120 BPM, há oito pulsos de 0,5 s, total de 4 s ou 176.400 amostras a 44,1 kHz. Exemplo válido quando o primeiro tempo coincide com o início do áudio. Para entrada tardia, escolher uma âncora musical explícita. Manter a introdução mesmo quando o primeiro ataque da bateria vem bem depois.
- Adicionar a mesma quantidade de pré-roll a todas as pistas que compõem a versão de palco. O render estéreo limpo e os stems arquivados permanecem no tempo original. Gerar click acentuado no primeiro tempo, com ganho regulável e opção de só contagem. Confirmar a última batida e não gerar pulsos além da duração prevista.
- Sem grade aprovada, liberar a mix limpa para escuta e marcar a saída com click como pendente. Permitir exportar um set explicitamente estéreo sem click.

### Entregas por música

| Arquivo | Contrato |
|---|---|
| drums.wav, bass.wav | Stems originais alinhados, disponíveis para a DAW |
| vs_stereo.wav | Base estéreo limpa, sem click nem contagem |
| click.wav | Guia mono com pré-contagem e duração da linha de tempo de palco |
| vs_live.wav | Dois canais independentes, L = base mono com pré-roll e R = guia. Requer roteamento separado |
| beats.json | Pulsos, downbeats, correções, offset e revisão |
| metadata.json | Identidade, fonte, versões, hashes, formato e ganho aplicado |
| quality_report.json | Medições, ocorrências com instante, critérios e decisão humana |
| set_manifest.csv | Ordem do show, revisão exportada, nomes e hashes. Uma cópia por set |

Para L, começar por `0.5 * (mix_left + mix_right)`, verificar perda por cancelamento de fase e ajustar ganho após medir a soma. Para R, usar exclusivamente o sinal de guia. O som do PA deve receber apenas L. Evitar depender de um player que faça downmix automático dos dois canais. Testar o caminho físico em ensaio com L e R isolados. Sem saída independente para o retorno, preferir vs_stereo.wav.

## 8. Como o MCP funciona

O MCP é uma interface de comandos para o catálogo. A API do MVSEP cuida da separação. O worker local administra os arquivos e o tempo de execução. O servidor MCP roda por stdio no computador de Breno. A LLM recebe IDs, caminhos relativos, medições e resumos. Tokens, cookies, links privados e áudio integral ficam fora do contexto do agente.

O [Aurora MCP](https://github.com/EricDisero/aurora-mcp) já oferece rotas de separação e análise de grade. O README situa mixagem e exportação no fluxo desktop interativo. Avaliar reutilização pontual. A integração direta do MVSEP com CLI própria permite controlar o modelo 150 e repetir renders sem depender da interface do Aurora [16, 17].

### Ferramentas propostas

| Ferramenta | Entrada essencial | Retorno e regra |
|---|---|---|
| vs_import | relative_path, set_name, request_id | Lote e contagem de faixas novas, repetidas e pendentes |
| vs_plan | batch_id, profile, limit | Plano, fontes, bytes, separações estimadas, custo conhecido e impedimentos. Sem upload |
| vs_choose_source | recording_id, candidate_id, request_id | Associação persistente e motivo da decisão |
| vs_enqueue | plan_id, request_id, free_only | IDs dos jobs elegíveis e pendências. Revalidar plano alterado |
| vs_status | batch_id, cursor opcional | Contagem por estado, próxima tentativa e exceções paginadas |
| vs_control | batch_id, action pause ou resume | Pausar novas etapas ou retomar. Preservar jobs remotos já enviados |
| vs_mix | recording_id, base_revision, gains_db, request_id | Nova revisão ou revisão já criada para esse pedido |
| vs_profile_create | source_revision, name, regions, request_id | Perfil candidato imutável, métricas e limitações. Registrar autorização expressa antes de marcá-lo como referência |
| vs_profile_preview | profile_version, recording_ids, base_revisions, request_id | Duas prévias comparáveis por faixa, sugestões, conflitos manuais e custo remoto zero. Pular itens sem stems |
| vs_grid | recording_id, base_revision, corrections, count_in_bars | Atualização de grade com validação de monotonicidade e duração |
| vs_review | batch_id ou recording_id | Pendências por gravidade, instantes e arquivos para ouvir |
| vs_approve | recording_id, revision, scope | Registrar decisão expressa de Breno para escopo stereo ou live |
| vs_export | set_id, mode, approved_only, request_id | Snapshot, manifesto e faixas impedidas. Informar se estiver incompleto |

Iniciar com import, plan, enqueue, status, mix e review. Validar schemas e recusar parâmetros desconhecidos. Sem ferramenta genérica de shell. Comandos longos devolvem IDs imediatamente. Logs em stderr, stdout reservado ao protocolo. Reaproveitar validação e transações da CLI. A interface é compatível com clientes que aceitem o transporte implementado. Verificar suporte no cliente instalado. Uma sessão de chat na nuvem não ganha acesso automático ao PC.

### Exemplo de configuração local a adaptar

Depois de criar o pacote e testar o entry point, configurar o cliente compatível com stdio. Usar caminho absoluto do executável do ambiente virtual. Este formato ilustra o cliente, conferir o formato da versão instalada.

```json
{
  "mcpServers": {
    "vs-factory": {
      "command": "C:\\Projetos\\VSFactory\\.venv\\Scripts\\python.exe",
      "args": ["-m", "vs_factory.mcp_server"],
      "env": {"VS_DATA_DIR": "D:\\VSFactoryData"}
    }
  }
}
```

O worker lê MVSEP_API_KEY do ambiente local ou do gerenciador de segredos do sistema. O servidor de comando só enfileira. Usar arquivo de exemplo sem chave real. Omitir credenciais, áudio e banco do Git. Em modo diagnóstico, mostrar presença da chave como booleano. Não registrar a URL completa da consulta de perfil.

### Exemplo de sucesso de ponta a ponta

Breno pede “Prepara Maré Baixa e Farol, só bateria e baixo, sem gastar créditos”. O lote tem três posições, pois Maré Baixa está em dois sets. O plano encontra um arquivo local confirmado para ela e uma versão divergente de Farol. Seguem exemplos de objetos de domínio no MCP, sem o envelope JSON-RPC.

```json
{
  "plan_id": "p17",
  "batch_id": "b07",
  "set_items": 3,
  "unique_recordings": 2,
  "eligible": ["r01"],
  "blocked": [{"id": "r02", "reason": "version_mismatch"}],
  "expected_new_separations": 1,
  "max_paid_credits": 0
}
```

O cliente chama vs_enqueue com o plano p17. O worker confirma o perfil, cria um único job, persiste o hash, recupera duas pistas e produz v1. A gravação fictícia tem 240 s, 120 BPM estáveis, 4/4 e primeiro tempo em zero. A base estéreo tem 10.584.000 amostras por canal. Com dois compassos, a versão de palco tem 10.760.400 amostras por canal e 244 s. Nos primeiros quatro segundos L fica mudo e R contém oito pulsos. O primeiro tempo da música ocorre em 4 s na versão de palco.

Breno ouve e pede “Reduz o baixo em 1,5 dB sobre v1”. O agente lê os ganhos da v1, calcula os valores absolutos e chama vs_mix.

```json
{
  "recording_id": "r01",
  "base_revision": "v1",
  "gains_db": {"drums": 0.0, "bass": -1.5},
  "request_id": "b07-r01-ajuste-01"
}
```

Resultado esperado após concluir o render:

```json
{
  "recording_id": "r01",
  "revision": "v2",
  "reused_stems": true,
  "new_remote_jobs": 0,
  "render": "renders/r01/v2/vs_stereo.wav",
  "status": "review",
  "pending": ["listening_approval"]
}
```

Repetir a mesma solicitação devolve v2. Se a pessoa pedir nova redução relativa a v2, criar outra revisão com novo request_id. Após a aprovação da versão específica, o set que inclui Farol continua sinalizado como incompleto até resolver a fonte ou alterar a seleção do show.

## 9. Verificação e definição de pronto

| Caso | Resultado exigido |
|---|---|
| Entrada vazia, CSV acentuado, cabeçalhos distintos e duplicata em sets | Importar linhas válidas, apontar linhas ruins e preservar ordem |
| Música homônima ou versão ao vivo inesperada | Pendência objetiva antes do upload |
| Arquivo HTML, download interrompido, áudio truncado ou >100 MB | Sem áudio inválido publicado. Instrução para retomar ou trocar de fonte |
| API simulada com waiting, processing, done e arquivos fora de ordem | Exatamente uma criação e seleção correta dos stems |
| Interrupção depois do POST, antes ou depois do hash | Conciliar caso incerto ou retomar o hash conhecido sem duplicar |
| Dois clientes, cota atingida e conta premium habilitada | Uma reserva válida, fila pausada quando necessário e zero gasto no modo gratuito |
| Stem ausente, totalmente mudo, com NaN ou canais inesperados | Sinalizar faixa, preservar dados e deixar as demais avançarem |
| Sinais sintéticos com impulsos conhecidos e intro silenciosa | Verificar amostras, ganhos, pré-roll e alinhamento com tolerância de uma amostra na geração |
| Render estéreo e dividido | Conferir pico verdadeiro, ausência de click na mix limpa, L contra referência mono e R contra guia, tolerando quantização |
| Gravação com rubato, falso downbeat e mudança de compasso | Sinalizar grade, permitir edição e manter mix limpa disponível |
| Pausar, reabrir e remixar por MCP e CLI | Reaproveitar stems. Mesma receita e versão DSP devem produzir áudio equivalente |
| Ajuste pelo teto | Com entrada −18,47 LUFS e +1,43 dBTP, obter −3,03 dB de ganho com o preset padrão. Testar também silêncio e valor não finito |
| Referência A/B | Trecho idêntico, volumes comparáveis, mesma grade, limite de ±2 dB na sugestão, prioridade manual e zero submissões remotas |
| Snapshot para palco | Reabrir WAVs, recalcular hashes, conferir ordem e reportar qualquer faixa ausente |

O relatório técnico deve distinguir erro impeditivo, aviso e avaliação musical. Detecção de voz residual e falsos lossless é heurística. SDR de uma faixa real sem stems de referência não é uma medida disponível. No relatório do piloto apresentar fontes encontradas, fontes verificadas, trabalhos externos, minutos de fila, falhas, bytes, gasto medido, aprovações e tempo humano. Marcar métricas não observadas como desconhecidas.

### Comandos de aceite propostos para a CLI

Exemplo de experiência desejada após implementação. Executar o worker em terminal próprio. IDs reais vêm do comando anterior. A etapa com rede requer configuração de conta e arquivo elegível.

```powershell
vs doctor
vs import --file "inbox/repertorio.csv" --set "Sabado"
vs plan --batch b07 --profile natural --limit 10
vs enqueue --plan p17 --free-only
vs worker --until-idle
vs status --batch b07
vs mix --recording r01 --base v1 --bass-db -1.5 --drums-db 0
vs review --batch b07
```

Para operação contínua, prever `vs worker` com retomada e espera por next_attempt_at. O modo until-idle retorna quando não houver trabalho imediatamente elegível e informa esperas. No Windows, considerar Agendador de Tarefas depois de validar manualmente. Reduzir o escopo do primeiro commit ao caminho testável. Terminar cada marco com comandos executados, resultados observados, pendências reais e próximo teste.

## 10. Fontes técnicas e leitura dirigida

1. [MVSEP API completa](https://mvsep.com/en/full_api) — procurar Get user, Create separation, SC-Former, Output format, Get result e Tools & SDKs. [Exemplos Python indicados pelo serviço](https://github.com/ZFTurbo/MVSep-API-Examples).
2. [Planos](https://mvsep.com/en/plans), [fila](https://mvsep.com/en/queue) e [termos](https://mvsep.com/en/terms) — limites, processamento remoto e permissões.
3. [Algoritmos](https://mvsep.com/en/algorithms), [demos SC-Former](https://mvsep.com/en/demo?algorithm_id=150) e [pesos locais Small](https://github.com/ZFTurbo/Music-Source-Separation-Training/releases).
4. [Exportify](https://github.com/pavelkomarov/exportify) — contrato de campos da playlist.
5. [MusicBrainz API](https://musicbrainz.org/doc/MusicBrainz_API) — ISRC, gravações e identificação do cliente.
6. [Chromaprint](https://github.com/acoustid/chromaprint) — fingerprints e duplicatas.
7. [BandcampSync](https://github.com/meeb/bandcampsync) — sincronização incremental da coleção.
8. [SoundCloud](https://help.soundcloud.com/hc/pt-br/articles/115003448787-Baixando-faixas) — disponibilidade do original.
9. [yt-dlp](https://github.com/yt-dlp/yt-dlp), [EJS](https://github.com/yt-dlp/yt-dlp/wiki/EJS) e [releases](https://github.com/yt-dlp/yt-dlp/releases/) — conferir requisitos no dia da instalação.
10. [ytmusicapi](https://ytmusicapi.readthedocs.io/en/stable/reference/search.html) e [spotDL](https://github.com/spotDL/spotify-downloader) — busca e origem dos resultados.
11. [Termos YouTube](https://www.youtube.com/t/terms?hl=pt&gl=BR) e [qualidade documentada no app](https://support.google.com/youtubemusic/answer/9076559?hl=en).
12. [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html) e [FFprobe](https://ffmpeg.org/ffprobe.html) — filtros loudnorm, ebur128, amix, pan e inspeção.
13. [Pedalboard](https://github.com/spotify/pedalboard) e [librosa](https://librosa.org/doc/latest/) — processamento e análise opcionais.
14. [Beat This!](https://github.com/CPJKU/beat_this) — beat tracking e downbeats.
15. [Demucs](https://github.com/facebookresearch/demucs) — separação local, exportação e efeitos de rescale por stem.
16. [SDK Python do MCP](https://github.com/modelcontextprotocol/python-sdk) — versão compatível, stdio e validação de ferramentas.
17. [Aurora MCP](https://github.com/EricDisero/aurora-mcp) — rotas de separação, estimativas e limites da integração.
18. [MVSEP · opções de reamostragem](https://mvsep.com/news/70?lang=en) e [FAQ](https://mvsep.com/en/faq) — compatibilidade de entrada e taxa de trabalho.
19. [librosa · descritores](https://librosa.org/doc/latest/feature.html) e [carregamento de áudio](https://librosa.org/doc/latest/generated/librosa.load.html) — preservar taxa com sr=None e canais com mono=False.
20. [FFmpeg · loudnorm](https://ffmpeg.org/ffmpeg-filters.html#loudnorm) e [Pedalboard · API de efeitos](https://spotify.github.io/pedalboard/reference/pedalboard.html) — medição e experimentos de dinâmica.
