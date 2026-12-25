# Thor Arquivista - Caixa de Ferramentas de Preservação Digital

Aplicativo desktop em Python para executar tarefas comuns de preservação digital: manifestos BagIt, comparação de manifestos por hash, verificação de fixidez, geração de pacote BagIt, cópia validada, backup preservacional com manifestos por origem, análise/tratamento de duplicatas, exclusão de duplicatas por manifesto e conversão PREMIS.

O aplicativo usa Tkinter com `ttkbootstrap`, executa tarefas em fila local e grava o estado em arquivos JSON na própria pasta do projeto. A janela principal abre centralizada no monitor ativo.

![Tela inicial do Thor Arquivista](docs/images/app-home.png)

---

## Índice

- [Instalação Rápida](#instalação-rápida)
- [Estrutura Essencial](#estrutura-essencial)
- [Como a Fila Funciona](#como-a-fila-funciona)
- [Proteção contra interrupção abrupta e desgaste de SSDs](#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds)
- [Manual da Interface](#manual-da-interface)
- [Tarefas > Gerar Manifesto (Hash)](#tarefas--gerar-manifesto-hash)
- [Tarefas > Comparar manifestos](#tarefas--comparar-manifestos)
- [Tarefas > Verificar Fixidez](#tarefas--verificar-fixidez)
- [Tarefas > Gerar Pacote BagIt](#tarefas--gerar-pacote-bagit)
- [Tarefas > Validar Pacote BagIt](#tarefas--validar-pacote-bagit)
- [Tarefas > Copiar](#tarefas--copiar)
- [Tarefas > Inventário de Acervos Digitais](#tarefas--inventário-de-acervos-digitais)
- [Tarefas > Backup Preservacional](#tarefas--backup-preservacional)
- [Tarefas > Editar Plano de Backup](#tarefas--editar-plano-de-backup)
- [Tarefas > Duplicatas > Análise de Duplicatas](#tarefas--duplicatas--análise-de-duplicatas)
- [Tarefas > Duplicatas > Tratamento de Duplicatas](#tarefas--duplicatas--tratamento-de-duplicatas)
- [Tarefas > Duplicatas > Excluir Duplicatas por Manifesto](#tarefas--duplicatas--excluir-duplicatas-por-manifesto)
- [Tarefas > Conversor Premis](#tarefas--conversor-premis)
- [Visualização > Eventos PREMIS](#visualização--eventos-premis)
- [Visualização > Controle do Worker](#visualização--controle-do-worker)
- [Scripts Disponíveis Pela Interface](#scripts-disponíveis-pela-interface)
- [Gerador de BAT para Windows](#gerador-de-bat-para-windows)
- [Testes](#testes)
- [Configuração](#configuração)
- [Boas Práticas](#boas-práticas)
- [Solução de Problemas](#solução-de-problemas)
- [Licença](#licença)

---

## Instalação Rápida

### 1. Baixar o projeto

Com Git:

```bash
git clone https://github.com/cadutd/ThorArquivista.git
cd ThorArquivista/thor_arquivista_caixa_de_ferramentas
```

Sem Git: baixe o ZIP do repositório no GitHub, extraia o arquivo e abra a pasta `thor_arquivista_caixa_de_ferramentas` no terminal.

### 2. Criar o ambiente Python

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Linux/macOS:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Rodar a aplicação

```bash
python app.py
```

Na primeira execução, o aplicativo usa ou cria os arquivos locais de configuração e fila, como `preservacao_app.json`, `jobs_db.json` e `logs/premis_events.jsonl`.

### 4. Gerar execução por BAT no Windows

Para criar um arquivo `.bat` de inicialização na raiz do projeto:

```powershell
python gerador_bat.py
```

O comando gera:

- `executar_thor_arquivista.bat`: executa `app.py`, usando `.venv\Scripts\python.exe` quando o ambiente virtual existir, ou `python` do sistema como fallback.
- `Thor Arquivista.lnk`: atalho do Windows apontando para o `.bat` e usando o ícone `icons/favicon.ico`.

Arquivos `.bat` não armazenam ícone próprio no Windows; por isso o ícone é aplicado ao atalho `.lnk`.

---

## Estrutura Essencial

```text
app.py                         # entrada da aplicação
gerador_bat.py                 # gera o .bat e o atalho .lnk para Windows
preservacao_app.json           # configuração local
jobs_db.json                   # fila local de jobs e logs
logs/premis_events.jsonl       # eventos PREMIS gerados pelas tarefas
icons/favicon.ico              # ícone usado pelo atalho gerado
core/
  config.py                    # leitura/gravação da configuração
  jobstore.py                  # fila persistente em JSON
  worker.py                    # executor assíncrono de jobs
  scripts_map.py               # mapeia job_type para scripts
ui/
  main_window.py               # janela principal e menus
  panels/                      # painéis da interface gráfica
scripts/                       # scripts usados pela interface e pela CLI
tests/                         # testes automatizados e relatório HTML
```

---


## Como a Fila Funciona

Os painéis não executam tarefas pesadas diretamente. Eles criam um job em `jobs_db.json`. O `Worker` lê os jobs pendentes e executa o script correspondente em `scripts/`.

Estados usados:

```text
pending | running | done | error | canceled
```

Use o painel **Visualização > Controle do Worker** para acompanhar, pausar, retomar, reenfileirar ou limpar jobs. A lista abre com o filtro **todos** por padrão.

Para reduzir travamentos em execuções longas, o Worker agrupa linhas de log antes de gravar em `jobs_db.json`, usa escrita atômica com arquivos temporários únicos e limita o histórico mantido por job. A janela de logs atualiza incrementalmente, em vez de reconstruir todo o conteúdo a cada atualização.

---

## Proteção contra interrupção abrupta e desgaste de SSDs

Com a proteção habilitada, o Thor grava checkpoints para recuperar progresso após uma queda. Essas gravações adicionais podem contribuir para acelerar o desgaste da memória flash do SSD que as recebe. O efeito depende dos bytes efetivamente escritos, da frequência das execuções, da amplificação de escrita e da resistência do dispositivo; ter a proteção habilitada não significa que o SSD será danificado ou terá redução perceptível de vida útil. A resistência costuma ser especificada em TBW (terabytes escritos). [Referências: guia de memória flash da Kingston](https://media.kingston.com/pdfs/MKF-283.3-Flash-Memory-Guide_US.pdf) e [FAQ de SSDs da Kingston](https://www.kingston.com/en/ssd/ssd-faq).

A quantidade de arquivos, commits ou chamadas `fsync` não permite calcular diretamente desgaste ou vida útil. As sincronizações confirmam a persistência das gravações; no SQLite em WAL com `synchronous=FULL`, há sincronização adicional a cada commit. [Documentação do SQLite](https://www.sqlite.org/pragma.html#pragma_synchronous).

Considere o disco onde os **checkpoints** ficam: ele pode ser diferente da origem e do destino dos dados. Os registros por arquivo e os lotes descritos abaixo são operações lógicas do Thor, não contagens de gravações físicas da NAND. As otimizações em lotes reduzem operações de persistência, mas não garantem uma redução proporcional do desgaste.

| Função | Gravações de recuperação com proteção habilitada |
|---|---|
| Gerar Manifesto | Cache SQLite junto ao manifesto de saída. |
| Verificar Fixidez | Resultados SQLite junto ao relatório. |
| Gerar Pacote BagIt | Checkpoint SQLite de construção ao lado do pacote. |
| Validar Pacote BagIt | Resultados SQLite junto ao relatório externo ao pacote. |
| Copiar | Checkpoint e registro de temporários em `<destino>.thor-copy/`, por destino. |
| Inventário de Acervos Digitais | Observações intermediárias e contadores persistidos no banco local, por lotes. |
| Backup Preservacional | Diário JSON por operação, bancos de cache/progresso e manifesto completo de origem no repositório de backup. |

Marcar **Desabilitar proteção contra interrupção abrupta** reduz essas gravações de recuperação, com as diferenças descritas em cada função. Manifestos, relatórios, dados copiados, logs e a base definitiva do inventário continuam sendo gravados conforme a operação. No inventário, o progresso passa a ocupar RAM e a publicação definitiva mantém WAL/FULL. No backup, pausa/parada segura ainda gera checkpoint; nas demais funções, depois de parada ou queda é necessário reiniciar ou criar nova operação.

A proteção permanece habilitada por padrão. Antes de desabilitá-la, considere o custo de refazer a operação e a necessidade de recuperação. Para avaliar impacto real, acompanhe bytes escritos e indicadores de desgaste por SMART ou pela ferramenta do fabricante ao longo de execuções representativas. O projeto não mediu desgaste físico nem estabeleceu uma porcentagem de redução de vida útil por execução.

## Manual da Interface

Os painéis disponíveis ficam nos menus **Tarefas** e **Visualização**.

### Tarefas > Gerar Manifesto (Hash)

Script usado: `scripts/hash_files.py`

**SSD e checkpoints:** A proteção grava o cache SQLite junto ao manifesto. Desabilitá-la evita gravar esse cache por arquivo, mantendo o manifesto final. As gravações adicionais podem aumentar o desgaste de SSDs; consulte [impacto, limites e escolha da proteção](#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

![Painel Gerar Manifesto](docs/images/panel-hash-manifest.png)

Gera um manifesto BagIt no formato:

```text
<hash>  <caminho/relativo>
```

Campos principais:

- **Pasta raiz**: pasta que será varrida.
- **Arquivo de saída**: caminho do manifesto, por exemplo `manifest-sha256.txt`.
- **Algoritmo**: normalmente `sha256`.
- **Ignorar ocultos**: ignora arquivos e pastas iniciados por ponto. A opção abre desmarcada por padrão.
- **Mostrar progresso**: registra andamento no log do job em marcos de 5%, com quantidade processada e restante.
- **Desabilitar proteção contra interrupção abrupta**: abre desmarcada. Quando marcada, calcula os hashes sem gravar checkpoint SQLite por arquivo. A escolha fica registrada no job.

Exemplo por linha de comando:

```bash
python scripts/hash_files.py --raiz "D:/acervo" --saida "D:/acervo/manifest-sha256.txt" --algo sha256 --ignore-hidden --progress
```

A tela Gerar Manifesto apenas configura e enfileira novas gerações. Os botões do topo de **Visualização > Controle do Worker** controlam o Worker e sua fila: Pausar suspende a execução, Retomar continua o processo pausado e Parar encerra o processamento. Reiniciar reenfileira os jobs recuperáveis e recalcula os arquivos. Não há controles individuais no rodapé; retomadas por checkpoint estão disponíveis selecionando um job **Pausado** e clicando em **Retomar** no topo do Controle do Worker, ou pela CLI com `--resume`.

Por padrão, o checkpoint `<saida>.checkpoint.sqlite3` guarda os hashes concluídos. Ao retomar,
arquivos novos ou alterados são calculados novamente e arquivos removidos deixam
de integrar o manifesto. O arquivo em processamento no momento da parada pode
precisar ser recalculado. Na linha de comando, use os mesmos argumentos com
`--resume` para retomar ou `--restart` para começar novamente.

O manifesto só substitui a saída anterior após a conclusão sem erros. O próprio
manifesto e os auxiliares `.partial`, `.checkpoint.sqlite3` e `.lock` não entram
na varredura. Mantenha os auxiliares ao lado da saída para permitir a retomada.

Com a proteção desabilitada, o checkpoint anterior não é consultado nem alterado. Pausar e retomar o mesmo processo continua funcionando; depois de Parar, cancelar, fechar o processo ou ocorrer uma queda, use **Reiniciar** para recalcular todos os hashes. A saída anterior só é substituída quando o novo manifesto está completo, e a trava continua impedindo gerações simultâneas.

Na CLI, use `--disable-abrupt-recovery`. Combiná-lo com `--resume` é recusado; use `--restart` nesse modo. A opção não altera as configurações de proteção das outras funções.

### Tarefas > Comparar manifestos

Script usado: `scripts/compare_manifests.py`.

Selecione **Manifesto A** e **Manifesto B** e clique em **Executar**. A execução ocorre pelo Worker e gera um relatório TXT, que pode ser aberto pelo botão **Ver relatório**. O popup é centralizado. O campo **Relatório (.txt)** permite escolher o destino; se omitido, usa `<nome-de-B>.comparacao-manifestos.txt` na pasta do manifesto B.

A existência é comparada pelo **hash do conteúdo**: um conteúdo renomeado ou movido continua presente; o mesmo caminho com hash diferente é considerado outro conteúdo. Os arquivos originais não são acessados e seus hashes não são recalculados. Os dois manifestos devem ter sido gerados com o mesmo algoritmo. Algoritmos conhecidos pelo nome do TXT ou declarados no JSON e comprimentos incompatíveis são recusados; quando o nome do TXT não informa o algoritmo, é responsabilidade do operador confirmar essa compatibilidade.

São aceitos TXT UTF-8 no formato `<hash>  <caminho>` (manifestos BagIt, saída de Gerar Manifesto, prefixo GNU binário, tabulações, comentários e BOM) e o manifesto completo de origem JSON versão 1 do backup. A comparação é baseada nos valores registrados, sem verificar a integridade dos arquivos originais nem validar o checksum externo de um manifesto JSON.

O relatório contém sempre:

- Total de arquivos distintos em A e em B.
- Total de arquivos de B cujo hash não aparece em A e total de arquivos de A cujo hash não aparece em B.
- Total de duplicatas encontradas em A e em B.
- Listagem completa dos arquivos de B cujo conteúdo não existe em A.

**Gerar listagem de duplicatas do manifesto A** e **Gerar listagem de duplicatas do manifesto B** são opções independentes, **desmarcadas por padrão**. As contagens de duplicatas são calculadas mesmo sem as listas. Um grupo de N caminhos distintos com o mesmo hash tem **N−1 duplicatas adicionais**; o relatório também informa quantos grupos e quantos arquivos participam desses grupos. Ao habilitar uma lista, todos os caminhos dos grupos são exibidos, sem presumir qual é o original.

A existência de conteúdo não exige o mesmo número de cópias: se A tem três caminhos com um hash e B tem um, esse hash existe nos dois; as duplicatas são contabilizadas separadamente em cada manifesto. Linhas idênticas do mesmo caminho/hash não contam como novos arquivos e são informadas como repetidas; hashes conflitantes no mesmo caminho geram erro. Caminhos são normalizados para `/`, preservando distinção de maiúsculas/minúsculas. Manifestos vazios são aceitos.

Diferenças encontradas são um resultado normal, com retorno 0. Erros de leitura, algoritmo ou publicação retornam 2; interrupção retorna 130. Uma trava impede publicação concorrente, e o relatório anterior só é substituído após gravação completa. Entradas e auxiliares coincidentes são recusados para não sobrescrever os manifestos. Não há checkpoint por arquivo; depois de encerrar uma execução, use Reiniciar para refazer a comparação.

### Tarefas > Verificar Fixidez

Script usado: `scripts/verify_fixity.py`

**SSD e checkpoints:** A proteção grava resultados SQLite junto ao relatório. Desabilitá-la evita esses checkpoints, mantendo a verificação e o relatório final. As gravações adicionais podem aumentar o desgaste de SSDs; consulte [impacto, limites e escolha da proteção](#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

![Painel Verificar Fixidez](docs/images/panel-verify-fixity.png)

Compara os arquivos de uma pasta com um manifesto BagIt.

Campos principais:

- **Pasta raiz**: pasta onde estão os arquivos a verificar.
- **Manifesto**: arquivo `manifest-<algo>.txt`.
- **Reportar extras**: mantido por compatibilidade; o relatório final sempre lista arquivos que existem na pasta, mas não aparecem no manifesto.
- **Desabilitar proteção contra interrupção abrupta**: desmarcada por padrão. Quando marcada, verifica todos os arquivos sem criar ou atualizar o checkpoint SQLite.
- **Mostrar progresso**: registra andamento no log em marcos de 5%, com quantidade verificada e restante.
- **Itens por lista no log**: limita quantos caminhos aparecem em cada lista no log do Worker; use `0` para listar tudo.
- **Relatório completo**: caminho opcional para gravar o TXT completo. Se ficar vazio, usa `<nome-do-manifesto>.fixity-report.txt` ao lado do manifesto (sem a extensão `.txt` do manifesto no nome base).

A tela Verificar Fixidez apenas configura e enfileira a verificação. Use os controles globais do topo de **Controle do Worker** para pausar, retomar o processo pausado, parar ou reiniciar. Reiniciar verifica os arquivos novamente. Para reutilizar checkpoint de uma execução parada, use `--resume` na CLI.

Por padrão, o checkpoint `<relatório>.checkpoint.sqlite3` é salvo por arquivo. Ao retomar,
arquivos alterados são verificados novamente; ausências e erros de leitura nunca
são reaproveitados. A busca de extras é refeita. Alterar o manifesto, a raiz ou o
algoritmo invalida os resultados anteriores. Um arquivo interrompido antes de
concluir pode precisar ser lido novamente.

O relatório só substitui o anterior após estar completamente gravado. A saída,
seu checkpoint, arquivos temporários e auxiliares do manifesto não são tratados
como extras. Execuções simultâneas para o mesmo relatório são bloqueadas.

Com a proteção desabilitada, resultados anteriores não são reutilizados e o banco existente é preservado. Pausar e retomar o mesmo processo continua funcionando; após Parar, cancelar ou ocorrer uma queda, use **Reiniciar** para verificar tudo novamente. A trava e a publicação final do relatório completo continuam ativas. Na CLI, use `--disable-abrupt-recovery`; combiná-lo com `--resume` retorna erro operacional (`2`).

Relatório final:

- total de entradas no manifesto;
- quantidade de arquivos verificados íntegros;
- quantidade de arquivos corrompidos, com hash diferente do manifesto;
- quantidade de erros de acesso ou leitura, separada dos corrompidos;
- quantidade e lista de arquivos presentes no manifesto e ausentes na pasta analisada;
- quantidade e lista de arquivos presentes na pasta analisada e ausentes no manifesto;
- tempo total de verificação e média por arquivo.

No Windows, a verificação usa caminhos estendidos para acessar caminhos completos longos, inclusive em compartilhamentos de rede UNC. Informe a pasta normalmente, como `\\servidor\compartilhamento\acervo`; a conversão é automática nas operações de leitura e enumeração.

Falhas transitórias de leitura ou rede têm até três tentativas, com intervalos de 0,25 e 0,5 segundo. Cada nova tentativa recalcula o hash desde o início. Arquivos só recebem `MISSING` após o sistema informar ausência e a raiz continuar acessível; falhas de permissão, caminhos inválidos e erros de rede identificados ficam como `ERROR`. O detalhe registra o erro original, o caminho completo e seu comprimento.

Se a busca por extras falhar após as tentativas aplicáveis, o relatório indica **Busca de extras: incompleta**. Nesse caso, a contagem de extras não é conclusiva e a execução retorna código `1`.

As contagens e seções são exibidas mesmo quando o valor é `0`; listas vazias aparecem como `Nenhum`.

Para evitar travamentos e excesso de escrita em disco, listas grandes são compactadas no log do Worker. A execução grava um relatório TXT completo e informa o caminho no log. Esse TXT inclui uma seção estruturada em TSV, com `status`, `path`, `expected_hash`, `actual_hash` e `detail`, mantida por compatibilidade com o script legado de reposição por relatório de fixidez, retirado da interface.

Quando a execução encontra divergências de fixidez, o Worker registra **Concluído com divergências de fixidez** em vez de tratar o caso como falha operacional do script.

Exemplo por linha de comando:

```bash
python scripts/verify_fixity.py --raiz "D:/acervo" --manifesto "D:/acervo/manifest-sha256.txt" --report-extras --progress
```

Exemplo de log compacto no Worker:

```text
[INFO] Arquivos a verificar: 30860 (algo=sha256)
[INFO] Iniciando verificação de arquivos...
[INFO] Progresso 5%: verificados 1543/30860; faltam 29317
[INFO] Progresso 100%: verificados 30860/30860; faltam 0
[INFO] Verificação finalizada: 30860 arquivo(s) verificado(s) em 2364.43s; média 0.0766s/arquivo
[INFO] Procurando arquivos extras em disco...
[stdout] (relatório final)
=== Verificação de fixidez ===
Total no manifesto: 30860
Arquivos verificados íntegros: 28363
Arquivos verificados corrompidos: 0
Erros de acesso ou leitura: 0
Arquivos no manifesto ausentes na pasta analisada: 2497
Arquivos na pasta analisada ausentes no manifesto: 0
Busca de extras: concluída
...
Relatório completo: D:\acervo\manifest-sha256.fixity-report.txt
[WARN] Concluído com divergências de fixidez
```

Exemplo da seção estruturada gravada no relatório TXT:

```text
=== Dados estruturados para backup incremental ===
# Formato: TSV
# Registros OK são omitidos para reduzir o tamanho do relatório.
# Colunas: status	path	expected_hash	actual_hash	detail
status	path	expected_hash	actual_hash	detail
MISSING	data/foto.jpg	3a6eb079...		Arquivo listado no manifesto ausente na pasta analisada
CORRUPT	data/video.mp4	2cf24dba...	b94d27b9...	Hash gerado diferente do hash no manifesto
ERROR	data/restrito.tif	3a6eb079...		Erro de acesso; caminho completo e comprimento registrados no detalhe
EXTRA	data/novo.tif			Arquivo presente na pasta analisada e ausente no manifesto
SCAN_ERROR	.			Busca de extras incompleta: erro de acesso ao diretório
```

### Tarefas > Gerar Pacote BagIt

Script usado: `scripts/build_bag.py`

**SSD e checkpoints:** A proteção grava o SQLite de construção ao lado do pacote. Desabilitá-la mantém o progresso em memória e preserva as transferências e verificações do pacote. As gravações adicionais podem aumentar o desgaste de SSDs; consulte [impacto, limites e escolha da proteção](#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

![Painel Gerar Pacote BagIt](docs/images/panel-build-bag.png)

Cria um pacote BagIt com `bagit.txt`, `bag-info.txt`, `data/`, manifesto do payload e, opcionalmente, tagmanifest.

Campos principais:

- **Fonte**: pasta com os arquivos que entrarão no pacote.
- **Destino (pai)** e **Nome do Pacote**: o BagIt é criado em `<destino>/<nome do pacote>`.
- **Algoritmo**: algoritmo do manifesto, normalmente `sha256`.
- **Modo**: cópia, hardlink ou movimentação, conforme opções do painel.
- **Metadados BagIt**: organização, contato, descrição e profile.
- **Desabilitar proteção contra interrupção abrupta**: desmarcada por padrão. Quando marcada, os registros de transferência ficam em memória, sem checkpoint SQLite por arquivo.

Selecionar outro **Profile** atualiza imediatamente seus campos e valores padrão.
**Abrir JSON…** registra um profile externo na lista, permitindo alternar entre
ele e os profiles locais. **Atualizar profiles** procura novos arquivos
`*-profileBagit.json` em `profiles/` com a tela aberta; a lista também é atualizada
ao abrir o seletor. **Carregar campos** relê o profile selecionado, inclusive após
edição do JSON no disco. O próximo job recebe o caminho e os parâmetros do
profile selecionado.

Exemplo por linha de comando:

```bash
python scripts/build_bag.py "D:/acervo/fonte" "D:/bags/bag_001" --algo sha256 --mode copy --tagmanifest
```

Durante a transferência e a geração do manifesto do payload, o progresso é registrado em marcos de 5%.

A tela Gerar Pacote BagIt apenas configura e enfileira a construção. Os controles globais do topo de **Controle do Worker** permitem pausar, retomar o processo pausado, parar e reiniciar. Reiniciar cria uma nova área de trabalho e refaz a construção. Na CLI, `--resume` reaproveita transferências confirmadas e refaz as que tenham origem ou cópia alterada.

O pacote é montado em uma pasta temporária ao lado do destino e só é publicado
depois de conferir payload, manifestos e tags. No modo protegido, o checkpoint fica em
`<pacote>.bagit.checkpoint.sqlite3`, com a trava `<pacote>.bagit.lock`. Não mova
esses auxiliares enquanto houver uma construção a retomar. Mudanças de modo,
algoritmo, profile ou remoção de arquivos da seleção exigem Reiniciar.

No modo `move`, os arquivos da origem só são removidos após a publicação e
validação do pacote. Com proteção ativada, uma remoção interrompida pode ser retomada; arquivos da
origem alterados depois da publicação são preservados. Com proteção ativada, reiniciar um pacote já
concluído mantém a versão anterior em `<pacote>.bagit-previous-<id>`. Áreas de
trabalho de tentativas anteriores são preservadas; destinos não vazios sem
checkpoint correspondente não são sobrescritos.

Com a proteção desabilitada, a pausa e retomada do mesmo processo continuam funcionando. Depois de parar ou ocorrer queda, use **Reiniciar** para reconstruir em área nova; a área parcial anterior é preservada. Se o pacote já foi publicado, o destino ocupado não é sobrescrito sem checkpoint: escolha outro nome/destino e confira o pacote existente. Em `move`, uma interrupção na remoção dos originais exige conferir o pacote publicado e os arquivos restantes.

A trava do destino, as verificações de integridade, o manifesto/tagmanifest e a validação antes da publicação continuam ativos. O modo `move` só remove originais depois da publicação de um pacote validado. A CLI oferece `--disable-abrupt-recovery`, incompatível com `--resume` (retorno `2`). Checkpoints anteriores não são apagados nem atualizados por esse modo.

### Tarefas > Validar Pacote BagIt

Script usado: `scripts/validate_bag.py`

**SSD e checkpoints:** A proteção grava resultados SQLite junto ao relatório externo. Desabilitá-la evita esse cache, mantendo a validação completa e o relatório final. As gravações adicionais podem aumentar o desgaste de SSDs; consulte [impacto, limites e escolha da proteção](#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

![Painel Validar Pacote BagIt](docs/images/panel-validate-bag.png)

Valida pacotes BagIt criados pela funcionalidade **Gerar Pacote BagIt**. A rotina confere a estrutura básica, os manifestos do payload, os arquivos em `data/` e os `tagmanifest-*` quando existirem.

Campos principais:

- **Pasta do BagIt**: pasta raiz do pacote, contendo `bagit.txt`, `bag-info.txt` e `data/`.
- **Algoritmo**: permite validar todos os manifestos encontrados ou restringir a um algoritmo específico.
- **Mostrar progresso**: registra andamento no log do job em marcos de 5%, com quantidade verificada e restante.
- **Desabilitar proteção contra interrupção abrupta**: desmarcada por padrão. Marcada, não grava checkpoints SQLite por arquivo nem reutiliza o cache anterior.
- **Relatório completo**: arquivo TXT fora do pacote. Se omitido, usa `<caminho-do-pacote>.validation-report.txt`.

A tela Validar Pacote BagIt apenas configura e enfileira a validação. Use os controles globais do topo de **Controle do Worker** para pausar, retomar o processo pausado, parar ou reiniciar. Reiniciar valida todos os arquivos novamente. Com proteção ativa, a CLI aceita `--resume` para reutilizar hashes confirmados de uma execução interrompida.

A validação não modifica o pacote. Por padrão, o checkpoint fica ao lado do relatório, com
o sufixo `.checkpoint.sqlite3`, e a trava usa `.lock`. A estrutura e a busca de
extras são refeitas; arquivos alterados e falhas de leitura são reavaliados.
Mudanças nos manifestos ou no algoritmo invalidam o cache. O relatório anterior
só é substituído após a gravação completa do novo resultado.

Exemplo por linha de comando:

```bash
python scripts/validate_bag.py "D:/bags/bag_001" --progress
```

O relatório final informa se o pacote é **VÁLIDO** ou **INVÁLIDO**, quantos arquivos de payload e de tag foram verificados, além das listas de ausentes, corrompidos e extras em `data/`.

Sem proteção, todas as validações de estrutura, payload, tags e extras são mantidas. A trava e a publicação completa do relatório externo continuam ativas. Pausa e retomada no mesmo processo funcionam; após parada ou queda, use **Reiniciar**. Na CLI, use `--disable-abrupt-recovery --restart`; combinar a opção com `--resume` retorna erro operacional (3). Checkpoints anteriores são preservados.

### Tarefas > Copiar

Script usado: `scripts/replicate_storage.py`

**SSD e checkpoints:** A proteção grava checkpoints e registros de temporários em `<destino>.thor-copy/`. Desabilitá-la evita esses registros persistentes, mantendo a cópia, a sincronização e a conferência de integridade. As gravações adicionais podem aumentar o desgaste de SSDs; consulte [impacto, limites e escolha da proteção](#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

![Painel Copiar](docs/images/panel-replicate.png)

Copia uma pasta para um ou mais destinos, conferindo os arquivos por SHA-256.
Cada arquivo é gravado primeiro num temporário na mesma pasta do destino e só
substitui o arquivo anterior após a conferência. Ao final, todos os destinos são
verificados novamente. A origem permanece preservada, incluindo manifestos que
já façam parte dos dados.

Campos principais:

- **Fonte**: pasta original.
- **Destinos**: uma pasta de destino por linha.

Exemplo por linha de comando:

```bash
python scripts/replicate_storage.py --fonte "D:/acervo" --destino "E:/backup_1" --destino "F:/backup_2"
```

O progresso da cópia e da verificação é registrado em marcos de 5%.

A tela Copiar apenas configura e enfileira a operação. Use os controles globais do topo de **Controle do Worker** para pausar, retomar o processo pausado, parar ou reiniciar. Reiniciar refaz a operação sem aproveitar o cache. Com proteção ativa, na CLI, `--resume` reaproveita cópias confirmadas e reavalia arquivos modificados. Por padrão, cada destino tem seu próprio checkpoint.

No modo protegido, os auxiliares ficam na pasta irmã `<destino>.thor-copy/`: `copy.checkpoint.sqlite3`,
`copy.lock`, `manifest-sha256.txt` e `copy-report.txt`. Isso evita substituir um
manifesto que já exista na origem. Na CLI, use os mesmos caminhos com `--resume`
para retomar ou `--restart` para refazer. Temporários de cópias interrompidas são
identificados pelo checkpoint e removidos na retomada. Arquivos extras no destino
são preservados e relacionados no relatório; esta função não faz espelhamento
com exclusão. Origem e destinos, ou destinos entre si, não podem se sobrepor.

A opção **Desabilitar proteção contra interrupção abrupta** começa desmarcada. Marcada, não cria nem atualiza SQLite por arquivo e não reutiliza checkpoints existentes; bancos e temporários de execuções anteriores são preservados. A verificação SHA-256, a sincronização da gravação, a substituição por arquivo temporário e a trava por destino permanecem ativas, assim como o manifesto e o relatório finais.

A pausa e retomada do mesmo processo continuam funcionando. Após parada ou queda, use **Reiniciar** para refazer todas as cópias. Uma queda pode deixar `.thor-copy-*.partial` sem registro no destino; esses arquivos não são usados para recuperação nem apagados automaticamente e podem aparecer como extras no relatório. Após conferir a execução concluída, podem ser removidos manualmente. Erros tratados normalmente removem o temporário da transferência atual.

Na CLI, use `--disable-abrupt-recovery --restart`. Combinar a opção com `--resume` retorna erro operacional (2). A pasta de controle, sua identificação, trava e resultados finais continuam sendo gravados; a opção elimina os checkpoints por arquivo.


### Tarefas > Inventário de Acervos Digitais

Cria uma base SQLite persistente de metadados e SHA-256 completo, com varias raizes, coleta completa/incremental/verificacao, staging e publicacao atomica. O storage e somente leitura e o banco fica em disco local fora das raizes.

**SSD e checkpoints:** A proteção persiste observações e contadores em lotes no banco local. Desabilitá-la usa RAM para o progresso, mantendo as gravações e transações da publicação definitiva. As gravações adicionais podem aumentar o desgaste de SSDs; consulte [impacto, limites e escolha da proteção](#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

A consulta e paginada e funciona sem conectar a origem, assim como CSV completo/legado e copia portatil SQLite. Hashes reutilizados conservam a data real de calculo. Cobertura parcial e falhas ficam explicitas; nao ha exclusao ou tratamento de duplicatas neste modulo.

Veja o [manual do inventario e contrato SQL](docs/inventario/README.md), [validacao/benchmark](docs/inventario/validacao.md) e [especificacao 1.0](docs/especificacoes/Thor_Especificacao_Inventario_Acervos_Digitais_v1.0.md).

A opção **Desabilitar proteção contra interrupção abrupta**, desmarcada por padrão, mantém o progresso da coleta em RAM, aumentando seu consumo de memória e eliminando checkpoints periódicos. A publicação definitiva no SQLite permanece transacional e protegida. Pausa/retomada no mesmo processo funcionam; após parada ou queda, use **Executar inventário** ou **Reiniciar** do Worker para uma nova operação. No incremental, a base já publicada continua podendo fornecer hashes válidos. Veja [política e CLI](docs/inventario/README.md#opção-sem-proteção-contra-interrupção-abrupta).

### Tarefas > Backup Preservacional

Script usado: `scripts/backup_plan.py`

**SSD e checkpoints:** A proteção grava diário JSON por operação e cache/progresso SQLite no repositório. Desabilitá-la reduz essas gravações, mas mantém estado, resultados finais e checkpoint na pausa/parada segura. As gravações adicionais podem aumentar o desgaste de SSDs; consulte [impacto, limites e escolha da proteção](#proteção-contra-interrupção-abrupta-e-desgaste-de-ssds).

Executa um backup preservacional incremental com uma pasta de arquivos para cada origem e controle centralizado em `thor-backup/`. Cada origem possui seu próprio `manifest-<algoritmo>.txt`, com caminhos relativos à pasta correspondente no destino. Esses manifestos são a fonte de verdade do incremental; SQLite mantém o cache de hashes e os registros incrementais de progresso para retomada.

Campos e ações principais:

- **Plano JSON**: define nome, destino, opções e origens.
- **Destino do backup**: pasta usada pelas ações de pausa, verificação e histórico. A execução usa o destino definido no JSON.
- **Backup**: nome usado para localizar o checkpoint no histórico. A execução usa o nome definido no JSON.
- **Validar plano**: confere a estrutura mínima, os nomes e caminhos das origens, informa origens ausentes e mostra as pastas e manifestos previstos no destino.
- **Executar**: enfileira `BACKUP_PLAN`.
- **Verificar integridade**: enfileira `BACKUP_VERIFY`, que encontra os manifestos por origem e identifica seus algoritmos automaticamente.
- **Histórico**: lista checkpoints, relatórios, manifestos atuais e históricos.

No **Controle do Worker**, o log informa a ordem de cada transferência: `Copiando arquivo 2 de um total de 10 arquivos: docs/exemplo.txt`. Informa também as cópias já confirmadas, o percentual e quantas faltam. O total inclui apenas arquivos que precisam ser copiados nesta etapa, inclusive reparos de destino ausente/corrompido; exclui os inalterados válidos. Na retomada, a contagem começa em 1 entre as cópias ainda necessárias. O percentual chega a 100% somente depois de confirmar e verificar a última cópia.

O percentual é por **quantidade de arquivos**, não por bytes nem tempo: um arquivo grande pode demorar mais que muitos pequenos. A conferência do destino aparece em uma fase própria antes de definir o total de cópias. O progresso geral `Backup X%` continua incluindo itens inalterados, enquanto `copias concluidas: X/Y` mede somente transferências.

#### Backup incremental a partir da segunda execução

Na primeira execução para um destino vazio, a função copia todos os arquivos elegíveis das origens e cria seus manifestos. O campo `name` de cada origem define sua pasta no destino, após normalização dos caracteres do nome.

A partir da segunda execução, basta executar novamente o plano usando o mesmo destino. A função recalcula os hashes de todos os arquivos elegíveis das origens e os compara com os manifestos atuais em `thor-backup/manifests/<origem>/manifest-<algoritmo>.txt`. Somente os arquivos novos ou alterados são copiados. **Executar** inicia esse novo incremental; **Retomar** serve para continuar uma execução interrompida.

| Situação | Comportamento |
|---|---|
| Arquivo novo | Copia para `<destino>/<origem>/`, confere o hash da cópia e adiciona a entrada ao manifesto da origem. |
| Arquivo alterado | Confere a cópia temporária, preserva a versão anterior em `thor-backup/versoes/<execucao>/<origem>/` e publica o novo arquivo por renomeação. |
| Arquivo igual ao manifesto | Confere o conteúdo no destino; recompõe arquivos ausentes ou corrompidos. Conteúdo divergente é preservado em `thor-backup/quarentena/`. |
| Arquivo removido da origem | Mantém o arquivo no destino e sua entrada no manifesto; registra a ausência no relatório. |

A cópia é incremental por arquivo. Uma nova execução recalcula os hashes; a retomada reutiliza hashes de origens inalteradas e confere o conteúdo no destino.

#### Manifesto completo de origem na retomada

Antes de iniciar as cópias, o backup salva `thor-backup/checkpoints/<nome>.source-manifest.json`: um manifesto completo dos hashes e metadados de todos os arquivos selecionados na origem. O checkpoint guarda seu checksum SHA-256. Esse arquivo é diferente dos manifestos em `thor-backup/manifests/`, que representam somente arquivos já confirmados no destino e podem estar incompletos durante o backup.

Ao **Retomar**, verifica a integridade do arquivo e seu vínculo com a execução, o plano e o algoritmo. Reenumera a origem e compara tamanho, datas e identificação dos arquivos: os hashes dos arquivos inalterados são reutilizados, sem reler seu conteúdo. Arquivos novos ou com metadados alterados têm hashes calculados; removidos deixam a seleção atual. Isso funciona com a proteção abrupta habilitada ou desabilitada. O log informa quantos hashes foram reutilizados e recalculados.

Manifesto ausente, corrompido ou incompatível provoca reconstrução segura, aproveitando o cache SQLite válido quando disponível. Jobs antigos sem esse manifesto completo precisam criá-lo na primeira retomada. **Executar/Reiniciar** inicia nova execução e recalcula a origem; não reutiliza esse arquivo da execução anterior.

O manifesto completo é gravado de uma só vez e não é regravado em retomadas sem alterações. Mesmo no modo sem proteção abrupta, existe essa gravação antes da cópia, além do estado e dos resultados finais; ela não cria diário nem checkpoint periódico por arquivo e não substitui a exigência de uma pausa segura para retomar. O arquivo cresce conforme a seleção e os metadados registrados. Reutilizar hashes por metadados não é uma nova prova de fixidez da origem: alterações de conteúdo que preservem todos esses metadados podem passar despercebidas. Use nova execução/verificação completa quando precisar reler o conteúdo.

#### Checkpoint somente em pausa ou parada segura

**Pausar** mantém o job **Pausado** após confirmar o ponto seguro; durante a preparação, ele continua Em execução. **Retomar** só é permitido para jobs pausados. **Parar** deixa o job **Parado**, e nesse estado é necessário **Reiniciar**, mesmo que exista checkpoint. Reiniciar cria nova execução incremental, podendo aproveitar dados já válidos no destino. Fechar o Thor preserva uma pausa confirmada e aguarda uma pausa segura ainda pendente.

Na própria tela **Backup Preservacional**, marque **Desabilitar proteção contra interrupção abrupta** para não criar JSONs por operação em `checkpoints/operations`. A opção está sempre disponível, mesmo quando não existe no plano. A escolha da tela prevalece apenas no job enfileirado, sem alterar o arquivo JSON. Ao abrir um plano, o valor existente é usado como seleção inicial; desmarcar permite reativar a proteção para aquela execução. O editor do plano também permite definir esse valor padrão em `options.disable_abrupt_recovery`; sem o campo, a proteção fica ativa por padrão.

Nesse modo, o Worker aguarda a cópia e a verificação do arquivo atual antes de confirmar pausa/parada e gravar um checkpoint para retomada. Não há checkpoints periódicos por arquivo nem cache SQLite de origem/progresso. O JSON de estado continua informando a execução; apenas uma pausa/parada segura o torna retomável. Queda de energia ou encerramento forçado exige reiniciar e conferir o repositório, sem garantia de recuperação automática. O fechamento normal do Thor também aguarda o ponto seguro.

Escolha a opção na tela e enfileire **um novo job**, sem necessidade de editar/salvar o plano. A escolha fica registrada na cópia imutável do job e é mantida na retomada; jobs já existentes preservam sua configuração. Arquivos de operações anteriores permanecem preservados. Veja [detalhes e parâmetros](docs/backup-checkpoint-io.md#modo-opcional-sem-proteção-contra-interrupção-abrupta).

#### Atualização dos manifestos

Cada origem possui um manifesto independente, com caminhos relativos à sua pasta no destino. Cada cópia conferida fica protegida pelo diário durável de operações. Os manifestos das origens alteradas são materializados ao terminar a etapa de cópia, na pausa segura por STOP ou durante a recuperação, usando arquivo temporário e substituição. Eles não são regravados após cada arquivo. Após interrupção, retome o backup para reconciliar o diário antes de verificar ou consumir os manifestos.

O JSON de estado permanece pequeno durante a execução; os registros por arquivo são persistidos no SQLite em lotes de 500 ou ao atingir cinco segundos entre arquivos, além dos limites de encerramento. A conclusão mantém o relatório completo no JSON uma única vez. Detalhes e medição: [redução de escrita dos checkpoints](docs/backup-checkpoint-io.md).

Por exemplo, ao adicionar `D:/Acervo/Documentos/contratos/novo.pdf` antes da segunda execução, o incremental cria:

```text
E:/Backup/documentos/contratos/novo.pdf
```

E acrescenta ao arquivo `E:/Backup/thor-backup/manifests/documentos/manifest-sha256.txt` uma entrada neste formato:

```text
<hash_sha256>  contratos/novo.pdf
```

Se esse arquivo for alterado em uma execução posterior, a mesma entrada passa a registrar o novo hash. As entradas de arquivos iguais ou removidos da origem são mantidas. Ao concluir cada execução, uma cópia dos manifestos atualizados é salva em `thor-backup/historico/<execucao>/<origem>/`, junto ao registro de diferenças em `historico/<execucao>/alteracoes.json`. O relatório TXT fica em `thor-backup/relatorios/`.

#### Onde ficam as versões anteriores

Antes de substituir um arquivo alterado, a função copia e confere sua versão atual no destino em:

```text
<destino>/thor-backup/versoes/<execucao>/<origem>/<caminho_relativo_do_arquivo>
```

Por exemplo, se `documentos/contratos/contrato.pdf` mudar, a organização será:

```text
E:/Backup/
  documentos/contratos/contrato.pdf                         ← versão atual
  thor-backup/
    versoes/<execucao>/documentos/contratos/contrato.pdf     ← versão anterior
    manifests/documentos/manifest-sha256.txt                ← hash da versão atual
    historico/<execucao>/documentos/manifest-sha256.txt      ← cópia do manifesto atualizado
```

`<execucao>` identifica a execução que substituiu o arquivo. Se ele mudar novamente, outra versão anterior será preservada na pasta da nova execução. O relatório informa o caminho da versão preservada. Arquivos removidos da origem continuam na pasta principal do backup; a remoção da origem não os move para `versoes/`.

#### Operação, pausa e verificação

`thor-backup` é um nome reservado. Nomes de origem que colidam após normalização, inclusive diferenças apenas de maiúsculas e minúsculas, são recusados. Origem e destino não podem estar contidos um no outro. Destinos da estrutura anterior não são convertidos automaticamente: escolha um novo destino para iniciar nesse formato, mantendo o backup existente preservado.

A gestão de `BACKUP_PLAN` e `BACKUP_VERIFY` ocorre pelos controles globais do topo de **Controle do Worker**. Pausar suspende a árvore de processos; Retomar continua o Worker pausado; Parar encerra o processamento e preserva checkpoints; Reiniciar reenfileira jobs recuperáveis e começa nova execução, preservando arquivos e versões anteriores. Na interface, **Retomar** só atende jobs **Pausados**; após **Parar**, use **Reiniciar**. A CLI conserva a recuperação explícita por checkpoint com `--resume`.

O plano é fixado ao enfileirar, incluindo destino e origens. Editar seu JSON depois não muda o job. A tela de backup apenas valida, enfileira e consulta o histórico; destino e nome refletem o plano. Uma trava por repositório impede backup e verificação simultâneos. O diário em `thor-backup/checkpoints/operations/` permite recuperar publicações interrompidas sem tratar cópias parciais como versões válidas.

Na CLI, o marcador legado `thor-backup/checkpoints/STOP` pausa entre arquivos, inclusive durante a geração dos hashes, com código 75. Remova-o antes de usar `--resume`. Jobs do worker usam marcadores separados por ID. A verificação também aceita `--resume` e `--restart`; a retomada conserva os relatórios e reaproveita resultados válidos de cada origem.

Com `--progress` (ativado pela interface), a geração dos manifestos de origem e a aplicação incremental registram progresso em marcos de 5%, quantidade restante e duração.

Exemplos por linha de comando:

```bash
python scripts/backup_plan.py --config "D:/planos/backup.json" --progress
python scripts/backup_plan.py --resume --config "D:/planos/backup.json"
python scripts/backup_verify.py --destino "E:/Backup" --progress
# Filtrar a verificação por algoritmo e registrar PREMIS:
python scripts/backup_verify.py --destino "E:/Backup" --algo sha512 --premis-log "E:/Backup/thor-backup/logs/premis_events.jsonl" --progress
```

Na execução direta, `backup_plan.py` registra PREMIS em `thor-backup/logs/premis_events.jsonl` por padrão; `--premis-log` altera o caminho. `backup_verify.py` registra um `FIXITY_CHECK` por manifesto somente quando recebe `--premis-log`. Pela interface, o Worker fornece o log PREMIS configurado na aplicação para as duas rotinas. Os relatórios da verificação ficam em `thor-backup/relatorios/verificacao_<execucao>/`, fora das pastas de arquivos das origens.

Estrutura para um plano com origens `documentos` e `imagens`, usando SHA-256:

```text
Backup/
  documentos/
    documento.pdf
    contratos/contrato.pdf
  imagens/
    fotografia.jpg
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
    versoes/
```

Os arquivos do acervo mostrados acima são exemplos. O manifesto de `documentos` contém caminhos relativos a `Backup/documentos/`, sem incluir o nome da origem:

```text
<hash_sha256>  documento.pdf
<hash_sha256>  contratos/contrato.pdf
```

O algoritmo padrão é `sha256`; para `sha512` ou `md5`, o nome do manifesto acompanha o algoritmo. `ignore_hidden` exclui nomes iniciados por ponto; `follow_symlinks: false` ignora links simbólicos. No primeiro backup para um destino vazio, `versoes/` fica vazia.

Relatório final:

O relatório TXT em UTF-8 segue a organização da verificação de fixidez: identificação da execução, origens e manifestos, contagens, listas detalhadas por resultado e resumo final. Cada registro apresenta o caminho do arquivo e, quando disponíveis, origem, destino, hashes completos e detalhes da versão preservada. Seções vazias mostram `Nenhum`.

Exemplo do resumo apresentado no log do Worker:

```text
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

As listas completas ficam no TXT, sem ampliar o log do Worker com todos os arquivos. As contagens descrevem a execução lógica, incluindo cópias confirmadas antes da pausa. O relatório final é emitido ao concluir o backup.

Veja o [exemplo completo do relatório e as opções dos scripts](scripts/README.md#backup_planpy). Os relatórios CSV de execuções anteriores continuam disponíveis no histórico; novas execuções geram o TXT.

**Opção descontinuada na interface:** em 20/12/2026, Backup Incremental por Fixidez foi retirado do menu Tarefas. Use **Backup Preservacional**, que já realiza cópias incrementais e recompõe arquivos ausentes ou corrompidos do destino, com conferência de hashes, versionamento e recuperação de interrupções. O script legado e o tipo de job permanecem disponíveis para compatibilidade; consulte o [manual dos scripts](scripts/README.md#incremental_backup_from_fixitypy).

### Tarefas > Editar Plano de Backup

Os popups de adicionar/editar origem, mensagens e seletores de arquivos e pastas são centralizados na área útil do monitor da janela do editor no Windows, incluindo monitores com coordenadas negativas.

Tela separada para criar e editar o arquivo JSON usado pelo backup preservacional.

Funcionalidades:

- criar plano novo;
- abrir plano existente;
- editar nome do backup, destino BagIt, algoritmo e opções;
- adicionar, editar e remover origens;
- pré-visualizar JSON;
- validar campos obrigatórios;
- salvar ou salvar como `.json`.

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

### Tarefas > Duplicatas > Análise de Duplicatas

Script usado: `scripts/duplicate_finder.py`

![Painel Análise de Duplicatas](docs/images/panel-duplicate-analysis.png)

Painel dividido em três operações:

- **Inventariar (SHA-256)**: varre uma pasta e gera CSV de inventário.
- **Detectar duplicatas**: lê o inventário e gera CSV com grupos duplicados.
- **Gerar modelo de decisão**: cria uma planilha CSV para revisão humana dos arquivos a manter/remover.

Exemplos por linha de comando:

```bash
python scripts/duplicate_finder.py --raiz "D:/acervo" --inventario "D:/relatorios/inventario.csv" --mostrar-progresso
python scripts/duplicate_finder.py --inventario "D:/relatorios/inventario.csv" --duplicatas "D:/relatorios/duplicatas.csv"
python scripts/duplicate_finder.py --from-duplicatas "D:/relatorios/duplicatas.csv" --decisoes "D:/relatorios/decisoes.csv"
```

Quando **Mostrar progresso** está habilitado, o inventário registra total inicial, marcos de 5%, quantidade restante e resumo de duração.

### Tarefas > Duplicatas > Tratamento de Duplicatas

Script usado: `scripts/duplicate_finder.py`

![Painel Tratamento de Duplicatas](docs/images/panel-duplicate-treatment.png)

Gera artefatos para executar decisões já revisadas.

Operações:

- **Gerar script de tratamento**: cria `.sh` ou `.cmd` para mover para quarentena ou remover arquivos.
- **Dashboard de duplicatas**: gera CSV/XLSX com potencial de recuperação.
- **Dashboard de decisões**: gera CSV/XLSX com recuperação planejada.

Exemplo por linha de comando:

```bash
python scripts/duplicate_finder.py --decisoes "D:/relatorios/decisoes.csv" --gerar-script-remocao "D:/relatorios/tratar.cmd" --sistema windows --acao quarentena
```

### Tarefas > Duplicatas > Excluir Duplicatas por Manifesto

Script usado: `scripts/delete_duplicates_by_manifest.py`

![Painel Excluir Duplicatas por Manifesto](docs/images/panel-delete-duplicates.png)

Remove arquivos de uma pasta de possíveis duplicatas quando o SHA-256 desses arquivos já existe na pasta origem.

Fluxo:

1. Gera um manifesto BagIt da pasta origem.
2. Percorre a pasta com possíveis duplicatas.
3. Apaga arquivos cujo hash aparece no manifesto da origem.
4. Gera relatório CSV com arquivos apagados e espaço recuperado.

Com progresso habilitado, a geração do manifesto e a verificação/exclusão também usam marcos de 5% e resumo de duração.

Campos principais:

- **Pasta origem**: pasta de referência.
- **Pasta com possíveis duplicatas**: pasta onde arquivos podem ser apagados.
- **Pasta do manifesto**: pasta onde será gravado `manifest-sha256.txt`.
- **Pasta do relatório**: pasta onde será gravado `relatorio_exclusao_duplicatas.csv`.

Proteção: o script bloqueia execução quando origem e duplicatas são a mesma pasta ou pastas sobrepostas.

Exemplo por linha de comando:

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

### Tarefas > Conversor Premis

Script usado: `scripts/premis_converter.py`

![Painel Conversor PREMIS](docs/images/panel-premis-converter.png)

Converte e valida registros PREMIS entre XML, CSV e JSON.

Campos principais:

- **Arquivo de entrada**: `.xml`, `.csv` ou `.json`.
- **Arquivo de saída**: `.xml`, `.csv` ou `.json`.
- **Validar XML contra XSD**: valida XML com o schema PREMIS.
- **XSD**: caminho opcional para `schemas/premis-v3-0.xsd`.
- **Gerar exemplos**: cria exemplos em `./examples`.

Exemplos por linha de comando:

```bash
python scripts/premis_converter.py --in "D:/premis/premis.xml" --out "D:/premis/premis.csv" --validate
python scripts/premis_converter.py --in "D:/premis/premis.csv" --out "D:/premis/premis.xml" --schema "schemas/premis-v3-0.xsd"
python scripts/premis_converter.py --example
```

### Visualização > Eventos PREMIS

Script direto: nenhum. O painel lê o arquivo configurado em `premis_log`, normalmente `logs/premis_events.jsonl`.

![Painel Eventos PREMIS](docs/images/panel-premis-events.png)

Uso:

- filtrar eventos por tipo, período e agente;
- consultar eventos gerados automaticamente pelo Worker;
- exportar eventos para CSV.

### Visualização > Controle do Worker

Ao iniciar, o Worker verifica tarefas marcadas como **Em execução**. As que não têm processo ativo identificado passam para **Com erro**, com motivo no log, preservando parâmetros e checkpoints. Não há reenfileiramento automático. Novas execuções registram PID e identificação de início; processos ativos identificados são preservados. [Detalhes da verificação inicial](docs/worker-startup-recovery.md).

Script direto: nenhum. O painel controla o `Worker` e o `JobStore`.

![Painel Controle do Worker](docs/images/panel-worker-control.png)

Uso:

- iniciar, parar, pausar, retomar e reiniciar o worker;
- abrir **Ambiente**, no canto superior direito, para consultar Estado, Intervalo de atualização (ms), caminhos de JobStore/Scripts/PREMIS e Contagem por status;
- listar jobs por status; o filtro inicial é **Todos**;
- cancelar jobs pendentes;
- executar ações em lote por seletor, como reenfileirar jobs com erro, reenfileirar todos e limpar jobs por status;
- limpar jobs pendentes, em execução, pausados, parados, concluídos, com erro ou cancelados;
- abrir logs detalhados de cada job;
- copiar logs para a área de transferência;
- exportar o conteúdo atual da janela de logs para um arquivo `.txt`.

Os botões do topo controlam o Worker e a fila. **Pausar** deixa o job Pausado; **Retomar** continua o Worker pausado ou um único job pausado selecionado na grade, com suporte a recuperação. Jobs parados, com erro ou cancelados não podem ser retomados: use **Reiniciar** para uma nova execução. No backup, uma pausa cooperativa mantém Em execução até confirmar o checkpoint seguro; nesse intervalo, Retomar fica desabilitado. Depois apresenta Pausado e permite retomada. O fechamento normal preserva a pausa, em vez de convertê-la em parada. Os controles do rodapé foram removidos. **Fechar aba** fecha apenas a tela e o popup Ambiente, mantendo o Worker em funcionamento.

A coluna **Status** da tabela mostra **Pendente**, **Em execução**, **Pausado**, **Parado**, **Concluído**, **Com erro** e **Cancelado**. A tradução é apenas visual: os identificadores internos e os filtros continuam compatíveis com jobs existentes.

O seletor **Ação em lote** oferece **Limpar pendentes**, **Limpar em execução**, **Limpar pausados**, **Limpar parados**, **Limpar concluídos**, **Limpar com erro** e **Limpar cancelados**, além das opções de reenfileiramento. A limpeza remove registros e logs da fila, preservando arquivos de origem, backups e checkpoints. As ações pedem confirmação quando há registros. **Limpar pausados** preserva o job com processo ainda ativo; use **Parar** e depois **Limpar parados** para removê-lo sem abandonar o controle do processo.

O popup Ambiente é centralizado no monitor da janela principal, pode permanecer aberto enquanto os controles são usados e atualiza os valores automaticamente. As contagens são **Pendentes, Em execução, Pausados, Parados, Concluídos, Com erro e Cancelados**. O combo **Filtrar** usa esses mesmos rótulos e a opção **Todos**; o botão **Ambiente** tem a mesma cor de **Reiniciar**. O intervalo configurado continua válido ao fechar e reabrir o popup.

A janela de logs faz auto-refresh incremental e usa intervalo mínimo de 5 segundos para reduzir leitura de disco e evitar travamentos em execuções longas.

Ao tentar fechar o sistema, se houver job em execução, a janela principal mostra uma confirmação de encerramento com o tipo e o id do job em processamento.

---

## Scripts Disponíveis Pela Interface

A interface gráfica usa estes scripts:

| Painel | Script |
|---|---|
| Gerar Manifesto (Hash) | `scripts/hash_files.py` |
| Comparar manifestos | `scripts/compare_manifests.py` |
| Verificar Fixidez | `scripts/verify_fixity.py` |
| Gerar Pacote BagIt | `scripts/build_bag.py` |
| Validar Pacote BagIt | `scripts/validate_bag.py` |
| Copiar | `scripts/replicate_storage.py` |
| Inventário de Acervos Digitais | `scripts/inventory_acervos.py` |
| Backup Preservacional | `scripts/backup_plan.py` |
| Backup Preservacional > Verificar integridade | `scripts/backup_verify.py` |
| Editar Plano de Backup | nenhum script direto; cria/edita JSON |
| Análise de Duplicatas | `scripts/duplicate_finder.py` |
| Tratamento de Duplicatas | `scripts/duplicate_finder.py` |
| Excluir Duplicatas por Manifesto | `scripts/delete_duplicates_by_manifest.py` |
| Conversor Premis | `scripts/premis_converter.py` |

Outros scripts ou módulos podem existir no repositório como suporte interno, legado ou desenvolvimento, mas este README documenta apenas o que aparece na interface gráfica atual.

---

## Gerador de BAT para Windows

O arquivo `gerador_bat.py`, localizado na raiz do projeto, cria uma entrada de execução para Windows:

```powershell
python gerador_bat.py
```

Por padrão, ele grava `executar_thor_arquivista.bat` e `Thor Arquivista.lnk` na raiz. O `.bat` muda o diretório de trabalho para a pasta do projeto, procura primeiro por `.venv\Scripts\python.exe` e executa `app.py`. O atalho `.lnk` usa `icons/favicon.ico` como ícone.

Opções disponíveis:

```powershell
python gerador_bat.py --bat iniciar.bat --atalho "Thor Arquivista.lnk"
python gerador_bat.py --sem-atalho
```

Use `--sem-atalho` quando quiser gerar apenas o `.bat`. Sem o atalho, o arquivo `.bat` continua funcional, mas não exibe o ícone personalizado no Explorer.

---

## Testes

Consulte o [catálogo completo dos testes](docs/testes-funcionais/README.md) para a descrição individual de cada cenário, com condições de entrada, procedimento, resultados esperados e comandos de execução.

A suíte de testes cobre:

- criação e edição do plano JSON de backup;
- montagem das telas de Backup Preservacional e Editar Plano de Backup com widgets simulados;
- geração de manifestos;
- comparação `new`, `changed`, `same` e `removed`;
- execução inicial e incremental do backup;
- versionamento;
- preservação de removidos;
- parada segura por `STOP` e retomada;
- verificação de fixidez, relatório final de íntegros/corrompidos/faltantes/extras e evento PREMIS `FIXITY_CHECK`;
- caminhos longos com acentos no Windows, novas tentativas de leitura, distinção entre ausência e erro de acesso, e falha na busca por extras;
- concorrência e contenção de logs do `JobStore`.

Execute a suíte e gere o relatório HTML:

```powershell
py tests\run_backup_tests_html.py
```

Saída principal:

```text
tests/reports/backup_tests_report.html
```

O relatório lista cada teste executado com finalidade, pré-condições, procedimento, pós-condições, status, duração e detalhes.

Para executar apenas os testes de caminhos longos e falhas de acesso da verificação de fixidez:

```powershell
python -m unittest discover -s tests -p test_verify_fixity.py -v
```

---

## Configuração

Arquivo principal: `preservacao_app.json`.

Exemplo:

```json
{
  "scripts_dir": "./scripts",
  "logs_dir": "./logs",
  "premis_log": "./logs/premis_events.jsonl",
  "premis_agent": "Thor Arquivista - Caixa de Ferramentas de Preservação Digital v1.0",
  "jobstore_path": "./jobs_db.json",
  "ui_theme": "flatly"
}
```

Campos:

- `scripts_dir`: pasta dos scripts chamados pelo Worker.
- `logs_dir`: pasta padrão de logs.
- `premis_log`: arquivo JSONL de eventos PREMIS.
- `premis_agent`: agente registrado nos eventos PREMIS.
- `jobstore_path`: arquivo JSON da fila.
- `ui_theme`: tema inicial do `ttkbootstrap`.

---

## Boas Práticas

- Use `sha256` como padrão para fixidez e duplicatas.
- Antes de excluir duplicatas em acervos reais, rode em uma cópia de teste.
- Guarde os relatórios CSV junto com a documentação do processamento.
- Evite usar uma pasta de destino dentro da pasta de origem.
- Caminhos com espaços devem ficar entre aspas na linha de comando.
- Em Windows, os comandos aceitam `\`, mas os manifestos BagIt gravam caminhos relativos com `/`.

---

## Solução de Problemas

### Backup interrompido com erro `charmap` e nomes Unicode

No Windows, a codificação cp1252 não representa certos caracteres, como o til combinante U+0303 em nomes de arquivos. Uma tentativa de escrever esse nome no log podia interromper o backup com `UnicodeEncodeError`, mesmo após a etapa de manifesto terminar.

O backup preservacional, a verificação, o gerador avulso de manifesto e o relatório consolidado configuram stdout/stderr em UTF-8. O Worker também define UTF-8 no ambiente e na leitura dos subprocessos de backup; o verificador filho herda essa configuração. Nomes são mantidos como estão, sem renomear arquivos nem converter acentos entre formas Unicode.

Após atualizar, reabra o Thor para carregar o Worker corrigido e use **Reiniciar** no Controle do Worker, conservando o mesmo plano e destino. O reinício segue as regras incrementais e de preservação do backup. **Retomar** permanece exclusivo dos jobs pausados. A correção vale nos dois modos de proteção contra interrupção abrupta e não altera essa escolha.


**O app não abre**

Confira se o ambiente virtual está ativo e se as dependências foram instaladas:

```bash
pip install -r requirements.txt
python app.py
```

**O Worker parece parado**

Abra **Visualização > Controle do Worker** e use **Iniciar** ou **Reiniciar**.

**Um job ficou com erro**

Abra os logs no painel **Controle do Worker**. O erro do script geralmente aparece em `stderr` dentro dos logs do job.

**Preciso guardar os logs de um job**

Abra **Visualização > Controle do Worker**, selecione o job, clique em **Ver logs** e use **Exportar TXT**.

**A tela abre fora do centro**

A janela é centralizada depois da montagem inicial, usando a área útil do monitor ativo no Windows. Se usar múltiplos monitores, deixe o cursor no monitor desejado ao abrir o aplicativo.

**Erro de permissão**

Execute o aplicativo em uma pasta onde o usuário tenha permissão de leitura e escrita. As tarefas criam manifestos, relatórios, logs e arquivos temporários.

**A verificação indicou ausentes que existem na pasta de rede**

Execute novamente a verificação com a versão atual e gere um novo relatório. Versões anteriores podiam indicar ausência ao consultar caminhos longos sem registrar a causa. Confira os registros `ERROR`, o comprimento do caminho e o erro original no TXT completo. Em falhas persistentes de rede, verifique conectividade e permissões; pela CLI, `--workers 4` permite reduzir a quantidade de leituras simultâneas. Se aparecer `SCAN_ERROR` ou **Busca de extras: incompleta**, a contagem de extras não permite concluir que a pasta foi completamente analisada.

---

## Licença

Este projeto é licenciado sob a **GNU Affero General Public License v3.0 (AGPLv3)**.

© 2025 Carlos Eduardo Carvalho Amand.

Mais informações: [https://www.gnu.org/licenses/agpl-3.0.html](https://www.gnu.org/licenses/agpl-3.0.html)
