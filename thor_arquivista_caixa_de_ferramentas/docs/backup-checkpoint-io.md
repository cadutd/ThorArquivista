# Backup preservacional: redução de escrita dos checkpoints

Implementação e medição em 21/12/2026, Windows 11 build 26300, Python 3.13.5. Esta alteração reduz a regravação de metadados; não estima a vida útil de um SSD.

## Comportamento

| Informação | Persistência |
| --- | --- |
| Estado do job | `<nome>.state.json`, pequeno durante execução; atualização a cada 500 arquivos ou cinco segundos, avaliados entre arquivos. Preparação, falha, pausa segura e conclusão forçam gravação. |
| Registros por arquivo | `<nome>.progress.sqlite3`, com upsert somente dos registros alterados; commits de até 500 registros ou cinco segundos entre verificações do intervalo. |
| Cache dos hashes de origem | SQLite existente, com commits em lotes de 500 ou cinco segundos. Hash reutilizado não é gravado novamente. Ao terminar o manifesto de origem, o cache pendente é confirmado antes da cópia. |
| Manifesto completo de origem | `<nome>.source-manifest.json`, com hashes/metadados e checksum referenciado no estado. Publicado de uma vez antes das cópias; reutilizado sem regravação quando inalterado. |
| Diário de operações | JSON individual durável em `checkpoints/operations/`, preservado em cada etapa crítica de cada cópia. |
| Manifestos atuais | Gerados para as origens alteradas ao terminar a etapa de cópia, na pausa segura por STOP ou na recuperação. O histórico é gerado na conclusão. |

O intervalo é verificado entre arquivos; não existe promessa de salvar a cada cinco segundos durante a leitura/cópia de um único arquivo grande. O progresso da interface continua sendo emitido em tempo real, independentemente da gravação do JSON.

O JSON periódico não carrega mais `rows` e `completed` crescentes: informa o banco de progresso e contadores. Na conclusão essas listas são exportadas uma única vez, mantendo o formato dos relatórios finais. Índice em memória por caminho e contadores incrementais também evitam percorrer todos os registros a cada arquivo.

Os parâmetros de lotes são internos, com padrões de 500 registros e cinco segundos. A classe de cache compartilhada mantém seu padrão anterior de commit por registro para **Gerar Manifesto** e **Verificar Fixidez**; o backup seleciona explicitamente o modo em lotes. A fila e o contrato dos demais jobs permanecem compatíveis.

## Segurança e retomada

Cada arquivo é copiado para temporário, conferido, publicado e registrado duravelmente no diário. A fase `published` permanece recuperável enquanto os manifestos ainda não incorporaram a cópia. Somente depois de gravar todos os manifestos envolvidos o diário avança para `committed`.

Se o processo cair entre a publicação dos arquivos e a gravação dos manifestos, a retomada reconcilia o diário, atualiza os manifestos em conjunto e reconhece as cópias já publicadas. Uma falha entre dois manifestos pode repetir a agregação, sem exigir nova cópia nem criar versões anteriores duplicadas. O mecanismo de recuperação anterior e suas fases críticas foram preservados; não foram desativados `fsync` nem `synchronous=FULL`.

Uma interrupção abrupta pode descartar o lote ainda não confirmado do **cache/progresso**, exigindo novo cálculo ou nova conferência desses itens. Os arquivos já publicados são protegidos pelo diário individual, não pelo lote de progresso. STOP cooperativo e encerramento normal descarregam as pendências. Parar/cancelar pelo Worker pode encerrar o subprocesso; essa situação usa a mesma recuperação após interrupção abrupta.

Durante a execução, os manifestos podem refletir a publicação anterior enquanto novas cópias já estão no destino. **Retome uma execução interrompida antes de verificar ou consumir seus manifestos.** A verificação pelo Thor usa a trava do repositório e não executa simultaneamente com o backup. Não use ferramentas externas para interpretar um repositório ainda em execução como concluído.

Checkpoints JSON anteriores, com `rows` e `completed`, continuam aceitos para retomada e são importados para o armazenamento incremental. Preserve a pasta `thor-backup` inteira, incluindo bancos SQLite e diário; copiar apenas `.state.json` não preserva o checkpoint completo. Não alterne versões antigas e novas do programa em uma execução interrompida.

## Medição antes/depois

Ensaio real com 200 arquivos de 128 bytes, uma origem e destino vazio, todos temporários. A instrumentação contou gravações feitas pela aplicação e somou os tamanhos dos arquivos produzidos por cada gravação. Dados: [JSON do ensaio](backup-checkpoint-io-benchmark.json).

| Métrica | Antes | Depois |
| --- | ---: | ---: |
| Gravações do JSON de estado | 402 | 2 |
| Bytes acumulados do JSON de estado | 18.391.847 | 91.918 |
| Chamadas de publicação de manifestos atuais/históricos | 202 | 2 |
| Bytes acumulados dos manifestos nessas chamadas | 1.537.500 | 30.000 |
| Gravações das fases do diário | 1.200 | 1.200 |

O novo banco de progresso ficou com 98.304 bytes. Contagens do ensaio podem variar por duração: intervalos de tempo e pausas acrescentam checkpoints. As duas publicações de manifestos correspondem ao conjunto atual e ao conjunto histórico. A criação dos manifestos vazios de preparação não entra nessa contagem.

Esses bytes **não são** gravações físicas de NAND, total de I/O do sistema nem medição de TBW. Não incluem journal interno do SQLite, metadados do sistema de arquivos, cópia dos dados ou persistência dos logs do Worker. A redução comprovada é da repetição de JSONs/manifestos completos. O diário individual permanece deliberadamente durável.

Reprodução da versão otimizada:

```powershell
python -B tools/benchmark_backup_checkpoint_io.py --arquivos 200 --saida tests/reports/backup_io.json
```

O valor anterior foi coletado antes da alteração, com instrumentação equivalente, no mesmo ambiente. O script atual não executa automaticamente código antigo.

## Verificação

Os sete testes de [test_backup_checkpoint_io.py](../tests/test_backup_checkpoint_io.py) passaram: contagem de gravações, commits por quantidade/tempo, compatibilidade JSON anterior, falha entre manifestos de duas origens, falha de commit e encerramento abrupto real com `os._exit` antes de materializar o manifesto. Esse último confirma retomada sem recópia e preservação de uma única versão anterior.

Os 20 testes de ciclo de vida e recuperação existentes também passaram na execução inicial da alteração. A regressão completa executou **255 testes em 104,291 s: 253 aprovados, zero falhas/erros e dois SKIPs** (symlink indisponível e cenário exclusivo do Linux). Resultados constam no [catálogo funcional](testes-funcionais/README.md) e no relatório regenerável `tests/reports/backup_tests_report.html`.

```powershell
python -B -m unittest discover -s tests -p test_backup_checkpoint_io.py -v
python -B tests/run_backup_tests_html.py
```

Falha de disco cheio é injetada; não houve ensaio de interrupção elétrica real nem medição SMART/TBW. Nenhum acervo de produção foi usado.

## Gravações adicionais e desgaste de SSDs

Com a proteção habilitada, o diário JSON por operação e os bancos de cache/progresso acrescentam gravações no volume que armazena o repositório. Isso pode contribuir para acelerar o desgaste de um SSD, conforme a carga efetiva. Os lotes descritos neste documento reduzem operações de persistência, mas os números medidos não representam gravações físicas da NAND nem permitem estimar anos de vida útil. Consulte [TBW, amplificação de escrita e limites de medição](../README.md#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

Desabilitar a proteção elimina o diário por operação e a persistência periódica de cache/progresso desse modo, mantendo as gravações dos próprios dados, o estado da execução, manifestos, relatórios e checkpoints em pausa/parada segura. A escolha troca recuperação de uma queda pela necessidade de reiniciar e conferir o repositório; não altera a exigência de conferir as cópias.

## Modo opcional sem proteção contra interrupção abrupta

Na tela **Backup Preservacional**, marque ou desmarque **Desabilitar proteção contra interrupção abrupta** antes de executar. O controle sempre aparece, mesmo se o campo não existir no plano. A escolha prevalece apenas para o novo job e não modifica o JSON original; fica congelada junto com o plano efetivo, inclusive para retomada. Abrir um plano carrega seu valor como seleção inicial, que pode ser alterada antes de executar. Sem o campo, a seleção inicial mantém a proteção.

O **Editar Plano de Backup** também oferece a opção para definir o valor padrão salvo no JSON. Não é necessário usar o editor nem salvar o plano para escolher o modo na execução. Jobs existentes mantêm sua configuração.

No JSON, a configuração equivalente é:

```json
"options": {
  "algo": "sha256",
  "disable_abrupt_recovery": true
}
```

O padrão é `false` ou opção ausente: a proteção descrita nas seções anteriores permanece ativa. Somente booleanos JSON são aceitos; `"true"` e `"false"` como textos são recusados.

Com a opção em `true`:

- Não são criados JSONs individuais em `checkpoints/operations`, nem bancos periódicos de cache de hashes/progresso para essa execução. Os registros por arquivo ficam em memória até um ponto seguro.
- **Pausar**, **Parar** e **Cancelar** solicitam uma interrupção cooperativa. O arquivo atual termina de ser copiado, conferido e publicado; os manifestos pendentes são gravados e um checkpoint único incorpora os registros concluídos. O job só muda para pausado/parado/cancelado após confirmação. Pode ser necessário aguardar um arquivo grande.
- **Retomar**, somente de um job pausado, abre outro subprocesso e mantém o mesmo identificador da execução. O manifesto completo de origem é validado e hashes de arquivos com metadados inalterados são reutilizados sem reler conteúdo; arquivos novos/alterados são recalculados. O destino é conferido; arquivos já incorporados ao manifesto não precisam ser copiados novamente.
- **Reiniciar** aguarda o mesmo ponto seguro e inicia uma nova execução incremental, com novo identificador. Retomar fica indisponível enquanto a pausa segura está sendo preparada; aguarde o status Pausado confirmado.
- O fechamento normal da janela principal aguarda o ponto seguro quando há cópia em execução. Se a pausa foi solicitada ou já confirmada, preserva o status Pausado. Não force o encerramento enquanto a janela informa que está aguardando o arquivo atual.
- A conclusão mantém seu relatório normal. Um JSON pequeno de **estado** é gravado na preparação e em falhas; ele não representa checkpoint recuperável. `safe_checkpoint=true` identifica exclusivamente uma pausa/parada/cancelamento confirmado. Ao retomar, esse indicador é invalidado antes de modificar novos arquivos.

Queda de energia, término pelo Gerenciador de Tarefas ou falha no meio da publicação **não têm recuperação automática garantida** neste modo. O programa recusa apresentar um estado `RUNNING`/`FAILED` sem confirmação como checkpoint seguro. Use **Reiniciar** e confira o repositório; temporários ou versões deixados pela interrupção podem exigir análise manual. A verificação de hashes da cópia, o versionamento e a trava do repositório continuam ativos.

Arquivos de operações e bancos de execuções anteriores não são apagados por essa opção. Diários protegidos anteriores ainda são reconciliados antes de iniciar a execução seguinte. A opção evita novos arquivos por operação; não faz limpeza do histórico existente.

A comunicação de controle usa um único arquivo de comando por job, escrito apenas ao acionar os controles, fora da pasta `operations`. Checkpoint de pausa/parada e relatórios permanecem na estrutura `thor-backup`; preserve essa estrutura inteira ao transportar o backup.

Os testes de [test_backup_graceful_mode.py](../tests/test_backup_graceful_mode.py) cobrem ausência de arquivos por operação, pause/stop/cancel/restart reais, retomada sem recópias, pedido de retomada durante pausa pendente, checkpoint recusado após `os._exit`, opção booleana, editor Tk real e espera da janela principal. O modo protegido mantém os testes anteriores de recuperação abrupta.

Validação do modo opcional em 21/12/2026, Windows 11/Python 3.13.5: **266 testes em 109,069 s, 264 aprovados, zero falhas/erros e dois SKIPs**. Após serializar a preparação do arquivo de controle com os pedidos do Worker, os onze testes novos e os vinte testes de ciclo de vida foram executados novamente. O teste antigo de cancelamento/retomada passou a usar uma barreira explícita em RUNNING, sem depender de observar um estado transitório rápido.

A opção independente na tela operacional acrescenta três testes: override true com campo ausente e retomada real; override false com backend protegido; checkbox Tk nos dois sentidos. O plano original é comparado antes/depois para comprovar que permanece intacto.

Validação da opção independente na tela de execução, em 21/12/2026, Windows 11/Python 3.13.5: **269 testes em 121,926 s, 267 aprovados, zero falhas/erros e dois SKIPs**. O módulo de modo cooperativo passou a conter 14 testes, incluindo os três casos de override da execução.

## Pausar, Retomar e Parar na tela do Worker

**Pausar** termina com o job Pausado. No modo sem proteção abrupta, aguarda copiar/conferir/publicar o arquivo atual e confirmar checkpoint seguro; enquanto aguarda, o job continua Em execução. Com proteção ativa, suspende o processo e mantém o checkpoint PAUSED.

**Retomar** atende exclusivamente jobs pausados. Se o Worker está pausado, continua essa pausa; caso contrário, selecione exatamente um job pausado recuperável na grade. Jobs parados, com erro ou cancelados são recusados também pelo backend. A recuperação explícita por CLI permanece separada desses controles de interface.

**Parar** encerra a execução com status Parado. Mesmo com checkpoint existente, use **Reiniciar** para criar uma nova execução incremental; arquivos já válidos podem ser aproveitados pela lógica incremental. Fechar normalmente o Thor preserva um job Pausado e aguarda uma pausa segura ainda pendente, sem convertê-la em Parado.

## Manifesto completo e progresso de transferências

Antes de iniciar as cópias, o backup salva `thor-backup/checkpoints/<nome>.source-manifest.json`: um manifesto completo dos hashes e metadados de todos os arquivos selecionados na origem. O checkpoint guarda seu checksum SHA-256. Esse arquivo é diferente dos manifestos em `thor-backup/manifests/`, que representam somente arquivos já confirmados no destino e podem estar incompletos durante o backup.

Ao **Retomar**, verifica a integridade do arquivo e seu vínculo com a execução, o plano e o algoritmo. Reenumera a origem e compara tamanho, datas e identificação dos arquivos: os hashes dos arquivos inalterados são reutilizados, sem reler seu conteúdo. Arquivos novos ou com metadados alterados têm hashes calculados; removidos deixam a seleção atual. Isso funciona com a proteção abrupta habilitada ou desabilitada. O log informa quantos hashes foram reutilizados e recalculados.

Manifesto ausente, corrompido ou incompatível provoca reconstrução segura, aproveitando o cache SQLite válido quando disponível. Jobs antigos sem esse manifesto completo precisam criá-lo na primeira retomada. **Executar/Reiniciar** inicia nova execução e recalcula a origem; não reutiliza esse arquivo da execução anterior.

O manifesto completo é gravado de uma só vez e não é regravado em retomadas sem alterações. Mesmo no modo sem proteção abrupta, existe essa gravação antes da cópia, além do estado e dos resultados finais; ela não cria diário nem checkpoint periódico por arquivo e não substitui a exigência de uma pausa segura para retomar. O arquivo cresce conforme a seleção e os metadados registrados. Reutilizar hashes por metadados não é uma nova prova de fixidez da origem: alterações de conteúdo que preservem todos esses metadados podem passar despercebidas. Use nova execução/verificação completa quando precisar reler o conteúdo.

A ordem das cópias usa apenas as transferências necessárias nesta etapa, incluindo reparos após conferir o destino. Na retomada, X reinicia em 1 entre os pendentes. Cada início mostra `Copiando arquivo X de um total de Y arquivos`; a confirmação avança o percentual por arquivos, chegando a 100% somente na última cópia verificada. Não estima bytes ou duração. A conferência do destino tem progresso separado; a contagem geral do backup ainda inclui os inalterados.
