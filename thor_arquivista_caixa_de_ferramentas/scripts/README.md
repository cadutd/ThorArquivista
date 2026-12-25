# Manual dos Scripts - Thor Arquivista

Esta pasta contém os scripts de linha de comando usados pelo Thor Arquivista. Eles também são chamados pela interface gráfica por meio do `Worker`, mas podem ser executados diretamente no terminal.

Execute os comandos a partir da raiz do projeto:

```bash
python scripts/<script>.py --help
```

No Windows, use aspas em caminhos com espaços. Os manifestos BagIt gravam caminhos relativos com `/`, mesmo quando o comando recebe caminhos com `\`.

Na interface do Worker, **Retomar** é permitido apenas para jobs **Pausados**. Jobs **Parados**, com erro ou cancelados exigem **Reiniciar**; no backup, isso cria nova execução incremental. Durante a preparação de uma pausa segura, aguarde a confirmação do status Pausado. A recuperação explícita por CLI (`--resume` ou `retomar`) conserva seu contrato próprio, separado dos botões do Worker.

Quando uma opção de progresso está disponível, os scripts usam logs econômicos: total inicial, atualização em marcos de 5%, quantidade restante e resumo final de duração/média. Esse formato evita excesso de saída em lotes grandes e reduz escrita em disco quando os scripts são executados pela interface gráfica.

---

## Checkpoints e SSDs

Com proteção ativa, checkpoints acrescentam gravações e podem contribuir para o desgaste do SSD que os armazena. O impacto não é estimado pelo número de arquivos ou commits. Consulte [TBW, amplificação de escrita, limites de medição e diferenças entre funções](../README.md#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds). A proteção permanece ativa por padrão; desabilitá-la reduz gravações de recuperação e exige considerar o custo de uma nova execução após queda.

## Sumário

- [`inventory_acervos.py`](#inventory_acervospy)
- [`hash_files.py`](#hash_filespy)
- [`compare_manifests.py`](#compare_manifestspy)
- [`verify_fixity.py`](#verify_fixitypy)
- [`build_bag.py`](#build_bagpy)
- [`validate_bag.py`](#validate_bagpy)
- [`incremental_backup_from_fixity.py`](#incremental_backup_from_fixitypy)
- [`build_sip.py`](#build_sippy)
- [`format_identify.py`](#format_identifypy)
- [`replicate_storage.py`](#replicate_storagepy)
- [`backup_plan.py`](#backup_planpy)
- [`duplicate_finder.py`](#duplicate_finderpy)
- [`delete_duplicates_by_manifest.py`](#delete_duplicates_by_manifestpy)
- [`premis_converter.py`](#premis_converterpy)
- [`premis_log.py`](#premis_logpy)
- [Módulo de apoio: `pd_common.py`](#modulo-de-apoio-pd_commonpy)
- [Utilitário de raiz: `gerador_bat.py`](#utilitario-de-raiz-gerador_batpy)
- [Boas práticas](#boas-praticas)
- [Licença](#licenca)

---

## `hash_files.py`

Gera manifesto BagIt de uma pasta.

**SSD e checkpoints:** A proteção grava o cache SQLite junto ao manifesto. Desabilitá-la evita gravar esse cache por arquivo, mantendo o manifesto final. Veja [possível desgaste e critérios para desabilitar a proteção](../README.md#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

Por padrão, cada hash concluído é salvo em `<saida>.checkpoint.sqlite3`. Use `--resume` para
reutilizar hashes de arquivos inalterados ou `--restart` para recalcular todos
(também é o comportamento padrão). Os dois modos são mutuamente exclusivos.
Mudanças de raiz, algoritmo ou filtros invalidam o reaproveitamento anterior.
Um manifesto existente só é substituído quando a geração termina sem erros.
Uma trava em `<saida>.lock` impede gerações simultâneas para a mesma saída.
Somente a tela Controle do Worker oferece a gestão dos jobs: pausa e retomada do
processo, parada com preservação do checkpoint e reinício. Gerar Manifesto apenas
configura e enfileira a geração. A retomada após parada pode recalcular o arquivo que
estava em processamento, preservando os hashes já confirmados.

Para gerar sem proteção contra interrupção abrupta:

```bash
python scripts/hash_files.py --raiz "D:/acervo" --saida "D:/acervo/manifest-sha256.txt" --disable-abrupt-recovery --restart
```

Esse modo não cria nem atualiza SQLite e ignora checkpoints anteriores, preservando seus arquivos. Mantém cálculo completo, validação da origem, trava `.lock` e publicação final via `.partial`. Pausa no mesmo processo é retomável; após parada ou queda, reinicie o cálculo. `--resume` com essa opção retorna `1`. O checkbox equivalente está em **Gerar Manifesto** e vem desmarcado por padrão. As outras funções mantêm suas políticas de checkpoint.

Formato de saída:

```text
<hash>  <caminho/relativo>
```

Uso básico:

```bash
python scripts/hash_files.py --raiz "D:/acervo" --saida "D:/acervo/manifest-sha256.txt"
```

Uso com opções:

```bash
python scripts/hash_files.py \
  --raiz "D:/acervo" \
  --saida "D:/relatorios/manifest-sha256.txt" \
  --algo sha256 \
  --ignore-hidden \
  --pattern "**/*.pdf" \
  --workers 8 \
  --progress
```

Parâmetros:

| Parâmetro | Descrição |
|---|---|
| `--raiz` | Pasta raiz a varrer. Obrigatório. |
| `--saida` | Arquivo de manifesto a gravar. Obrigatório. |
| `--algo` | Algoritmo de hash. Padrão: `sha256`. |
| `--include-ext` | Extensões a incluir, sem ponto. Ex.: `pdf tif jpg`. |
| `--exclude-ext` | Extensões a excluir, sem ponto. |
| `--min-size` | Tamanho mínimo em bytes. |
| `--max-size` | Tamanho máximo em bytes. |
| `--modified-after` | Inclui arquivos modificados após `YYYY-MM-DD`. |
| `--modified-before` | Inclui arquivos modificados antes de `YYYY-MM-DD`. |
| `--pattern` | Glob relativo. Ex.: `**/*.pdf`. |
| `--ignore-hidden` | Ignora itens ocultos iniciados por ponto. Desativado por padrão; na interface gráfica, a opção correspondente abre desmarcada. |
| `--follow-symlinks` | Segue links simbólicos. |
| `--workers` | Número de threads. |
| `--progress` | Mostra progresso no `stderr` em marcos de 5%, com quantidade restante e resumo final. |

Saída esperada:

```text
f2ca1bb6c7e907d06dafe4687e579fce  documento.pdf
9f86d081884c7d659a2feaa0c55ad015  subpasta/imagem.tif
```

---

## `compare_manifests.py`

Compara dois manifestos pelo hash do conteúdo, sem abrir os arquivos originais. Nomes diferentes com o mesmo hash representam conteúdo existente; mesmo caminho com hash diferente representa conteúdo diferente. Os dois manifestos devem usar o mesmo algoritmo. Aceita TXT UTF-8 (`<hash>  <caminho>`, BOM, comentários e checksum GNU) e o manifesto completo de origem JSON Thor versão 1. O JSON tem sua estrutura e algoritmo lidos; o checksum externo registrado no checkpoint do backup não é verificado por este comparador.

```powershell
python scripts/compare_manifests.py --manifesto-a "D:/A/manifest-sha256.txt" --manifesto-b "D:/B/manifest-sha256.txt" --relatorio "D:/relatorios/comparacao.txt"
```

| Parâmetro | Descrição |
|---|---|
| `--manifesto-a` | Primeiro manifesto; obrigatório. |
| `--manifesto-b` | Segundo manifesto; obrigatório. |
| `--relatorio` | TXT completo. Padrão: `<nome-de-B>.comparacao-manifestos.txt` ao lado de B. |
| `--listar-duplicatas-a` | Inclui os grupos e caminhos duplicados de A. Desabilitado por padrão. |
| `--listar-duplicatas-b` | Inclui os grupos e caminhos duplicados de B. Desabilitado por padrão. |

Para incluir as duas listagens opcionais (cada flag pode ser usada separadamente):

```powershell
python scripts/compare_manifests.py --manifesto-a "D:/A/manifest-sha256.txt" --manifesto-b "D:/B/manifest-sha256.txt" --relatorio "D:/relatorios/comparacao.txt" --listar-duplicatas-a --listar-duplicatas-b
```

O TXT sempre inclui totais A/B, quantidades B ausente em A e A ausente em B, contagens de duplicatas A/B e lista dos caminhos de B com hashes ausentes em A. Cada caminho de B com hash ausente conta individualmente, mesmo que esse hash também seja duplicado dentro de B. Ausência é por existência do hash, não pela multiplicidade de cópias no outro manifesto.

Duplicatas são cópias adicionais por grupo de hash: N caminhos têm N−1 duplicatas. O relatório também mostra grupos e arquivos participantes. As listagens opcionais contêm todos os caminhos do grupo. Caminhos repetidos com o mesmo hash são contados uma vez; conflitos de hashes no mesmo caminho são recusados.

O stdout traz apenas as seis contagens principais e o caminho do relatório, evitando listas extensas no log. Usa `<relatório>.lock` e publicação via `<relatório>.partial`, sem SQLite. O resultado anterior é preservado em erros e entradas alteradas durante a operação; o relatório e seus auxiliares não podem coincidir com os manifestos de entrada. Diferenças retornam 0; falha operacional retorna 2; interrupção retorna 130. A tela oferece **Ver relatório** e os controles gerais ficam no Worker; após encerrar o processo, execute novamente, pois não existe checkpoint de comparação.

Consulte [semântica, formatos e opções na interface](../README.md#tarefas--comparar-manifestos).

## `verify_fixity.py`

A proteção é ativada por padrão. Para executar sem checkpoint por arquivo:

**SSD e checkpoints:** A proteção grava resultados SQLite junto ao relatório. Desabilitá-la evita esses checkpoints, mantendo a verificação e o relatório final. Veja [possível desgaste e critérios para desabilitar a proteção](../README.md#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

```bash
python scripts/verify_fixity.py --raiz "D:/acervo" --manifesto "D:/acervo/manifest-sha256.txt" --disable-abrupt-recovery --restart
```

O checkbox **Desabilitar proteção contra interrupção abrupta**, na tela Verificar Fixidez, encaminha essa opção ao job. Não cria nem altera SQLite, não reutiliza resultados anteriores e mantém cálculo, detecção de divergências/extras, trava e relatório final. Pausa no mesmo processo é retomável; após parada ou queda, use Reiniciar. `--resume` com proteção desabilitada retorna `2`, preservando o relatório anterior. O modo do backup preservacional não é alterado por essa escolha.


Verifica fixidez comparando uma pasta com um manifesto BagIt.

Pausar, parar, retomar e reiniciar um job pela interface são ações exclusivas da
tela Controle do Worker. O painel Verificar Fixidez apenas enfileira a execução.
`--resume` reutiliza verificações concluídas de arquivos inalterados, enquanto
`--restart` verifica tudo novamente (padrão). Esses modos são mutuamente exclusivos.
Arquivos ausentes ou com erro de leitura são sempre tentados novamente. A busca
de extras é refeita, e mudanças no manifesto, raiz ou algoritmo invalidam o cache.

No modo protegido, o checkpoint fica em `<relatório>.checkpoint.sqlite3`, e a trava de execução em
`<relatório>.lock`. O TXT é gravado primeiro em `<relatório>.partial` e só então
substitui a saída anterior. Uma parada pode exigir a releitura do arquivo que
estava em processamento; resultados já confirmados permanecem no checkpoint.
Não há gravação alternativa silenciosa em outra pasta quando a saída falha.

Uso básico:

```bash
python scripts/verify_fixity.py --raiz "D:/acervo" --manifesto "D:/acervo/manifest-sha256.txt"
```

Uso com relatório de extras:

```bash
python scripts/verify_fixity.py \
  --raiz "D:/acervo" \
  --manifesto "D:/acervo/manifest-sha256.txt" \
  --report-extras \
  --max-list-items 200 \
  --report-file "D:/acervo/relatorios/fixity_2026-08-01.txt" \
  --progress
```

Parâmetros:

| Parâmetro | Descrição |
|---|---|
| `--raiz` | Pasta onde os arquivos esperados estão. Obrigatório. |
| `--manifesto` | Manifesto BagIt a validar. Obrigatório. |
| `--algo` | Força o algoritmo. Se omitido, tenta inferir de `manifest-<algo>.txt`. |
| `--workers` | Número de threads de verificação. |
| `--progress` | Mostra progresso em marcos de 5%, com quantidade restante e resumo de tempo/média. |
| `--strict-missing` | Deixa explícito que faltantes geram erro. |
| `--report-extras` | Compatibilidade. O relatório final sempre lista arquivos extras. |
| `--max-list-items` | Máximo de itens por lista no stdout/log. Padrão: `200`; use `0` para listar tudo. |
| `--report-file` | Caminho do relatório completo. Padrão: `<nome-do-manifesto>.fixity-report.txt` ao lado do manifesto, usando o nome base sem `.txt`. |
| `--disable-abrupt-recovery` | Desabilita checkpoint SQLite por arquivo. Após parada/queda, exige reinício. Incompatível com `--resume`. |
| `--resume` | Retoma verificações concluídas e válidas do checkpoint. |
| `--restart` | Verifica todos os arquivos novamente, sem reaproveitar resultados. Padrão. |

Códigos de saída:

| Código | Significado |
|---|---|
| `0` | Hashes conferem, sem faltantes nem erros de leitura ou enumeração. A presença de extras, isoladamente, não altera o código. |
| `1` | Há faltantes, hashes divergentes, erro de leitura ou busca de extras incompleta. |
| `2` | Falha operacional: raiz/manifesto inválido ou inacessível, formato inválido, algoritmo não suportado, conflito de execução ou falha de checkpoint/relatório. |

### Caminhos longos e pastas de rede

No Windows, as operações de leitura e enumeração usam automaticamente caminhos estendidos: `\\?\C:\...` para caminhos locais e `\\?\UNC\servidor\compartilhamento\...` para UNC. Os caminhos do manifesto continuam relativos, com `/`; não é necessário adicionar esses prefixos ao comando.

Exemplo no PowerShell:

```powershell
python scripts/verify_fixity.py --raiz "\\servidor\compartilhamento\acervo" --manifesto "C:/relatorios/manifest-sha256.txt" --report-file "C:/relatorios/fixity.txt" --workers 4 --progress
```

Erros transitórios de leitura, rede e ausência momentânea têm até três tentativas, com pausas de 0,25 e 0,5 segundo. Uma nova tentativa de leitura reinicia o cálculo do hash. Falhas permanentes, como permissão negada, são registradas sem repetição desnecessária. A enumeração de extras também é repetida em falhas transitórias; os resultados parciais de uma tentativa que falhou são descartados.

| Status TSV | Significado |
|---|---|
| `MISSING` | O sistema informou ausência após as tentativas e a raiz permaneceu acessível. |
| `CORRUPT` | Leitura concluída, mas o hash difere do manifesto. |
| `ERROR` | Não foi possível verificar o arquivo; não é contado como corrompido. O detalhe inclui o erro original, caminho completo e comprimento, ou informa que a raiz ficou inacessível. |
| `EXTRA` | Arquivo encontrado na pasta e ausente no manifesto. |
| `SCAN_ERROR` | Busca por extras incompleta; usa `.` no campo `path` e não representa arquivo a restaurar. |

O relatório mantém contagens separadas de hashes divergentes e erros de acesso ou leitura. Quando a enumeração falha, exibe **Busca de extras: incompleta (a contagem não é conclusiva)** e retorna `1`. Registros íntegros (`OK`) são omitidos do TSV.

Para rever falsos ausentes de relatórios antigos, execute novamente com a versão atual, especialmente quando o caminho completo tiver 260 caracteres ou mais. As novas tentativas não garantem acesso se a rede ou as permissões continuarem indisponíveis.

Relatório final:

```text
=== Verificação de fixidez ===
Manifesto : D:\acervo\manifest-sha256.txt
Raiz      : D:\acervo
Algoritmo : sha256
Total no manifesto: 100
Arquivos verificados íntegros: 100
Arquivos verificados corrompidos: 0
Erros de acesso ou leitura: 0
Arquivos no manifesto ausentes na pasta analisada: 0
Divergências: 0
Arquivos na pasta analisada ausentes no manifesto: 0
Busca de extras: concluída

-- Arquivos no manifesto ausentes na pasta analisada --
Nenhum

-- Arquivos verificados corrompidos ou com erro --
Nenhum

-- Arquivos na pasta analisada ausentes no manifesto --
Nenhum

=== Resumo final da verificação ===
Total no manifesto: 100
Arquivos verificados íntegros: 100
Arquivos verificados corrompidos: 0
Erros de acesso ou leitura: 0
Arquivos no manifesto ausentes na pasta analisada: 0
Arquivos na pasta analisada ausentes no manifesto: 0
Tempo de verificação: 12.34s
Média por arquivo verificado: 0.1234s/arquivo
```

Exemplo de stdout/log quando há lista grande compactada:

```text
[INFO] Verificação finalizada: 30860 arquivo(s) verificado(s) em 2364.43s; média 0.0766s/arquivo
[INFO] Procurando arquivos extras em disco...
=== Verificação de fixidez ===
Total no manifesto: 30860
Arquivos verificados íntegros: 28363
Arquivos verificados corrompidos: 0
Erros de acesso ou leitura: 0
Arquivos no manifesto ausentes na pasta analisada: 2497
Arquivos na pasta analisada ausentes no manifesto: 0
Busca de extras: concluída

-- Arquivos no manifesto ausentes na pasta analisada --
data/foto_0001.jpg
data/foto_0002.jpg
... 2297 item(s) omitidos nesta visualização.

Relatório completo: D:\acervo\relatorios\fixity_2026-08-01.txt

=== Resumo final da verificação ===
Total no manifesto: 30860
Arquivos verificados íntegros: 28363
Arquivos verificados corrompidos: 0
Erros de acesso ou leitura: 0
Arquivos no manifesto ausentes na pasta analisada: 2497
Arquivos na pasta analisada ausentes no manifesto: 0
```

As contagens e seções de listas aparecem mesmo quando o valor é `0`; listas vazias usam `Nenhum`. Quando o manifesto está dentro da pasta analisada, o próprio arquivo de manifesto não é contado como extra. Para listas grandes, o stdout/log mostra apenas os primeiros itens de cada seção e informa o caminho do relatório TXT completo.

O relatório TXT é sempre emitido. Além da visualização humana, ele contém a seção `Dados estruturados para backup incremental` em TSV:

```text
# Registros OK são omitidos para reduzir o tamanho do relatório.
status	path	expected_hash	actual_hash	detail
MISSING	data/b.txt	<hash>		Arquivo listado no manifesto ausente na pasta analisada
CORRUPT	data/c.txt	<hash>	<hash_atual>	Hash gerado diferente do hash no manifesto
ERROR	data/restrito.txt	<hash>		Erro de acesso; caminho completo e comprimento registrados no detalhe
EXTRA	data/d.txt			Arquivo presente na pasta analisada e ausente no manifesto
SCAN_ERROR	.			Busca de extras incompleta: erro de acesso ao diretório
```

---

## `build_bag.py`

A proteção contra interrupção abrupta é ativada por padrão. Para construir sem checkpoint SQLite:

**SSD e checkpoints:** A proteção grava o SQLite de construção ao lado do pacote. Desabilitá-la mantém o progresso em memória e preserva as transferências e verificações do pacote. Veja [possível desgaste e critérios para desabilitar a proteção](../README.md#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

```bash
python scripts/build_bag.py "D:/origem" "E:/pacotes/novo-bag" --disable-abrupt-recovery --restart
```

O checkbox equivalente está na tela **Gerar Pacote BagIt**, desmarcado por padrão. Os registros de transferência ficam somente em memória; copy/link/move e validações continuam disponíveis. Pausar/retomar o mesmo processo funciona. Após parada/queda, a reconstrução usa área nova, sem reaproveitar as transferências do parcial; `--resume` com essa opção retorna `2`.

O destino deve estar vazio ou ausente. Pacotes publicados e áreas parciais anteriores são preservados. Se a falha ocorreu após publicar o pacote, escolha outro destino/nome ou confira o pacote existente; ele não será sobrescrito por inferência de propriedade. Em move, pode restar parte dos originais após interrupção na limpeza; confira pacote e origem antes de outra tentativa. A remoção de originais continua ocorrendo somente após validar o pacote publicado. SQLite anterior não é consultado nem alterado no modo desabilitado.


Cria pacote BagIt completo.

Pela interface, a gestão do job ocorre exclusivamente no Controle do Worker.
A tela Gerar Pacote BagIt apenas enfileira, usando o diretório pai e o nome para
formar o destino final. Pela CLI, `dst` já é o caminho completo do pacote.

Use `--resume` para retomar transferências confirmadas ou `--restart` para criar
uma nova área de trabalho e reconstruir. Sem essas opções, uma construção com
checkpoint anterior é recusada. Os argumentos da retomada devem corresponder ao
checkpoint. Cópias alteradas são refeitas; arquivos removidos da seleção ou
alterações de configuração exigem reinício.

A área `.<nome>.bagit-work-<id>` fica ao lado do destino. No modo protegido, o checkpoint
`<dst>.bagit.checkpoint.sqlite3` e a trava `<dst>.bagit.lock` ficam fora do BagIt.
O pacote só aparece no destino final após validação. Pacotes anteriores são
preservados em `<dst>.bagit-previous-<id>` no reinício; áreas de tentativas
anteriores também são mantidas. Um destino não vazio sem comprovação no
checkpoint é recusado, sem apagar arquivos.

Em `move`, a construção copia e verifica os dados antes de remover a origem.
A remoção ocorre somente após publicar e validar o pacote; uma interrupção nessa
fase pode ser retomada com a proteção ativada, sem perder os arquivos já movimentados. A origem alterada
depois da publicação é preservada. O reinício também recupera os arquivos de uma
movimentação concluída a partir do pacote registrado no checkpoint.

Saídas principais:

```text
bagit.txt
bag-info.txt
manifest-sha256.txt
data/
tagmanifest-sha256.txt   # opcional
```

Uso básico:

```bash
python scripts/build_bag.py "D:/acervo/fonte" "D:/bags/bag_001"
```

Uso com metadados e tagmanifest:

```bash
python scripts/build_bag.py "D:/acervo/fonte" "D:/bags/bag_001" \
  --algo sha256 \
  --mode copy \
  --pattern "**/*.pdf" \
  --tagmanifest \
  --organization "APESP" \
  --source-organization "Secretaria X" \
  --contact-name "Nome do contato" \
  --contact-email "contato@example.org" \
  --description "Transferência 2026-04" \
  --profile apesp \
  --profile-param transfer_id=TRF-2026-001
```

Parâmetros:

| Parâmetro | Descrição |
|---|---|
| `src` | Pasta fonte do payload. Obrigatório. |
| `dst` | Pasta destino do BagIt. Obrigatório. |
| `--algo` | Algoritmo do manifesto. Padrão: `sha256`. |
| `--mode` | `copy`, `link` ou `move`. Padrão: `copy`. |
| `--resume` | Retoma transferências confirmadas e a publicação/remoção interrompida. |
| `--restart` | Reconstrói em nova área de trabalho, preservando a versão anterior. |
| `--pattern` | Glob dos arquivos a empacotar. Padrão: `*`. |
| `--include-hidden` | Inclui arquivos ocultos. |
| `--follow-symlinks` | Segue links simbólicos. |
| `--tagmanifest` | Gera tagmanifest dos arquivos de tag. |
| `--organization` | Valor de `Organization`. |
| `--source-organization` | Valor de `Source-Organization`. |
| `--contact-name` | Valor de `Contact-Name`. |
| `--contact-email` | Valor de `Contact-Email`. |
| `--description` | Valor de `External-Description`. |
| `--profile` | Nome lógico em `profiles/[nome]-profileBagit.json` ou caminho JSON. |
| `--profile-param` | Parâmetro extra `chave=valor`. Pode repetir. |

Observações:

- O destino deve não existir ou estar vazio.
- Em `--mode link`, se hardlink não for suportado, o script faz fallback para cópia.
- Profiles podem preencher campos obrigatórios de `bag-info.txt`.
- Transferência e geração do manifesto do payload registram progresso em marcos de 5% e resumo de tempo/média.

---

## `validate_bag.py`

A gestão do job pela interface é exclusiva do Controle do Worker. A tela Validar
Pacote BagIt apenas configura e enfileira. Pela CLI, com proteção ativa, `--resume` retoma hashes
confirmados do checkpoint e `--restart` valida tudo novamente (padrão). Ausências
e erros de leitura são sempre tentados novamente. Estrutura e extras são
reavaliados; alterações nos manifestos ou no filtro de algoritmo invalidam o cache.

**SSD e checkpoints:** A proteção grava resultados SQLite junto ao relatório externo. Desabilitá-la evita esse cache, mantendo a validação completa e o relatório final. Veja [possível desgaste e critérios para desabilitar a proteção](../README.md#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

`--report-file <arquivo>` escolhe o relatório TXT, obrigatoriamente fora do pacote.
Sem essa opção, usa `<caminho-do-pacote>.validation-report.txt`. Por padrão, o checkpoint fica
em `<relatório>.checkpoint.sqlite3`, com trava em `<relatório>.lock`. O novo TXT
é escrito em `<relatório>.partial` e só substitui o anterior ao terminar a gravação.
A validação não escreve no pacote. A função Python `validate_bag()` continua sem
criar auxiliares quando usada internamente pela construção de pacotes.

Os códigos de saída são `0` para pacote válido, `2` para pacote inválido e `3`
para falha operacional, como conflito de execução ou erro ao gravar o relatório.

Valida um pacote BagIt gerado pelo Thor Arquivista.

Uso básico:

```bash
python scripts/validate_bag.py "D:/bags/bag_001"
```

Uso com progresso e algoritmo específico:

```bash
python scripts/validate_bag.py "D:/bags/bag_001" --algo sha256 --progress
```

`--disable-abrupt-recovery` desabilita a gravação de checkpoints SQLite por arquivo e ignora o cache anterior, preservando o banco existente. Mantém todas as validações, a trava e a publicação completa do relatório externo. Pausa e retomada no mesmo processo continuam disponíveis; após parada ou queda, use Reiniciar. Combinar com `--resume` retorna 3.

```bash
python scripts/validate_bag.py "D:/bags/bag_001" --disable-abrupt-recovery --restart
```

Parâmetros:

| Parâmetro | Descrição |
|---|---|
| `--disable-abrupt-recovery` | Executa sem checkpoint persistente; após interrupção exige reinício completo. |
| `bag` | Pasta raiz do pacote BagIt. Obrigatório. |
| `--algo` | Valida apenas manifestos do algoritmo informado. Se omitido, valida todos os `manifest-*.txt` e `tagmanifest-*.txt`. |
| `--progress` | Mostra progresso no `stderr` em marcos de 5%, com quantidade restante e resumo final. |

Validações executadas:

- presença de `bagit.txt`, `bag-info.txt` e `data/`;
- conteúdo mínimo de `bagit.txt` para BagIt 0.97 e UTF-8;
- hash dos arquivos listados em `manifest-*.txt`;
- arquivos de payload ausentes, corrompidos ou extras em `data/`;
- hash dos arquivos listados em `tagmanifest-*.txt`, quando existirem.

O script retorna `0` quando o pacote é válido e `2` quando encontra inconsistências.

---

## `incremental_backup_from_fixity.py`

**Legado: descontinuado na interface em 20/12/2026.** O script foi preservado para compatibilidade com comandos e jobs existentes. Para backups gerenciados pelo Thor, use **Backup Preservacional**; este script não oferece a mesma conferência de hashes, publicação transacional e versionamento.

Aplica um backup incremental usando o relatório TXT estruturado emitido por `verify_fixity.py`.
Nos relatórios novos, registros `OK` são omitidos da seção TSV para reduzir o tamanho do arquivo. O script continua aceitando relatórios antigos que tenham linhas `OK`, ignorando-as.

Uso básico:

```bash
python scripts/incremental_backup_from_fixity.py \
  --relatorio-fixidez "D:/acervo/verify_fixity_report.txt" \
  --origem "D:/origem" \
  --destino "E:/backup" \
  --progress
```

Uso em simulação:

```bash
python scripts/incremental_backup_from_fixity.py \
  --relatorio-fixidez "D:/acervo/verify_fixity_report.txt" \
  --origem "D:/origem" \
  --destino "E:/backup" \
  --saida-relatorio "D:/acervo/incremental_report.txt" \
  --dry-run
```

Parâmetros:

| Parâmetro | Descrição |
|---|---|
| `--relatorio-fixidez` | Relatório TXT gerado por `verify_fixity.py`. Obrigatório. |
| `--origem` | Pasta de origem do backup. Obrigatório. |
| `--destino` | Pasta de destino a atualizar. Obrigatório. |
| `--saida-relatorio` | Relatório TXT da aplicação incremental. Se omitido, gera no destino. |
| `--dry-run` | Simula sem copiar arquivos. |
| `--progress` | Mostra progresso em marcos de 5%. |

Regras por status do relatório de fixidez:

| Status | Ação |
|---|---|
| `OK` | Ignora quando presente em relatórios antigos. |
| `MISSING` | Copia o arquivo da origem para o destino. |
| `CORRUPT` | Substitui o arquivo do destino pelo arquivo da origem. |
| `ERROR` | Tenta copiar novamente da origem. |
| `EXTRA` | Reporta, mas não exclui automaticamente. |
| `SCAN_ERROR` | Ignora: é falha de enumeração, não arquivo a copiar. Corrija o acesso e gere uma nova verificação para completar a busca de extras. |

Exemplo de relatório de aplicação:

```text
=== Backup incremental por relatório de fixidez ===
Relatório de fixidez: D:\acervo\verify_fixity_report.txt
Origem: D:\origem
Destino: E:\backup
Modo simulação: não
Registros lidos: 4
Registros OK ignorados: 0
Registros EXTRA ignorados: 1
Arquivos candidatos a copiar: 3
Arquivos copiados: 3
Arquivos ausentes na origem: 0
Caminhos inválidos no relatório: 0
Falhas de cópia: 0
```

Quando o caminho do relatório começa com `data/`, a origem também é testada sem esse prefixo. Isso permite usar relatórios de pacotes BagIt em que o destino mantém payload sob `data/`, mas a origem do backup é a pasta original.

---

## `build_sip.py`

Cria um SIP simples com objetos, metadados e manifesto SHA-256.

Estrutura gerada:

```text
<saida>/<sip-id>/
  objects/
  metadata/metadata.json
  manifest-sha256.txt
```

Uso básico:

```bash
python scripts/build_sip.py --fonte "D:/acervo/fonte" --saida "D:/sips" --sip-id "SIP_001"
```

Gerar também ZIP:

```bash
python scripts/build_sip.py \
  --fonte "D:/acervo/fonte" \
  --saida "D:/sips" \
  --sip-id "SIP_001" \
  --zip
```

Parâmetros:

| Parâmetro | Descrição |
|---|---|
| `--fonte` | Pasta de origem dos objetos. Obrigatório. |
| `--saida` | Diretório onde o SIP será criado. Obrigatório. |
| `--sip-id` | Identificador/nome do SIP. Obrigatório. |
| `--zip` | Compacta o SIP em ZIP. |
| `--no-zip` | Não compacta. Padrão. |
| `--config` | Arquivo YAML/JSON opcional. |
| `--log-jsonl` | Caminho de log JSONL opcional. |
| `--quiet` | Modo silencioso. |

---

## `format_identify.py`

Identifica formato de arquivos em uma pasta.

Se o utilitário externo `sf` (Siegfried) estiver disponível no `PATH`, o script usa Siegfried. Caso contrário, usa fallback por `mimetypes`.

Uso imprimindo no terminal:

```bash
python scripts/format_identify.py --raiz "D:/acervo"
```

Uso gravando JSONL:

```bash
python scripts/format_identify.py --raiz "D:/acervo" --saida "D:/relatorios/formatos.jsonl"
```

Parâmetros:

| Parâmetro | Descrição |
|---|---|
| `--raiz` | Pasta a varrer. Obrigatório. |
| `--saida` | Arquivo JSONL de saída. Se omitido, imprime no terminal. |
| `--config` | Arquivo YAML/JSON opcional. |
| `--log-jsonl` | Caminho de log JSONL opcional. |
| `--quiet` | Modo silencioso. |

Exemplo de linha JSONL:

```json
{"path":"D:/acervo/doc.pdf","sha256":"...","mime":"application/pdf","id":"fmt/18","format":"Acrobat PDF","basis":"...","relpath":"doc.pdf"}
```

---

## `replicate_storage.py`

Replica arquivos para um ou mais destinos e valida a cópia por manifesto.

**SSD e checkpoints:** A proteção grava checkpoints e registros de temporários em `<destino>.thor-copy/`. Desabilitá-la evita esses registros persistentes, mantendo a cópia, a sincronização e a conferência de integridade. Veja [possível desgaste e critérios para desabilitar a proteção](../README.md#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

Fluxo:

1. Seleciona os arquivos da origem e calcula os hashes SHA-256.
2. Grava cada arquivo em um temporário na mesma pasta do destino, confere seu
   hash e só então substitui o arquivo final.
3. Por padrão, salva um checkpoint independente para cada destino e verifica todos os arquivos
   de destino ao final, inclusive os reaproveitados na retomada.
4. Publica `manifest-sha256.txt` e `copy-report.txt` na pasta irmã
   `<destino>.thor-copy/`, junto a `copy.checkpoint.sqlite3`, `copy.lock` e `owner.json`.

As etapas de cópia e verificação usam progresso em marcos de 5% quando o script
não está em `--quiet`. `--resume` reaproveita cópias confirmadas e refaz arquivos
alterados. `--restart` refaz a operação (padrão). Arquivos que só existem no destino
permanecem preservados e são relacionados no relatório. Pastas vazias e arquivos
ocultos da origem também são copiados.

Pela interface, Copiar apenas enfileira; pausa, parada, retomada e reinício ficam
exclusivamente no Controle do Worker. Uma parada preserva os arquivos finais
confirmados e o arquivo anterior de uma transferência ainda incompleta. Os
temporários registrados no checkpoint são limpos na retomada.

Uso com um destino:

```bash
python scripts/replicate_storage.py --fonte "D:/acervo" --destino "E:/backup"
```

Uso com múltiplos destinos:

```bash
python scripts/replicate_storage.py \
  --fonte "D:/acervo" \
  --destino "E:/backup_1" \
  --destino "F:/backup_2"
```

A opção **Desabilitar proteção contra interrupção abrupta** começa desmarcada. Marcada, não cria nem atualiza SQLite por arquivo e não reutiliza checkpoints existentes; bancos e temporários de execuções anteriores são preservados. A verificação SHA-256, a sincronização da gravação, a substituição por arquivo temporário e a trava por destino permanecem ativas, assim como o manifesto e o relatório finais.

A pausa e retomada do mesmo processo continuam funcionando. Após parada ou queda, use **Reiniciar** para refazer todas as cópias. Uma queda pode deixar `.thor-copy-*.partial` sem registro no destino; esses arquivos não são usados para recuperação nem apagados automaticamente e podem aparecer como extras no relatório. Após conferir a execução concluída, podem ser removidos manualmente. Erros tratados normalmente removem o temporário da transferência atual.

Na CLI, use `--disable-abrupt-recovery --restart`. Combinar a opção com `--resume` retorna erro operacional (2). A pasta de controle, sua identificação, trava e resultados finais continuam sendo gravados; a opção elimina os checkpoints por arquivo.

```bash
python scripts/replicate_storage.py --fonte "D:/acervo" --destino "E:/backup" --disable-abrupt-recovery --restart
```

Parâmetros:

| Parâmetro | Descrição |
|---|---|
| `--disable-abrupt-recovery` | Desabilita checkpoints por arquivo; após parada ou queda exige reinício completo. |
| `--fonte` | Pasta de origem. Obrigatório. |
| `--destino` | Pasta de destino. Obrigatório; pode repetir. |
| `--verificar-hash` | Compatibilidade. A verificação por manifesto é sempre executada. |
| `--resume` | Retoma cópias confirmadas, conferindo novamente os destinos ao final. |
| `--restart` | Refaz a cópia sem aproveitar o cache. Padrão. |
| `--config` | Arquivo YAML/JSON opcional. |
| `--log-jsonl` | Caminho de log JSONL opcional. |
| `--quiet` | Modo silencioso. |

Proteção:

- Origem e destinos não podem se sobrepor; destinos sobrepostos entre si também são recusados.
- Destinos repetidos são deduplicados. A interface bloqueia conflitos com jobs de cópia ativos.
- Os auxiliares ficam fora dos dados copiados; manifestos presentes na origem são preservados como arquivos comuns.
- A trava por destino impede duas cópias simultâneas para o mesmo destino.
- Se a verificação falhar, o script encerra com erro.

---

## `backup_plan.py`

Os logs do backup usam UTF-8, inclusive quando o ambiente do terminal define `PYTHONIOENCODING=cp1252`. O Worker configura tanto a saída do subprocesso quanto sua leitura; `backup_verify.py` propaga UTF-8 para o verificador filho. Os comandos avulsos `backup_manifest_build.py` e `backup_report.py` também configuram UTF-8. Isso evita `charmap` em nomes com caracteres combinantes (por exemplo U+0303), preservando o nome original. Depois de uma falha desse tipo, use **Reiniciar** no Worker ou `--restart` na CLI com o mesmo plano e destino.

Com `--progress`, cada transferência informa `Copiando arquivo X de um total de Y arquivos`, cópias confirmadas, percentual por arquivos e quantidade restante. Y inclui reparos e apenas transferências necessárias nesta etapa; na retomada, a contagem recomeça entre as pendentes. A conferência dos arquivos inalterados no destino é mostrada separadamente. O percentual não estima bytes ou tempo.

Na retomada, o manifesto completo `checkpoints/<nome>.source-manifest.json` evita recalcular hashes de origem com metadados inalterados. Sua integridade e vínculo à execução/plano/algoritmo são validados; arquivos novos/alterados são reavaliados. O arquivo é publicado atomicamente antes das cópias, inclusive sem proteção abrupta, e fica referenciado por SHA-256 no estado. Um manifesto ausente/inválido ou checkpoint antigo usa reconstrução segura; Reiniciar cria nova execução e recalcula os hashes. O manifesto do destino continua representando somente cópias confirmadas. Veja [detalhes e limites](../README.md#manifesto-completo-de-origem-na-retomada).

Executa backup preservacional incremental com pastas e manifestos independentes por origem. Os arquivos ficam em `<destino>/<origem>/`; o manifesto atual fica em `<destino>/thor-backup/manifests/<origem>/manifest-<algo>.txt`. Os caminhos dentro de cada manifesto são relativos à pasta da respectiva origem no destino.

**SSD e checkpoints:** A proteção grava diário JSON por operação e cache/progresso SQLite no repositório. Desabilitá-la reduz essas gravações, mas mantém estado, resultados finais e checkpoint na pausa/parada segura. Veja [possível desgaste e critérios para desabilitar a proteção](../README.md#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

Uso básico e retomada (remova `thor-backup/checkpoints/STOP` antes de retomar pela linha de comando):

```bash
python scripts/backup_plan.py --config "D:/planos/backup.json" --progress
python scripts/backup_plan.py --resume --config "D:/planos/backup.json" --progress
```

Exemplo de plano:

```json
{
  "name": "acervo_institucional",
  "destination": "E:/Backup",
  "sources": [
    {"name": "documentos", "path": "D:/Acervo/Documentos"},
    {"name": "imagens", "path": "D:/Acervo/Imagens"}
  ],
  "options": {
    "algo": "sha256",
    "ignore_hidden": true,
    "follow_symlinks": false
  }
}
```

O algoritmo padrão é `sha256`; o editor também oferece `sha512` e `md5`. A opção `ignore_hidden` filtra nomes iniciados por ponto, e `follow_symlinks` controla o seguimento de links simbólicos.

Estrutura criada para esse plano:

```text
Backup/
  documentos/
  imagens/
  thor-backup/
    configs/acervo_institucional_<execucao>.json
    manifests/
      documentos/manifest-sha256.txt
      imagens/manifest-sha256.txt
    historico/<execucao>/
      documentos/manifest-sha256.txt
      imagens/manifest-sha256.txt
      alteracoes.json
    checkpoints/acervo_institucional.state.json
    relatorios/acervo_institucional_<execucao>_relatorio.txt
    logs/premis_events.jsonl
    versoes/<execucao>/<origem>/
```

`versoes/` recebe versões anteriores conferidas. `quarentena/` preserva conteúdo divergente do manifesto. O diário em `checkpoints/operations/` registra a cópia temporária, conferência, preservação, publicação e atualização dos manifestos. Cópias interrompidas não são publicadas como versões válidas.

O checkpoint usa JSON resumido e `<nome>.progress.sqlite3` para registros incrementais. Cache de hashes e progresso são confirmados em lotes de 500 ou cinco segundos, avaliados entre arquivos; encerramento normal e pausa segura descarregam as pendências. Manifestos alterados são materializados ao terminar a cópia, em STOP seguro e na recuperação; o diário protege cada cópia até a atualização dos manifestos. Retome uma execução interrompida antes de usar seus manifestos. Preserve a pasta `thor-backup` inteira, incluindo SQLite e diário. Veja [medição e compatibilidade](../docs/backup-checkpoint-io.md).

Opção do plano para checkpoint somente em parada/pausa segura:

```json
"options": {
  "algo": "sha256",
  "disable_abrupt_recovery": true
}
```

Na interface, a tela **Backup Preservacional** sempre oferece essa opção e a escolha feita ali prevalece no snapshot do job, sem editar o JSON original. Abrir o plano usa o campo como seleção inicial, mas é possível alterá-la antes de executar.

O padrão é `false`. Quando `true`, não são criados JSONs por operação nem SQLite de cache/progresso. O Worker pede uma parada cooperativa e aguarda o arquivo atual; só depois o checkpoint é confirmado. Retomar após queda/encerramento forçado é recusado: use reinício e confira o repositório. Não há limpeza automática do diário de execuções anteriores. A opção faz parte do plano congelado de cada job.

Scripts relacionados:

```bash
python scripts/backup_manifest_build.py --raiz "D:/Acervo/Documentos" --saida "D:/manifest-sha256.txt"
python scripts/backup_manifest_diff.py --origem "D:/manifest-sha256.txt" --destino "E:/Backup/thor-backup/manifests/documentos/manifest-sha256.txt"
python scripts/backup_verify.py --destino "E:/Backup" --progress
python scripts/backup_report.py --destino "E:/Backup" --backup "acervo_institucional"
```

| Script | Responsabilidade |
|---|---|
| `backup_manifest_build.py` | Gera manifesto com caminhos relativos, prefixo opcional, algoritmo configurável e opções de ocultos e links simbólicos. |
| `backup_manifest_diff.py` | Classifica diferenças como `new`, `changed`, `same` e `removed`. |
| `backup_verify.py` | Descobre os manifestos por origem, identifica seus algoritmos e verifica cada pasta correspondente. |
| `backup_report.py` | Lista checkpoints, relatórios e manifestos históricos. |

`backup_verify.py` verifica todos os manifestos encontrados por padrão. `--algo sha512`, por exemplo, filtra a verificação por algoritmo. Origens vazias também possuem manifesto e podem ser verificadas. Os relatórios são gravados em `thor-backup/relatorios/verificacao_<execucao>/`, sem acrescentar arquivos às pastas das origens.

Para registrar um evento PREMIS `FIXITY_CHECK` por manifesto:

```bash
python scripts/backup_verify.py --destino "E:/Backup" --premis-log "E:/Backup/thor-backup/logs/premis_events.jsonl" --progress
```

Relatório final:

- O arquivo `relatorios/<backup>_<execucao>_relatorio.txt` é gravado em UTF-8, com identificação do plano, execução, destino, algoritmo e indicação de retomada.
- Apresenta as origens e seus manifestos, contagens e seções para arquivos novos, alterados, iguais, ausentes na origem e falhas. Seções vazias exibem `Nenhum`.
- Cada item mostra caminho relativo, origem e destino quando disponíveis, hashes completos e detalhes da preservação de versões.
- O resumo final informa o total de arquivos relacionados, cópias conferidas, resultados por categoria e duração. Arquivos iguais não são apresentados como verificados novamente no destino.
- O TXT contém todas as listas; o log do Worker recebe apenas o resumo e o caminho do relatório completo. O checkpoint e o evento `BACKUP_COMPLETED` apontam para esse TXT.
- As contagens referem-se à execução atual, inclusive na retomada. O relatório final é emitido ao concluir o backup.

Exemplo ilustrativo do TXT (hashes abreviados; no relatório real são gravados integralmente):

```text
=== Backup preservacional ===
Backup    : acervo_institucional
Execução  : <execucao>
Plano     : D:/planos/backup.json
Destino   : E:/Backup
Algoritmo : sha256
Resultado : CONCLUÍDO
Retomada de checkpoint: não

-- Origens e manifestos --
Origem: documentos
  Pasta de origem: D:/Acervo/Documentos
  Pasta no destino: E:/Backup/documentos
  Manifesto: E:/Backup/thor-backup/manifests/documentos/manifest-sha256.txt
Origem: imagens
  Pasta de origem: D:/Acervo/Imagens
  Pasta no destino: E:/Backup/imagens
  Manifesto: E:/Backup/thor-backup/manifests/imagens/manifest-sha256.txt

-- Contagens da execução --
Total de arquivos no relatório: 4
Arquivos novos copiados: 1
Arquivos alterados copiados: 1
Cópias com hash conferido: 2
Arquivos iguais ao manifesto (sem nova cópia): 1
Arquivos ausentes na origem e preservados no destino: 1
Arquivos com falha: 0
Tempo total de execução: 12.34s

-- Arquivos novos copiados (1) --
documentos/contrato.pdf
  Origem: D:/Acervo/Documentos/contrato.pdf
  Destino: E:/Backup/documentos/contrato.pdf
  Hash registrado: a81f...

-- Arquivos alterados copiados (1) --
documentos/ata.pdf
  Origem: D:/Acervo/Documentos/ata.pdf
  Destino: E:/Backup/documentos/ata.pdf
  Hash anterior: b92e...
  Hash registrado: c73a...
  Detalhe: Versão anterior preservada em E:/Backup/thor-backup/versoes/<execucao>/documentos/ata.pdf

-- Arquivos iguais ao manifesto (1) --
imagens/fotografia.jpg
  Hash registrado: d64b...

-- Arquivos ausentes na origem e preservados no destino (1) --
documentos/antigo.pdf
  Hash anterior: e55c...
  Detalhe: Ausente na origem; preservado no backup e mantido no manifesto.

-- Arquivos com falha (0) --
Nenhum

-- Critérios de leitura --
Os caminhos dos arquivos são relativos à raiz do destino e incluem o nome da origem.
Novos e alterados: o hash da cópia foi conferido contra o hash da origem.
Iguais: o hash da origem e o conteúdo no destino foram conferidos contra o manifesto.
Ausentes na origem: os arquivos e seus registros no manifesto foram mantidos no destino.
As contagens descrevem a execução lógica, incluindo cópias confirmadas antes da pausa e recuperadas pelo diário.

=== Resumo final do backup ===
Total de arquivos no relatório: 4
Arquivos novos copiados: 1
Arquivos alterados copiados: 1
Cópias com hash conferido: 2
Arquivos iguais ao manifesto (sem nova cópia): 1
Arquivos ausentes na origem e preservados no destino: 1
Arquivos com falha: 0
Tempo total de execução: 12.34s
Relatório completo: E:/Backup/thor-backup/relatorios/acervo_institucional_<execucao>_relatorio.txt
```

Parada e retomada:

- Crie `thor-backup/checkpoints/STOP` no destino.
- Após processar um arquivo, inclusive um arquivo igual, a rotina consulta o marcador, salva manifestos e checkpoint, registra PREMIS e encerra como `PAUSED`.
- O marcador também é consultado entre arquivos durante a geração dos manifestos. A pausa retorna código 75, sem registrar conclusão.
- Na CLI, remova o marcador antes de usar `--resume`. No aplicativo, somente o **Controle do Worker** pausa, para, retoma e reinicia jobs; a tela de backup apenas valida, enfileira e consulta histórico.
- Retomar mantém o ID da execução, relatórios e cópias confirmadas; hashes de origens inalteradas são reutilizados. Reiniciar (`--restart`) cria outra execução incremental e recalcula os hashes, preservando os dados existentes.
- O plano é fixado por job ao enfileirar. A trava `checkpoints/repository.lock` impede operações simultâneas no repositório. Pausar suspende a árvore de processos; Parar encerra a árvore e preserva os checkpoints.
- `backup_verify.py` aceita `--resume` e `--restart`. Seu checkpoint `verify-<job>.state.json` conserva a pasta de relatórios e coordena os checkpoints de fixidez por origem. Divergências concluem o job com aviso; erros operacionais deixam o job com erro.

Eventos registrados por `backup_plan.py`:

```text
BACKUP_STARTED
BACKUP_INCREMENTAL
BACKUP_PAUSED
BACKUP_RESUMED
BACKUP_COMPLETED
BACKUP_FAILED
```

`BACKUP_INCREMENTAL` é registrado quando existem entradas nos manifestos anteriores. Na execução direta, o log padrão é `thor-backup/logs/premis_events.jsonl`; `--premis-log` permite alterar o caminho. Pela interface, o Worker fornece o log configurado na aplicação tanto para o backup quanto para a verificação. `backup_verify.py` registra `FIXITY_CHECK` somente quando recebe `--premis-log`.

Regras de preservação:

- Cada cópia nova ou alterada tem o hash conferido contra o manifesto gerado da origem.
- A versão anterior de um arquivo alterado é copiada e conferida em `thor-backup/versoes/<execucao>/<origem>/` antes da publicação por renomeação, preservando o caminho relativo.
- Arquivos removidos da origem continuam no destino e no respectivo manifesto.
- Arquivos iguais também têm o conteúdo conferido no destino. Arquivos ausentes ou corrompidos são recompostos; conteúdo divergente é preservado em `thor-backup/quarentena/`.
- Manifestos são gravados em arquivo temporário e substituídos após a escrita. Cada execução concluída guarda uma cópia por origem em `historico/<execucao>/`.
- Nomes de origem são normalizados; colisões após normalização, inclusive diferenças apenas de maiúsculas e minúsculas, são recusadas. `thor-backup` é reservado.
- Origem e destino não podem estar contidos um no outro.
- Destinos da estrutura anterior são recusados sem conversão automática. Use um novo destino e mantenha os arquivos existentes preservados.
- Os manifestos do destino são a fonte de verdade do incremental; o manifesto completo de origem e, no modo protegido, o cache SQLite permitem reutilizar hashes na retomada.
- Com `--progress`, a geração dos manifestos de origem e a aplicação incremental registram progresso em marcos de 5%.

Testes:

```powershell
python -B tests/run_backup_tests_html.py
```

O comando executa os testes de scripts e de interface com widgets simulados e grava `tests/reports/backup_tests_report.html`.

## `duplicate_finder.py`

Ferramenta multifunção para inventariar arquivos, detectar duplicatas, gerar planilha de decisão, gerar scripts de tratamento e dashboards.

### 1. Inventariar arquivos

```bash
python scripts/duplicate_finder.py \
  --raiz "D:/acervo" \
  --inventario "D:/relatorios/inventario.csv" \
  --mostrar-progresso
```

Gera CSV com hash SHA-256, tamanho e metadados.

### 2. Detectar duplicatas

```bash
python scripts/duplicate_finder.py \
  --inventario "D:/relatorios/inventario.csv" \
  --duplicatas "D:/relatorios/duplicatas.csv"
```

Gera CSV com grupos de duplicatas.

### 3. Gerar modelo de decisões

```bash
python scripts/duplicate_finder.py \
  --from-duplicatas "D:/relatorios/duplicatas.csv" \
  --decisoes "D:/relatorios/decisoes.csv"
```

Gera CSV para revisão humana. Use esse arquivo para indicar o que manter e o que tratar.

### 4. Gerar script de tratamento

Mover para quarentena no Windows:

```bash
python scripts/duplicate_finder.py \
  --decisoes "D:/relatorios/decisoes.csv" \
  --gerar-script-remocao "D:/relatorios/tratar.cmd" \
  --sistema windows \
  --acao quarentena \
  --prefixo-quarentena "QUARENTENA_DUP"
```

Mover para quarentena no Linux/macOS:

```bash
python scripts/duplicate_finder.py \
  --decisoes "D:/relatorios/decisoes.csv" \
  --gerar-script-remocao "D:/relatorios/tratar.sh" \
  --sistema linux \
  --acao quarentena \
  --prefixo-quarentena "QUARENTENA_DUP"
```

Gerar script de remoção definitiva:

```bash
python scripts/duplicate_finder.py \
  --decisoes "D:/relatorios/decisoes.csv" \
  --gerar-script-remocao "D:/relatorios/remover.cmd" \
  --sistema windows \
  --acao remover
```

### 5. Gerar dashboards

Dashboard de potencial de recuperação:

```bash
python scripts/duplicate_finder.py \
  --inventario "D:/relatorios/inventario.csv" \
  --duplicatas "D:/relatorios/duplicatas.csv" \
  --dashboard-duplicatas-csv "D:/relatorios/dashboard_duplicatas.csv" \
  --dashboard-duplicatas-xlsx "D:/relatorios/dashboard_duplicatas.xlsx"
```

Dashboard de recuperação planejada:

```bash
python scripts/duplicate_finder.py \
  --inventario "D:/relatorios/inventario.csv" \
  --decisoes "D:/relatorios/decisoes.csv" \
  --dashboard-decisoes-csv "D:/relatorios/dashboard_decisoes.csv" \
  --dashboard-decisoes-xlsx "D:/relatorios/dashboard_decisoes.xlsx"
```

Parâmetros principais:

| Parâmetro | Descrição |
|---|---|
| `--raiz` | Pasta a inventariar. |
| `--inventario` | CSV de inventário. |
| `--duplicatas` | CSV de duplicatas. |
| `--from-duplicatas` | CSV de duplicatas usado para gerar decisões. |
| `--decisoes` | CSV de decisões. |
| `--gerar-script-remocao` | Caminho do script `.sh` ou `.cmd` a gerar. |
| `--sistema` | `linux` ou `windows`. |
| `--acao` | `quarentena` ou `remover`. |
| `--prefixo-quarentena` | Prefixo da pasta de quarentena. |
| `--script-log-nome` | Nome do log gerado pelo script de tratamento. |
| `--mostrar-progresso` | Mostra progresso no inventário em marcos de 5%, com quantidade restante e resumo final. |
| `--dashboard-duplicatas-csv` | CSV de dashboard de duplicatas. |
| `--dashboard-duplicatas-xlsx` | XLSX de dashboard de duplicatas. |
| `--dashboard-decisoes-csv` | CSV de dashboard de decisões. |
| `--dashboard-decisoes-xlsx` | XLSX de dashboard de decisões. |

Aviso:

- Revise `decisoes.csv` antes de executar qualquer script de tratamento.
- Prefira `quarentena` antes de usar `remover`.

---

## `delete_duplicates_by_manifest.py`

Apaga arquivos de uma pasta de possíveis duplicatas quando o hash SHA-256 já existe no manifesto gerado a partir de uma pasta origem.

Fluxo:

1. Gera `manifest-sha256.txt` da pasta origem.
2. Percorre a pasta de possíveis duplicatas.
3. Apaga arquivos cujo SHA-256 aparece no manifesto.
4. Gera `relatorio_exclusao_duplicatas.csv` com arquivos apagados e espaço recuperado.

Uso básico:

```bash
python scripts/delete_duplicates_by_manifest.py \
  --origem "D:/acervo/originais" \
  --duplicatas "D:/acervo/possiveis_duplicatas"
```

Uso com pastas de saída:

```bash
python scripts/delete_duplicates_by_manifest.py \
  --origem "D:/acervo/originais" \
  --duplicatas "D:/acervo/possiveis_duplicatas" \
  --manifesto "D:/relatorios/manifesto_origem" \
  --relatorio "D:/relatorios/exclusao_duplicatas" \
  --progress
```

Saídas:

```text
D:/relatorios/manifesto_origem/manifest-sha256.txt
D:/relatorios/exclusao_duplicatas/relatorio_exclusao_duplicatas.csv
```

Parâmetros:

| Parâmetro | Descrição |
|---|---|
| `--origem` | Pasta usada como referência. Obrigatório. |
| `--duplicatas` | Pasta a percorrer e limpar. Obrigatório. |
| `--manifesto` | Pasta onde será gravado `manifest-sha256.txt`. |
| `--relatorio` | Pasta onde será gravado `relatorio_exclusao_duplicatas.csv`. |
| `--progress` | Mostra progresso em marcos de 5%, com quantidade restante e resumo final. |

Proteções:

- Origem e duplicatas não podem ser iguais.
- Origem e duplicatas não podem ser pastas sobrepostas.
- O manifesto e o relatório não são varridos como candidatos de exclusão.

---

## `premis_converter.py`

Converte registros PREMIS entre XML, CSV e JSON e pode validar XML contra XSD.

Uso para validar XML:

```bash
python scripts/premis_converter.py --in "D:/premis/premis.xml" --validate
```

Converter XML para CSV:

```bash
python scripts/premis_converter.py \
  --in "D:/premis/premis.xml" \
  --out "D:/premis/premis.csv" \
  --validate \
  --schema "schemas/premis-v3-0.xsd"
```

Converter CSV para XML:

```bash
python scripts/premis_converter.py \
  --in "D:/premis/premis.csv" \
  --out "D:/premis/premis.xml" \
  --schema "schemas/premis-v3-0.xsd"
```

Converter JSON para XML:

```bash
python scripts/premis_converter.py \
  --in "D:/premis/premis.json" \
  --out "D:/premis/premis.xml" \
  --validate
```

Gerar exemplos:

```bash
python scripts/premis_converter.py --example
```

Parâmetros:

| Parâmetro | Descrição |
|---|---|
| `--in` | Arquivo de entrada `.xml`, `.csv` ou `.json`. |
| `--out` | Arquivo de saída `.xml`, `.csv` ou `.json`. |
| `--validate` | Valida XML de entrada ou saída. |
| `--schema` | Caminho alternativo para `premis-v3-0.xsd`. |
| `--example` | Gera exemplos em `./examples`. |

Observação para Windows:

- Se `--help` falhar por encoding do console, execute em um terminal UTF-8 ou use `chcp 65001` antes do comando.

---

## `premis_log.py`

Acrescenta um evento PREMIS simples em um arquivo JSONL.

Uso básico:

```bash
python scripts/premis_log.py \
  --arquivo-log "logs/premis_events.jsonl" \
  --tipo "fixity check" \
  --obj-id "D:/acervo/manifest-sha256.txt"
```

Uso completo:

```bash
python scripts/premis_log.py \
  --arquivo-log "logs/premis_events.jsonl" \
  --tipo "replication" \
  --obj-id "D:/acervo" \
  --detalhe "Cópia para E:/backup validada com manifesto" \
  --resultado "success" \
  --agente "Thor Arquivista"
```

Parâmetros:

| Parâmetro | Descrição |
|---|---|
| `--arquivo-log` | Arquivo JSONL de eventos PREMIS. Obrigatório. |
| `--tipo` | Tipo do evento. Obrigatório. |
| `--obj-id` | Identificador do objeto. Obrigatório. |
| `--detalhe` | Detalhe textual do evento. |
| `--resultado` | Resultado do evento. Padrão: `success`. |
| `--agente` | Nome do agente. Padrão: `Sistema de Preservação`. |

Exemplo de linha JSONL:

```json
{"eventIdentifier":"local-...","eventType":"fixity check","eventDateTime":"...Z","eventDetail":"","eventOutcome":"success","linkingObjectIdentifier":"D:/acervo","linkingAgentName":"Thor Arquivista"}
```

---

## Módulo de apoio: `pd_common.py`

`pd_common.py` não é uma ferramenta de uso direto. Ele concentra funções compartilhadas por outros scripts, como:

- cálculo SHA-256;
- cópia segura;
- iteração de arquivos;
- leitura de configuração YAML/JSON;
- suporte opcional a `tqdm`.

Não execute este arquivo como uma tarefa de preservação.

---

## Utilitário de raiz: `gerador_bat.py`

`gerador_bat.py` fica na raiz do projeto, não na pasta `scripts/`, porque gera arquivos de inicialização ao lado de `app.py`.

Uso padrão:

```powershell
python gerador_bat.py
```

Arquivos gerados:

| Arquivo | Finalidade |
|---|---|
| `executar_thor_arquivista.bat` | Inicia a aplicação no Windows. |
| `Thor Arquivista.lnk` | Atalho do Windows com o ícone `icons/favicon.ico`. |

O `.bat` usa `.venv\Scripts\python.exe` quando existir e recorre ao `python` do sistema quando o ambiente virtual local não estiver presente.

Opções:

| Parâmetro | Descrição |
|---|---|
| `--bat` | Nome do arquivo `.bat` gerado. |
| `--atalho` | Nome do atalho `.lnk` gerado. |
| `--sem-atalho` | Gera apenas o `.bat`, sem criar o atalho com ícone. |

---

## Boas Práticas

- Use `sha256` como algoritmo padrão para preservação.
- Sempre coloque caminhos com espaços entre aspas.
- Faça testes em cópias antes de executar comandos que movem ou apagam arquivos.
- Guarde manifestos e relatórios junto com a documentação da operação.
- Para lotes grandes, use `--progress` ou `--mostrar-progresso`; a saída é limitada a marcos de 5%.
- Em Windows, se um comando exibir caracteres incorretos, tente `chcp 65001`.

---

## Licença

Este projeto é licenciado sob a GNU Affero General Public License v3.0 (AGPLv3).

© 2025 Carlos Eduardo Carvalho Amand.


## `inventory_acervos.py`

Inventario persistente SQLite, com coleta SHA-256 completa/incremental/verificacao, publicacao atomica por raiz, checkpoint recuperavel e consultas/exportacoes offline. Nao altera os originais. Banco e saidas devem permanecer locais e fora das raizes.

**SSD e checkpoints:** A proteção persiste observações e contadores em lotes no banco local. Desabilitá-la usa RAM para o progresso, mantendo as gravações e transações da publicação definitiva. Veja [possível desgaste e critérios para desabilitar a proteção](../README.md#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

```powershell
python scripts/inventory_acervos.py criar --banco "D:/Thor/acervo.sqlite3" --nome "Acervo"
python scripts/inventory_acervos.py adicionar-raiz --banco "D:/Thor/acervo.sqlite3" --storage "STORAGE-01" --raiz "B:/Digitalizacao"
python scripts/inventory_acervos.py executar --banco "D:/Thor/acervo.sqlite3" --todas-raizes --modo completo --mostrar-progresso
python scripts/inventory_acervos.py resumo --banco "D:/Thor/acervo.sqlite3"
```

Subcomandos: criar, adicionar-raiz, remapear-raiz, listar-raizes, executar, retomar, descartar, resumo, consultar, historico, erros, exportar e copiar. UUID de operacao e idempotente; varredura nova requer UUID novo. Retomar inicia nova passagem e revalida staging; descartar exige confirmacao e nao altera originais.

Saidas: 0 sucesso, 2 publicado com erros, 1 falha fatal/parametros, 130 cancelamento. `--sobrescrever` confirma saidas existentes. CSV legado exige uma raiz; parcial exige `--aceitar-parcial`. Veja [opcoes, esquema SQL, exemplos Linux/Windows e limitacoes](../docs/inventario/README.md).

### Inventário sem checkpoints periódicos

`inventory_acervos.py executar --disable-abrupt-recovery` usa staging em RAM, preservando WAL/FULL e a publicação transacional da base principal. Após parada ou queda, crie uma nova operação; `retomar` não reaproveita progresso desse modo (retorno 1). Consulte [detalhes e consumo de memória](../docs/inventario/README.md#opção-sem-proteção-contra-interrupção-abrupta).
