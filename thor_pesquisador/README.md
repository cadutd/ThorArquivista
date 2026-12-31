# Thor Pesquisador

O Thor Pesquisador e uma plataforma de pesquisa em diversos acervos, organizada
por instrumentos configuraveis para representar colecoes e conjuntos
documentais. Oferece painel administrativo para gestao de usuarios, permissoes
e instrumentos; cadastro de campos e registros com metadados; importacao de
dados; fluxo de revisao editorial e publicacao versionada; busca interna e
portal publico para consulta do conteudo publicado. A aplicacao combina
PostgreSQL e MongoDB, usa um indice de busca derivado e pode ser executada com
Docker Compose ou implantada em Kubernetes/OKD.

Em **Configuracao geral do sistema** (`/configuracao`), e possivel editar o nome
da instituicao e configurar identidades visuais independentes para o portal e
a area interna: cores, login, area principal, capa padrao, cabecalho e logo.
As imagens exibem e validam suas dimensoes padrao; a configuracao completa pode
ser importada/exportada em JSON. O endereco anterior redireciona para a nova tela.
Os arquivos com a configuracao atual e a paleta APESP, limites de imagens e
instrucoes estao em [configuracoes/portal](configuracoes/portal/README.md).

Para instalar fora do computador local, siga o
[passo a passo de homologacao e gov.br](#deploy-em-homologacao-e-configuracao-do-govbr).
O guia abaixo usa os manifests OKD existentes; nao publica automaticamente
nenhum ambiente nem conclui o cadastro externo no provedor.

## Configuracao Inicial - 2026-11-05

Script disponivel em `backend/app/scripts/configurar_sistema.py` para gerar
configuracao privada de dev/homolog/prod e criar o primeiro administrador,
com validacao de ambiente, idempotencia, transacao e auditoria.
Nao altera configuracoes existentes, nao aplica migrations e nao emite sessao.
Consulte o [guia completo e exemplos por ambiente](docs/configuracao_inicial.md).
Validacao em Docker: 732 testes backend (49 do novo fluxo), 76 contratos
frontend e build backend aprovados. Sem rollout ou bootstrap operacional.

No WSL/Linux, com Docker Desktop/Docker iniciado, configure e suba o
desenvolvimento na pasta `thor_pesquisador`:

```bash
bash ./dev.sh
```

No Windows, com Docker Desktop iniciado, use o equivalente:

```powershell
.\dev.cmd
```

Os dois scripts dispensam Python instalado no host. Na primeira execucao,
geram `.local/dev-inicial/.env`; nas seguintes, preservam os arquivos e
segredos existentes. Constroem as imagens, validam o ambiente dev, iniciam
MinIO/backend/frontend/workers, aguardam as migrations e preparam o bucket
privado e o administrador local de forma idempotente. Configuracoes de
homologacao/producao ou com os atalhos locais desativados sao recusadas antes
da subida. Depois, abra http://localhost:3000/login e use Entrar em desenvolvimento.

`docker compose build` somente constroi imagens; `dev.sh` e `dev.cmd` tambem
configuram e inicializam a aplicacao. Para parar este ambiente, use
`docker compose --env-file .local/dev-inicial/.env --profile storage stop`.

Alternativa manual para uma instalacao nova em desenvolvimento:

```bash
cd backend
python -m app.scripts.configurar_sistema gerar-config --ambiente dev --destino ../.local/dev-inicial
cd ..
docker compose --env-file .local/dev-inicial/.env --profile storage up -d --build minio backend frontend index_worker export_worker import_worker
docker compose --env-file .local/dev-inicial/.env exec backend python -m app.scripts.init_storage
docker compose --env-file .local/dev-inicial/.env exec backend python -m app.scripts.configurar_sistema administrador --ambiente dev --local --operador "Operador local / DEV-001" --confirmar
```

Depois, abrir http://localhost:3000/login e usar Entrar em desenvolvimento.
O perfil HTTPS local ja existente deve continuar com seus dois arquivos Compose;
nao substituir seu `.env` por este inicio rapido. Homolog/prod usam CPF real,
login gov.br e o Job manual `deploy/jobs/bootstrap-admin.yaml`, sem flags dev.

O Compose **nao** carrega automaticamente arquivos dentro de `.local/`. Sem
`--env-file`, ele carrega o `.env` da raiz (se existir); esse arquivo nao e
tecnicamente limitado a dev, embora deva ser tratado como configuracao local
de dev por convencao. Passe explicitamente os arquivos do ambiente em todo
comando Compose (`config`, `up`, `exec`, `logs`).

Para a configuracao de desenvolvimento gerada:

```bash
docker compose --env-file .local/dev-inicial/.env config --quiet
docker compose --env-file .local/dev-inicial/.env up -d --build --force-recreate backend
```

Sem esse argumento, o Compose usa apenas o ambiente do processo/`.env` da raiz
e pode substituir credenciais por valores-padrao como `change-me`. Para verificar
configuracao resolvida, nao publique a saida de `docker compose config`: ela pode
conter segredos.

Para homologacao com Docker Compose, use os arquivos gerados para o ambiente,
na ordem abaixo; `docker compose --help` deve listar `--env-file stringArray`:

```powershell
docker compose `
  --env-file .local/config-homolog/config.env `
  --env-file .local/config-homolog/secrets.env `
  --env-file .local/config-homolog/frontend.env `
  config --quiet

docker compose `
  --env-file .local/config-homolog/config.env `
  --env-file .local/config-homolog/secrets.env `
  --env-file .local/config-homolog/frontend.env `
  up -d --build --force-recreate backend frontend
```

`config.env` contem as configuracoes nao secretas do backend; `secrets.env`
contem credenciais e segredos; `frontend.env` contem somente
`NEXT_PUBLIC_API_BASE_URL`, incorporada no build do frontend. A lista completa
das variaveis de cada arquivo e a transformacao de `API_BASE_URL` estao em
[configuracao inicial](docs/configuracao_inicial.md#onde-definir-cada-variavel-gerada).
O gerador produz 31 variaveis: 18 em `config.env`, 12 em `secrets.env` e 1 em
`frontend.env`; em dev, o `.env` adicional fica dentro do diretorio de destino,
nao na raiz do repositorio.
Para Kubernetes/OKD, associe `config.env` ao ConfigMap e `secrets.env` ao
Secret conforme o overlay; use `frontend.env` no build do frontend.
Use arquivos distintos por ambiente e nunca passe os arquivos dev para
homologacao/producao. Nao publique a saida de `docker compose config` sem
`--quiet`: ela pode revelar valores de `secrets.env`.
Se um segredo contiver `$` literal, o Compose pode interpreta-lo como
interpolacao; use uma copia Compose-only com o valor entre aspas simples e
mantenha os arquivos originais sem aspas para Kustomize.

Em homologacao, use `APP_ENV=homolog`, desative `GOVBR_DEV_LOGIN` e
`DEV_ADMIN_ENABLED`, configure segredos e URLs HTTP ou HTTPS conforme a rede,
alem de `MEILI_ENV=production`; `SESSION_COOKIE_SECURE` deve corresponder ao
protocolo da API (use HTTPS sempre que possivel). HTTPS e obrigatorio em prod.
O backend recusa iniciar com atalhos dev ou configuracao insegura. Para um
proxy HTTPS instalado na
propria VM, vincule as portas da aplicacao a `127.0.0.1` usando
`FRONTEND_BIND_ADDRESS` e `BACKEND_BIND_ADDRESS`. Portas dos servicos de dados
ficam limitadas ao loopback. O procedimento recomendado de homologacao continua
sendo Kubernetes/OKD abaixo.

## Gov.br Local - 2026-11-04

Perfil Docker HTTPS em https://localhost:8443, com callback
https://localhost:8443/api/v1/auth/govbr/callback.
O proxy encaminha frontend e API pela mesma origem; cookies usam Secure,
HttpOnly e SameSite=Lax. Segredo do cliente via Docker secret, fora do Git.
Nao houve alteracao de schema ou de permissoes.

O callback precisa ser cadastrado na credencial do gov.br. O perfil usa
endpoints de homologacao por padrao e nao confirma o ambiente de emissao
da credencial. A CA local deve ser confiada conscientemente no navegador.
Autenticacao real com o provedor ainda depende dessas etapas externas.
[Configuracao, comandos e certificado](docs/govbr_local.md).

Validacao em Docker: 683 testes backend e 76 contratos frontend aprovados.
CA instalada no usuario atual apenas apos autorizacao; Chromium validou o
HTTPS local normalmente. O ensaio do provedor foi controlado, sem login real.

## Historico de 2026-10-20

Importacao assincrona disponivel em Instrumentos -> Registros -> Importacoes:
CSV/JSON/JSONL, upload retomavel, associacao/criacao de campos, validacao
integral em segundo plano, previa, relatorio CSV de erros e processamento em
lotes. A pagina de acompanhamento exibe estado, progresso e permite cancelar
ou retomar falhas sem duplicar a mesma operacao.

Padrao: ate 1 milhao de registros e 2 GiB, lotes de ate 1000 registros/8 MiB.
Arquivos privados expiram em sete dias; historico e auditoria permanecem.
Reutiliza permissoes por escopo e nao publica os registros automaticamente.
Requer S3, import_worker e migration 20261020_000018 (head atual).
O fluxo sincrono anterior permanece disponivel para compatibilidade.
Consulte [Importacao assincrona](docs/importacao_assincrona.md) para limites,
implantacao, seguranca, estados e ensaio isolado de volume.

Validacao desta entrega: 660 testes backend, 71 contratos frontend e builds
Docker aprovados. Fluxos de navegador assincrono real e sincrono legado
aprovados, com capturas desktop/mobile e axe no fluxo assincrono real.
Ensaios sinteticos com 200 mil e 500 mil registros aprovados; condicoes e
tempos no guia, sem equivalencia garantida ao desempenho em producao.
Migration aplicada localmente apos backup; oito instrumentos e 217 registros
existentes preservados. Nao houve rollout OKD nem publicacao automatica.

## Historico de 2026-10-19

Portal consultivo da fase 6 implementado: landing com cards e ranking agregado,
catalogo /consulta em tabela paginada e cores institucionais configuraveis.
Somente instrumentos PUBLICO com publicacao vigente aparecem anonimamente;
registros exigem sessao, inclusive para visitantes gov.br sem cadastro local.
O dashboard permanece reservado a area interna autorizada.

Filtros internos: Nome, Tipo, Status, Visibilidade e Descricao. No portal:
Nome, Tipo e Descricao. Cadastro e edicao permitem capa opcional normalizada
em 960 x 540, previa e remocao; sem capa, o card usa a imagem padrao.
Uploads sao privados e a exposicao publica depende do fluxo editorial.

Registros internos seguem o CRUD padrao: paginacao dupla, filtros por metadado,
acoes com tooltip e permissoes por escopo. Inclusao e edicao compartilham
formulario e retornam a listagem. Exclusao exige confirmacao e preserva historico.
No portal, a pesquisa usa colunas de metadados publicados e apenas Visualizar;
filtros tipados e navegacao nao concedem permissoes administrativas ao visitante.

Importacao interna de registros por CSV/JSON: associacao a campos existentes,
criacao opcional de novos campos privados, previa, validacao integral e
retomada sem duplicacao da mesma operacao. Acesso pela listagem de Registros.
Limites: 5 MiB, 1000 registros e 100 colunas. Nenhuma publicacao automatica.
Consulte [Importacao de registros](docs/importacao_registros.md).

Head Alembic atual: 20261019_000017. Antes de atualizar uma instalacao,
fazer backup e executar as migrations ate head; nao basta trocar o frontend.
O gerador de registros ficticios de imigracao cria 200 registros por padrao,
com publicacao explicita e reexecucao sem duplicacao. Dados dos bancos locais
nao fazem parte do repositorio.

Validacao mais recente, em Docker isolado: 479 testes backend e 62 contratos
frontend aprovados, builds e fluxos registros-busca.smoke.cjs e
imagens.smoke.cjs aprovados, com verificacoes desktop/mobile.
Os fluxos de portal e capas tambem foram aprovados na entrega anterior.
Importacao: importacao.smoke.cjs aprovado com CSV/JSON reais, novos campos,
previa sem gravacao, erros bloqueantes, confirmacao e telas desktop/mobile.
Na revisao da pesquisa publicada, 37 testes backend de portal/editorial foram
reexecutados e portal-registros.smoke.cjs passou com axe desktop/mobile.
Os demais fluxos E2E citados no historico nao foram todos reexecutados nesta revisao.
Nao houve rollout OKD nem homologacao do login gov.br de producao.

Guias: [Instrumentos e portal](docs/instrumentos_portal.md),
[Massa de imigracao](docs/massa_teste_imigracoes.md) e
[Operacao da fase 6](docs/fase_06_operacao.md).

## Historico de 2026-10-16

Cadastro de usuarios separado das concessoes; inclusao e edicao de acessos
compartilham pesquisa e selecao multipla. Permissoes por operacao e escopo sao
validadas no backend. Landing page e catalogo de instrumentos sao anonimos;
registros exigem sessao, inclusive para visitantes gov.br sem cadastro.
A area interna mantem RBAC. A massa dev/test possui 60 usuarios e 24 perfis.

Fase 5 implementada: auditoria unificada e imutavel, exportacoes autenticadas
CSV/JSON/pacote, jobs recuperaveis, relatorios, logs estruturados e politicas
de retencao com simulacao, impedimentos e expurgo autorizado.
Validacao acumulada: 360 testes backend e 47 contratos frontend no Docker isolado.
Na revisao de 2026-10-16, os 47 contratos, a compilacao e quatro fluxos Playwright
(conformidade, administracao, sessao e permissoes CRUD) passaram. A verificacao
incluiu exportacao/download, edicao e simulacao de retencao, desativacao/reativacao
de politica, relatorios, escopos, detalhes dedicados e telas desktop/mobile.

Em 2026-10-16, Auditoria, Exportacoes, Relatorios e Retencao foram agrupados
em Administracao e alinhados a Instrumentos: busca, tabelas, paginacao,
formularios e visualizacao em pagina propria. Os demais CRUDs administrativos
continuam com seus popups. Permissoes globais e por instrumento sao preservadas.
Detalhes, operacao, permissoes e limitacoes em
[Operacao da fase 5](docs/fase_05_operacao.md).
Os numeros de validacao nas secoes historicas abaixo referem-se as respectivas
entregas anteriores, nao ao total atual.

Fase 6 implementada: landing page institucional, catalogo paginado, ranking
agregado e identidade visual publica configuravel em Administracao.
Consulta publicada autenticada nao cria Usuario, perfil ou concessao.
Migrations 20261016_000014/000015 preservam sessoes e historico existentes.
Probes, metricas protegidas, limites HTTP e manifestos OKD foram evoluidos.
Validacao inicial da fase 6: 392 testes backend, 53 contratos frontend e 13 fluxos E2E
passaram; builds e ensaio isolado de backup/restore tambem foram aprovados.
Validacoes locais, operacao, auditoria de dependencias e pendencias institucionais:
[Operacao da fase 6](docs/fase_06_operacao.md). Nao houve rollout em cluster.

Sistema web para instrumentos de pesquisa dinamicos, com autenticacao gov.br, dashboard administrativo, registros flexiveis em MongoDB e deploy preparado para Docker Compose e Kubernetes/OKD.

O projeto e independente do `thor_gestor_de_arquivos_digitais`, mas mantem a mesma identidade visual na area interna: paleta, shell administrativo, cards, tabelas e login institucional. A entrada publica e a landing; o dashboard atende usuarios com acesso administrativo autorizado.

## Instrumentos e Portal em 2026-10-19

Catalogo /consulta usa tabela e filtros Nome/Tipo/Descricao; filtros internos
incluem tambem Status e Visibilidade. O cabecalho publico nao possui mais o
link Instrumentos. Cadastro/edicao oferecem capa opcional de card 960 x 540,
imagem padrao e upload privado, publicado pelo fluxo editorial existente.
Detalhes em [Instrumentos e portal](docs/instrumentos_portal.md).

## Estado Atual

- Backend FastAPI com SQLAlchemy, Alembic, PostgreSQL e MongoDB.
- Frontend Next.js, React e TypeScript.
- Login institucional iniciado no CyberArk `/run`, com fluxo de desenvolvimento local.
- Dashboard inicial em `/dashboard`.
- CRUD de instrumentos alinhado ao padrao Thor CRUD Base, com listagem paginada, busca, detalhes, criacao, edicao e exclusao com confirmacao.
- Configuracao de campos dinamicos por instrumento.
- CRUD/listagem de registros dinamicos persistidos no MongoDB.
- Busca simples baseada em `texto_busca_basico`.
- CRUD interno de registros com paginacao padrao, busca explicita, filtros por metadado e acoes autorizadas de visualizar, editar e excluir.
- Busca avancada com Meilisearch como indice derivado.
- Redis e `index_worker` para eventos de indexacao e reindexacao por instrumento.
- CRUD de imagens por URL, upload S3, IIIF e repositorio externo, com vinculos compartilhados, galeria sob demanda e auditoria.
- Docker Compose funcional.
- Manifests Kustomize iniciais para Kubernetes/OKD.
- Licenca AGPL-3.0, igual ao Thor Gestor.

As fases 1 a 6 estao implementadas localmente. A fase 4 inclui RBAC por instrumento,
revisao editorial, publicacao versionada, historico e consulta de publicacoes em
`/consulta`. `/pesquisa` continua sendo busca interna autorizada por escopo.
Exportacoes, auditoria, relatorios e retencao controlada foram entregues na fase 5.
Portal, cores institucionais, endurecimento HTTP e ferramentas operacionais
foram acrescentados na fase 6; homologacao OKD depende do ambiente institucional.
Pesquisa de registros no portal usa colunas por metadado publicado, link azul,
Visualizar com tooltip, filtros tipados e paginacao padrao, sem permitir alteracoes.
Consulte [Operacao da fase 4](docs/fase_04_operacao.md) para provisionamento,
migrations, reconciliacao e testes isolados.

## Arquitetura

Administracao agrupa Gestao de Usuarios, Perfis, Permissoes, Concessoes de acesso,
Auditoria, Exportacoes, Relatorios e Retencao, sem Eventos ou Administracao Geral.
Perfis sao cadastraveis e concessoes preservam os escopos por instrumento.
[Operacao administrativa](docs/administracao_acessos.md).

- `backend/`: API FastAPI, migrations Alembic, modelos PostgreSQL, servicos MongoDB e testes.
- `frontend/`: Next.js standalone, `AppShell`, dashboard, login, instrumentos, campos, registros e pesquisa.
- `deploy/`: manifests Kustomize com `base` e overlays `dev`, `homolog` e `prod`.
- `prompts/roadmap/`: prompts por fase para evolucao incremental do sistema.
- `docker-compose.yml`: ambiente local com backend, frontend, index_worker, export_worker, retention_scheduler, PostgreSQL, MongoDB, Redis, Meilisearch e armazenamento MinIO opcional.

PostgreSQL guarda usuarios, sessoes, instrumentos, campos e governanca. MongoDB guarda os registros dinamicos e deve continuar sendo a fonte canonica para conteudo variavel, inclusive em cenarios com milhoes de registros.

Meilisearch guarda apenas uma projecao de busca, eventualmente consistente e reconstituivel por reindexacao. Redis e usado como fila simples para eventos de indexacao processados pelo `index_worker`.

## Ambiente Local

```bash
cd thor_pesquisador
docker compose --profile storage up -d --build
docker compose exec backend python -m app.scripts.init_storage
```

Importacao assincrona e imagens precisam do armazenamento S3. No ambiente
local, o perfil `storage` inicia o MinIO e `init_storage` cria o bucket privado
de forma idempotente.

O frontend e entregue como uma imagem com o build do Next.js. Depois de alterar
o codigo frontend, atualize o container com `docker compose up -d --build frontend`
para nao continuar usando um build anterior.

URLs:

- Frontend: `http://localhost:3000`
- Dashboard: `http://localhost:3000/dashboard`
- Consulta publica: `http://localhost:3000/consulta`
- Login: `http://localhost:3000/login`
- Backend health: `http://localhost:8000/api/v1/health`
- Meilisearch: `http://localhost:7700`

Em desenvolvimento, a tela de login oferece `Entrar em desenvolvimento`. Em homologacao/producao, configure gov.br.

## Variaveis Principais

- `DATABASE_URL`
- `MONGODB_URL`
- `MONGODB_DATABASE`
- `CORS_ORIGINS`
- `PUBLIC_APP_URL`
- `NEXT_PUBLIC_API_BASE_URL` (URL publica da API, definida no build do frontend)
- `SESSION_COOKIE_DOMAIN`
- `SESSION_COOKIE_SECURE`
- `APP_SESSION_SECRET`
- `GOVBR_AUTHENTICATION_URL` (endpoint CyberArk `/run`)
- `GOVBR_AUTHORIZE_URL` (endpoint CyberArk `/OAuth2/Authorize/...`)
- `GOVBR_APPKEY`
- `GOVBR_CUSTOMER_ID`
- `GOVBR_USERNAME`
- `GOVBR_TOKEN_URL`
- `GOVBR_USERINFO_URL`
- `GOVBR_CLIENT_ID`
- `GOVBR_CLIENT_SECRET`
- `GOVBR_REDIRECT_URI`
- `REDIS_URL`
- `INDEXACAO_QUEUE_NAME`
- `MEILISEARCH_URL`
- `MEILISEARCH_API_KEY`
- `INDEXACAO_BATCH_SIZE`

## Kubernetes/OKD

### Deploy em homologacao e configuracao do CyberArk

Procedimento revisado em 2026-11-05. Execute os comandos a partir de
`thor_pesquisador`, em Bash no host/runner de deploy, com Docker, Git e `oc`
autenticado no cluster correto. Nao executar os comandos de cluster no
ambiente local de testes. Em Kubernetes sem OKD, substituir as Routes por
Ingress/TLS institucional antes de aplicar; estes exemplos usam OKD.

#### 1. Preparar infraestrutura e janela de implantacao

Defina dois hosts HTTPS do mesmo dominio institucional, por exemplo:

| Uso | Exemplo a substituir |
| --- | --- |
| Portal e login | `https://pesquisador-hml.instituicao.gov.br` |
| API | `https://pesquisador-api-hml.instituicao.gov.br/api/v1` |
| Callback CyberArk | `https://pesquisador-api-hml.instituicao.gov.br/api/v1/auth/govbr/callback` |

Configure DNS, Routes e certificados com cadeia confiavel nos navegadores.
Nao reutilize a CA local, `localhost:8443`, o Caddy de desenvolvimento nem
`docker-compose.govbr-local.yml`. Manter os hosts no mesmo site evita o
bloqueio de cookies `SameSite=Lax`; CORS sozinho nao resolve hosts cross-site.
O cookie pode permanecer restrito ao host da API: nao e necessario definir
`SESSION_COOKIE_DOMAIN` para compartilhar a sessao com o frontend.

Providencie PostgreSQL, MongoDB autenticado, Redis, Meilisearch e bucket S3
privado, separados do desenvolvimento, com credenciais e backups proprios.
Libere do backend/workers somente a conectividade necessaria: DNS, dependencias
e HTTPS de saida para os endpoints CyberArk. Sincronize o relogio dos nos.
Revise StorageClass, quotas, recursos, NetworkPolicy, SCC e acesso ao registry.
As imagens rodam sem root/UID fixo obrigatorio; nao conceda SCC privilegiada.

Antes de atualizar ambiente existente: pause novas mutacoes, aguarde ou
registre os jobs em andamento, pare workers/API e suspenda a retencao.
Gere backup consistente de PostgreSQL, MongoDB e objetos S3, registre o head
Alembic e valide restauracao. Nao use `down -v`, apague PVCs ou rode seeds de
teste. Detalhes em [continuidade e operacao](docs/fase_06_operacao.md).

#### 2. Obter a credencial CyberArk e cadastrar o retorno

Solicite a integracao e os dados de ambiente ao administrador institucional do
provedor Asper/CyberArk. Confirme que appkey, customer ID, username, client ID
e client secret pertencem a homologacao. Rotacione qualquer segredo que tenha
sido compartilhado em conversa.

Cadastre exatamente o callback HTTPS da tabela, incluindo host e caminho,
sem barra final adicional. A URL precisa coincidir com o callback cadastrado
para a aplicacao CyberArk em `GOVBR_REDIRECT_URI`; criar a rota no Thor nao
altera esse cadastro.

Endpoints CyberArk usados nesta homologacao:

| Variavel | Valor |
| --- | --- |
| `GOVBR_AUTHENTICATION_URL` | `https://hml-prodesp.id.cyberark.cloud/run` |
| `GOVBR_AUTHORIZE_URL` | `https://hml-prodesp.id.cyberark.cloud/OAuth2/Authorize/apesp_hml` |
| `GOVBR_TOKEN_URL` | `https://hml-prodesp.id.cyberark.cloud/OAuth2/Token/apesp_hml` |
| `GOVBR_USERINFO_URL` | `https://hml-prodesp.id.cyberark.cloud/OAuth2/UserInfo/apesp_hml` |

O botao inicia a autenticacao pelo `/run`, usando `appkey`, `customerId`,
`username`, `iwa=false` e `submitUsername=true`. No retorno inicial do `/run`,
o backend encaminha o navegador para `GOVBR_AUTHORIZE_URL` com
`response_type=code`, `client_id`, `redirect_uri`, `scope=openid` e o mesmo
`state`. A callback final exige `code` e `state` correspondente antes de
trocar o codigo nos endpoints CyberArk. Mantenha `GOVBR_APPKEY`,
`GOVBR_CUSTOMER_ID`, `GOVBR_USERNAME`, `GOVBR_CLIENT_ID` e
`GOVBR_CLIENT_SECRET` em Secrets; nunca os publique em manifests expandidos.

#### 3. Construir e publicar as imagens da mesma versao

Use uma tag imutavel aprovada, por exemplo o SHA completo do commit:

```bash
set -euo pipefail
export REGISTRY=registry.instituicao.gov.br/arquivologia
export TAG=$(git rev-parse HEAD)
docker login registry.instituicao.gov.br
docker build -t "$REGISTRY/thor-pesquisador-backend:$TAG" backend
docker build --build-arg NEXT_PUBLIC_API_BASE_URL=https://pesquisador-api-hml.instituicao.gov.br/api/v1 -t "$REGISTRY/thor-pesquisador-frontend:$TAG" frontend
docker push "$REGISTRY/thor-pesquisador-backend:$TAG"
docker push "$REGISTRY/thor-pesquisador-frontend:$TAG"
```

Substitua os exemplos de registry/dominio pelos reais. A URL publica da API
e incorporada ao JavaScript no build Next.js: mudar somente a variavel de
runtime nao a corrige. Nao colocar segredos em `NEXT_PUBLIC_*` ou build args.
API, migrations, import-worker, index-worker, export-worker e retencao usam
a mesma imagem backend/tag. Configure imagePullSecret se o registry for privado.
Execute os blocos seguintes na mesma sessao Bash para preservar as variaveis;
nao continue apos uma falha. Segredos ficam em arquivos/cofre, nao no historico.

#### 4. Personalizar os manifests sem versionar segredos

Nao aplique `deploy/overlays/dev` em homologacao. A base atual possui exemplos
inseguros de desenvolvimento, como PostgreSQL `thor/thor` e Mongo sem auth;
o overlay homolog desliga atalhos, mas nao endurece essas dependencias sozinho.
Prepare uma copia privada da estrutura existente, preservando caminhos relativos:

```bash
umask 077
mkdir -p .local
cp -R deploy .local/deploy-homolog
export OVERLAY=.local/deploy-homolog/overlays/homolog
```

Use diretorio novo a cada release, ou revise a copia existente antes de copiar.
`.local/` e ignorado pelo Git; aplique protecao equivalente no workspace/runner.
Nesta copia, remova de `base/kustomization.yaml` os recursos `postgres.yaml`,
`mongo.yaml`, `redis.yaml` e `meilisearch.yaml` se usar os servicos institucionais
provisionados no passo 1. Nao remova bancos/PVCs existentes do cluster; uma
substituicao de banco exige migracao de dados planejada, nao apenas troca de URL.

No `kustomization.yaml` do overlay privado, mantenha `resources: [../../base]`.
Configure `namespace: thor-pesquisador-homolog` e substitua/complete os generators:

```yaml
configMapGenerator:
  - name: thor-pesquisador-config
    behavior: merge
    envs: [config.env]
secretGenerator:
  - name: thor-pesquisador-secrets
    behavior: merge
    envs: [secrets.env]
images:
  - name: thor-pesquisador-backend
    newName: registry.instituicao.gov.br/arquivologia/thor-pesquisador-backend
    newTag: SUBSTITUIR_PELO_SHA_DA_RELEASE
  - name: thor-pesquisador-frontend
    newName: registry.instituicao.gov.br/arquivologia/thor-pesquisador-frontend
    newTag: SUBSTITUIR_PELO_SHA_DA_RELEASE
```

O script de [configuracao inicial](docs/configuracao_inicial.md) gera estes
arquivos com validacoes. Coloque-os ao lado desse kustomization e revise os
enderecos institucionais. Se preparar manualmente, use os exemplos abaixo:

```dotenv
APP_ENV=homolog
GOVBR_DEV_LOGIN=false
DEV_ADMIN_ENABLED=false
AUTH_DISABLED_FOR_TESTS=false
SESSION_COOKIE_SECURE=true
PUBLIC_APP_URL=https://pesquisador-hml.instituicao.gov.br
CORS_ORIGINS=["https://pesquisador-hml.instituicao.gov.br"]
GOVBR_REDIRECT_URI=https://pesquisador-api-hml.instituicao.gov.br/api/v1/auth/govbr/callback
GOVBR_AUTHENTICATION_URL=https://hml-prodesp.id.cyberark.cloud/run
GOVBR_AUTHORIZE_URL=https://hml-prodesp.id.cyberark.cloud/OAuth2/Authorize/apesp_hml
GOVBR_TOKEN_URL=https://hml-prodesp.id.cyberark.cloud/OAuth2/Token/apesp_hml
GOVBR_USERINFO_URL=https://hml-prodesp.id.cyberark.cloud/OAuth2/UserInfo/apesp_hml
MONGODB_DATABASE=thor_pesquisador_homolog
REDIS_URL=redis://redis-hml.instituicao:6379/0
MEILISEARCH_URL=https://busca-hml.instituicao
S3_ENDPOINT_URL=https://s3-hml.instituicao
S3_BUCKET=thor-pesquisador-homolog
S3_REGION=us-east-1
S3_FORCE_PATH_STYLE=true
```

Adapte protocolo/TLS/autenticacao dos servicos conforme o provisionamento.
Se `REDIS_URL` incluir senha, mova-a para `secrets.env`, sem duplicar a chave.
Crie `secrets.env` privado com as chaves abaixo e valores reais, nunca os exemplos:

```dotenv
DATABASE_URL=postgresql+psycopg://USUARIO:SENHA@HOST:5432/thor_pesquisador_homolog
MONGODB_URL=mongodb://USUARIO:SENHA@HOST:27017/thor_pesquisador_homolog?authSource=admin
MEILISEARCH_API_KEY=SUBSTITUIR_POR_CHAVE_DO_SERVICO
GOVBR_CLIENT_ID=SUBSTITUIR_POR_CLIENT_ID_DE_HOMOLOGACAO
GOVBR_CLIENT_SECRET=SUBSTITUIR_POR_SEGREDO_DE_HOMOLOGACAO
GOVBR_APPKEY=SUBSTITUIR_POR_APPKEY_CYBERARK
GOVBR_CUSTOMER_ID=SUBSTITUIR_POR_CUSTOMER_ID_CYBERARK
GOVBR_USERNAME=SUBSTITUIR_POR_USERNAME_CYBERARK
APP_SESSION_SECRET=SUBSTITUIR_POR_VALOR_ALEATORIO_COM_PELO_MENOS_32_CARACTERES
S3_ACCESS_KEY_ID=SUBSTITUIR_POR_CHAVE_S3
S3_SECRET_ACCESS_KEY=SUBSTITUIR_POR_SEGREDO_S3
```

Percent-encode caracteres especiais de usuario/senha em URLs de conexao.
Gere o segredo de sessao com fonte criptografica e guarde-o no cofre institucional;
mantenha o mesmo valor entre API/workers e replicas. Troca-lo afeta sessoes
existentes. Kubernetes Secret usa base64, nao criptografia por si so: proteja
etcd, RBAC, arquivos e logs. Nao imprimir manifests expandidos em CI.
Os manifests atuais injetam `GOVBR_CLIENT_SECRET` por Secret/env. O mecanismo
alternativo `GOVBR_CLIENT_SECRET_FILE` exige montar um arquivo tambem em todos
os consumidores de Settings; nao basta copiar o caminho do Docker local.

Ainda na copia privada, ajuste `base/routes.yaml`: `spec.host` de cada Route
para o host correspondente, TLS institucional e `insecureEdgeTerminationPolicy:
Redirect`. Ajuste a URL de runtime em `base/frontend.yaml` para coincidir com
o build. Confira os seletores da NetworkPolicy com a equipe do cluster.

Para impedir execucao antes da migration, configure inicialmente
`spec.replicas: 0` nos cinco Deployments backend/frontend/index-worker/
export-worker/import-worker e `spec.suspend: true` no CronJob de retencao.
Nao aplique a copia enquanto restarem placeholders ou dependencias de dev.

#### 5. Aplicar configuracao e executar Alembic antes do rollout

```bash
export NS=thor-pesquisador-homolog
oc whoami
oc project "$NS"
# Apenas na primeira instalacao, se o projeto ainda nao existir:
# oc new-project "$NS"
oc apply --dry-run=server -k "$OVERLAY" >/dev/null
oc apply -k "$OVERLAY"
```

O dry-run valida recursos, nao testa credenciais, banco ou gov.br. Em atualizacao,
confirme que os pods anteriores e jobs de retencao ja encerraram antes de migrar.
Aplique os Secrets/ConfigMaps reais antes de criar o Job. Prepare uma copia de
`deploy/jobs/migration.yaml` em `.local/migration-homolog.yaml`, substituindo
`image` pela mesma imagem backend/tag e adicionando imagePullSecret se necessario.
O Job tem `generateName`: use `create`, nao `apply`.

```bash
JOB=$(oc -n "$NS" create -f .local/migration-homolog.yaml -o name)
oc -n "$NS" wait --for=condition=complete "$JOB" --timeout=660s
oc -n "$NS" logs "$JOB"
```

Nao avance se o Job falhar. Ele deve executar `alembic upgrade head`; o head
atual e `20261020_000018`. Nao executar migrations simultaneamente nas replicas.
Nao registrar segredos/codigos de autorizacao nos logs ou evidencias.

#### 6. Iniciar API, workers e frontend

Depois da migration, altere `spec.replicas` para a quantidade aprovada (1 no
ensaio inicial) nos cinco Deployments da copia privada e reaplique:

```bash
oc apply -k "$OVERLAY"
for component in backend index-worker export-worker import-worker frontend; do
  oc -n "$NS" rollout status "deployment/thor-pesquisador-$component" --timeout=300s || exit 1
done
oc -n "$NS" get pods
oc -n "$NS" get routes
curl --fail https://pesquisador-api-hml.instituicao.gov.br/api/v1/health
curl --fail https://pesquisador-api-hml.instituicao.gov.br/api/v1/ready
curl --fail https://pesquisador-api-hml.instituicao.gov.br/api/v1/auth/opcoes
```

Qualquer falha de rollout impede liberacao; investigue antes de continuar.
Readiness deve retornar 200 e opcoes deve indicar `login_desenvolvimento:false`.
Health sozinho nao verifica bancos nem migration. Valide filas, Meilisearch e
upload/download S3 separadamente; readiness nao atesta todos esses servicos.
Habilite a retencao apenas depois de revisar politicas, simulacoes e autorizacao
de expurgo: mude `spec.suspend` para false na copia privada e reaplique.
Sem essa decisao, mantenha o CronJob suspenso; nao habilite expurgo por conveniencia.

#### 7. Provisionar o primeiro administrador e testar o login real

Use `python -m app.scripts.configurar_sistema administrador --ambiente homolog`
com `--operador` e `--confirmar`, apos as migrations. Os dados da pessoa real
podem vir de formulario interativo, JSON privado ou Secret montado no Job
`deploy/jobs/bootstrap-admin.yaml`; o [guia](docs/configuracao_inicial.md)
detalha execucao antes de subir a API ou com `oc exec` apos o rollout.
O script valida CPF/username/email e o perfil ADMIN, cria a concessao global
MANUAL e registra auditoria na mesma transacao, sem emitir sessao. Nao reativa
bloqueados, nao duplica contas e recusa outro administrador se ja houver um ativo.
Depois do bootstrap, usar os CRUDs de Usuarios e Concessoes de acesso para os
demais cadastros; nunca habilitar `DEV_ADMIN_ENABLED` ou dev-login em homologacao.

Em janela anonima, abra o portal e confirme a seguinte sequencia:

1. A landing e o catalogo mostram apenas instrumentos publicos publicados;
   acessar registros sem sessao encaminha para login.
2. A tela nao mostra Entrar em desenvolvimento; um POST em
   `/api/v1/auth/dev-login` retorna 404, nao cria sessao.
3. Entrar com GOV.BR abre o provedor de homologacao e retorna ao callback
   cadastrado, sem aviso TLS. O cookie da API e Secure/HttpOnly/SameSite=Lax.
4. CPF cadastrado e ativo vincula ao usuario; a area interna depende das
   permissoes/concessoes. Visitante sem cadastro acessa somente a consulta
   publicada, sem criar Usuario ou receber ADMIN automaticamente.
5. Usuario inativo/excluido nao entra; usuario sem permissao nao acessa CRUDs.
   O logout invalida a sessao do Thor; nao encerra a sessao global CyberArk.
6. Teste consulta, publicacao, imagem privada, indexacao, importacao/exportacao
   e suas autorizacoes. Nao use somente uma conta ADMIN para validar restricoes.

Registre versao, head, data, resultados e aprovacao sem tokens, segredo, CPF
ou codigos OAuth. Os testes locais anteriores com provedor simulado nao
substituem esse aceite: login CyberArk real e rollout OKD ainda nao foram
validados nesta entrega.

#### 8. Diagnosticar problemas e preparar reversao

| Sintoma | Conferir |
| --- | --- |
| Retorno/redirect recusado | Callback exato cadastrado, host HTTPS e ambiente da credencial. |
| Autenticacao recusada/401 | Credencial e secret CyberArk vigentes; emissor/audiencia e relogio; reiniciar login, sem reutilizar codigo. |
| Erro 502 no callback | DNS/egress HTTPS, endpoints token/JWK e disponibilidade do provedor. |
| Estado invalido | Login iniciado no mesmo navegador/site, cookies permitidos e fluxo nao expirado; iniciar novamente. |
| Callback conclui, mas sessao nao persiste | Cookie no host da API, HTTPS, hosts same-site, CORS exato e URL de API compilada. |
| Aplicacao nao inicia | Flags dev desligadas, segredo de sessao >=32 caracteres, Secret correto e readiness/head. |
| Publicacao/importe nao aparece | Workers, jobs e projecoes de busca; nao publicar ou conceder acesso automaticamente. |

Nao desligue TLS, validacao de token ou permissoes para contornar erro.
Configure ingress/observabilidade para nao gravar query strings do callback,
Authorization, cookies ou respostas do provedor; o proxy local nao configura
automaticamente os logs do ingress institucional.
Para reverter: mantenha a janela fechada, suspenda workers/retencao, confira
compatibilidade de schema antes de voltar imagens e restaure backup somente
com aprovacao e plano consistente PostgreSQL/Mongo/S3. Rollback de Deployment
nao desfaz migrations; nao executar downgrade ou apagar historico automaticamente.

Guias complementares: [gov.br local](docs/govbr_local.md),
[operacao da fase 6](docs/fase_06_operacao.md) e
[importacao assincrona](docs/importacao_assincrona.md).

### Convencoes de deploy

Convencao de nomes:

- Docker Compose usa `container_name` fixo com prefixo `thor_pesquisador_` e sem sufixo numerico, por exemplo `thor_pesquisador_backend`.
- Kubernetes/OKD usa o prefixo equivalente `thor-pesquisador-`, porque nomes de recursos e containers Kubernetes nao aceitam `_`. Os nomes declarados de Deployments, StatefulSets, Services, Routes e containers nao usam sufixo numerico. Pods gerenciados pelo Kubernetes ainda podem receber sufixos automaticos da propria plataforma.

## Endpoints Principais

- `GET /api/v1/health`
- `GET /api/v1/dashboard`
- `GET /api/v1/auth/govbr/start`
- `GET /api/v1/auth/govbr/callback`
- `POST /api/v1/auth/dev-login`
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`
- `GET/POST /api/v1/instrumentos`
- `GET/PUT/DELETE /api/v1/instrumentos/{id}`
- `GET/POST /api/v1/instrumentos/{id}/campos`
- `PUT/DELETE /api/v1/instrumentos/{id}/campos/{campo_id}`
- `GET/POST /api/v1/instrumentos/{id}/registros`
- `GET/PUT/DELETE /api/v1/instrumentos/{id}/registros/{registro_id}`
- `POST /api/v1/instrumentos/{id}/buscar`
- `POST /api/v1/instrumentos/{id}/buscar-avancado`
- `GET /api/v1/instrumentos/{id}/facetas`
- `POST /api/v1/instrumentos/{id}/reindexar`

## Testes

Para backend, prepare bancos PostgreSQL/MongoDB exclusivos de testes e execute
os comandos de [Testes Isolados](backend/README.md#testes-isolados).
Nao rode a suite funcional contra os cadastros operacionais: ela limpa dados.
Contratos frontend podem ser executados em container, na raiz deste projeto:

```bash
docker run --rm -v ./frontend:/app:ro -w /app node:22-alpine sh -c "node --test tests/functional/*.test.mjs"
```

Build isolado do frontend:

```bash
docker compose build frontend
```

## Como Carregar as Massas de Teste

As massas de teste ficam em scripts idempotentes no pacote `backend/app/scripts/`. Execute com a stack Docker ativa:

```bash
docker compose up -d
docker compose exec backend alembic -c alembic.ini upgrade head
docker compose exec backend python -m app.scripts.seed_instrumentos_pesquisa
docker compose exec backend python -m app.scripts.seed_instrumento_campos
docker compose exec backend python -m app.scripts.seed_instrumento_registros
docker compose exec backend python -m app.scripts.reindexar_instrumentos
```

A massa cria:

- instrumentos de pesquisa em diferentes tipos, status e visibilidades;
- campos dinamicos cobrindo texto, numero, data, booleano, listas e URL;
- registros dinamicos no MongoDB, com `texto_busca_basico` e IDs deterministicos para execucao repetida.

## Massa de Imigracao

O gerador seed_imigracoes cria um instrumento publico independente com 200
registros ficticios: nome, nome da mae, nacionalidade, data/porto de chegada,
codigo, navio, idade e observacoes. Exige usuario autorizado em dev/test;
--publicar aplica revisao/aprovacao/publicacao sem liberar consulta anonima
a registros. Reexecucao nao duplica nem sobrescreve edicoes.
Comandos e cuidados em [Massa de testes de imigracao](docs/massa_teste_imigracoes.md).
Em 2026-10-17, a carga local de 200 registros foi validada no navegador e a
suite backend completa passou com 401 testes.

## Busca Avancada e Indexacao

Registros continuam canonicos no MongoDB. Ao criar, atualizar ou excluir logicamente um registro, o backend publica um evento em Redis. O `index_worker` processa a fila e atualiza o indice Meilisearch `instrumento_{instrumento_id}`.

Quando um instrumento ainda nao possui indice no Meilisearch, a busca avancada retorna lista vazia com `indice_defasado=true` e as facetas retornam `{}`. Assim a tela de pesquisa continua funcional antes da primeira reindexacao.

Para reindexar manualmente um instrumento:

```bash
curl -X POST http://localhost:8000/api/v1/instrumentos/{id}/reindexar
```

Para enfileirar a reindexacao dos instrumentos publicados pela linha de comando:

```bash
docker compose exec backend python -m app.scripts.reindexar_instrumentos
```

O endpoint cria um job em PostgreSQL com status, total estimado, processados, checkpoint e erro. O dashboard mostra jobs recentes e falhas.

## Padrao CRUD Thor

O CRUD principal de instrumentos segue o padrao `thor-crud-base`:

- API REST com listar, obter, criar, atualizar e excluir;
- paginacao no servidor por `limit` e `offset`;
- busca simples por `q` aplicada no backend;
- paginas completas no frontend para criar e editar;
- rota de detalhes somente leitura;
- formulario reutilizavel com campos obrigatorios e estado de salvamento;
- exclusao com confirmacao explicita;
- exclusao fisica apenas de rascunhos descartaveis; publicacoes/historico editorial bloqueiam a remocao e exigem arquivamento;
- ao excluir um rascunho permitido, os registros dinamicos vinculados sao removidos do MongoDB.

## Testes Funcionais com Relatorio

O projeto segue a estrutura do Thor Gestor:

- testes backend em `backend/app/tests/functional`;
- teste funcional de contrato frontend em `frontend/tests/functional`;
- relatorios em `test-reports/`.

O script abaixo inicia `docker-compose.test.yml`, com bancos, fila e bucket
exclusivos de testes. Ele nao utiliza o banco da stack operacional e suspende
o worker de testes durante pytest:

```powershell
.\scripts\run-tests-with-reports.ps1
```

Arquivos gerados:

- `test-reports/backend/junit.xml`
- `test-reports/frontend/junit.xml`
- `test-reports/summary.md`
- `test-reports/summary.html`

## Roadmap

Os prompts em `prompts/roadmap/` orientam a evolucao:

- Fase 1: MVP base com gov.br, instrumentos, registros, MongoDB e dashboard.
- Fase 2: busca avancada com Meilisearch, Redis, worker, facetas e reindexacao. Implementada.
- Fase 3: imagens opcionais por URL, upload, IIIF e object storage. Implementada.
- Fase 4: RBAC por escopo, revisao, publicacao versionada e consulta publica inicial, preservando ATIVO/INATIVO/EXCLUIDO como estados operacionais de registros. Implementada.
- Fase 5: auditoria de imagens/editorial sem duplicacao, exportacoes recuperaveis, logs, relatorios e retencao controlada. Implementada.
- Fase 6: portal publico de descoberta, consulta autenticada, cores institucionais, acessibilidade e evolucao operacional. Implementada e validada localmente; rollout OKD pendente.

O prompt da fase 4 registra sua base historica de 2026-10-11. Os prompts das
fases 5 e 6 foram harmonizados em 2026-10-15 com a fase 4 e os refinamentos
de usuarios, concessoes em lote, permissoes granulares e sessao ja entregues.
A fase 5 foi executada sobre essa base. A fase 6 foi executada em 2026-10-16.

Ambos exigem preservar identidade visual e comportamento em TODA funcionalidade
nova ou alterada: AppShell/tema, paginas de criacao/edicao, popups administrativos,
links azuis, acoes com icones/tooltips, CrudPagination, buscas Enter/Limpar,
lookups sob demanda, SessionGuard e autorizacao real na API. A entrega exige
comparacao com os modulos de referencia e testes desktop/mobile.

## Busca de Registros

Na listagem de registros, digite o termo e envie por Buscar ou Enter.
A busca considera campos marcados com `aparece_busca`; novas buscas reiniciam
a pagina. As barras CrudPagination acima e abaixo da tabela preservam os filtros
aplicados e permitem selecionar 20, 50 ou 100 registros, ir a paginas numeradas,
primeira e ultima. Somente a pagina atual e carregada do servidor.

Filtros avancados recolhidos oferecem Status e os metadados pesquisaveis,
com valores tipados. Limpar filtros restaura a consulta geral. Edicao e inclusao
usam o mesmo formulario em paginas proprias e retornam a listagem ao salvar.
Acoes de linha possuem tooltip e respeitam permissoes; exclusao exige
confirmacao e preserva historico. Imagens, editorial e retencao continuam
na visualizacao dedicada. A pesquisa com facetas permanece em `/pesquisa`.

POST /api/v1/instrumentos/{id}/registros/consultar retorna items/total/limit/offset.
Os endpoints anteriores por cursor continuam disponiveis sem mudanca de contrato.
O indice MongoDB idx_registros_instrumento_criado apoia a ordenacao por instrumento;
nao ha migration SQL nova nem alteracao dos registros existentes.
O teste `npm run test:e2e:registros-busca` cobre paginacao, filtros, CRUD e
desktop/mobile, somente com THOR_E2E_ISOLATED=true e URLs da stack de teste.

## Imagens de Documentos (Fase 3)

Imagens sao opcionais: os registros continuam canonicos no MongoDB. PostgreSQL
guarda metadados em `imagens_documento`, vinculos em `registro_imagens` e
historico em `auditoria_imagens`. A migration `20261003_000003` adiciona
essas estruturas sem converter ou remover registros existentes.

O menu Imagens oferece listagem paginada, busca, filtros por referencia/acesso,
criacao, visualizacao, edicao e exclusao. Nos detalhes de um registro, a aba
Imagens carrega os vinculos apenas quando aberta. Permite selecionar imagens
existentes, criar imagens, editar legendas, ordenar e escolher a principal.
Miniaturas sao carregadas primeiro; o original ou manifest IIIF e aberto sob demanda.

Uma imagem pode pertencer a varios registros. A exclusao de uma imagem vinculada
retorna conflito; excluir um registro ou instrumento limpa seus vinculos, preservando
imagens compartilhadas e auditoria. As operacoes de upload, cadastro, alteracao,
vinculo, desvinculo, ordenacao e exclusao registram o usuario autenticado.

### Armazenamento Local

MinIO e opcional. Para habilitar upload no ambiente de desenvolvimento:

```bash
docker compose --profile storage up -d --build
docker compose exec backend python -m app.scripts.init_storage
docker compose exec backend alembic -c alembic.ini upgrade head
```

O inicializador cria um bucket privado e idempotente; nao libera acesso publico
e recusa execucao em producao. MinIO fica em `127.0.0.1:9000` (S3) e
`127.0.0.1:9001` (console), com credenciais locais padrao
`thor-minio` / `thor-minio-dev-only`. Altere-as fora de uma maquina isolada.
O Dockerfile em `deploy/dev/minio/` compila a
[release oficial fixada](https://github.com/minio/minio/releases/tag/RELEASE.2025-10-15T17-29-55Z);
esse componente e apenas para desenvolvimento, nao uma recomendacao de deploy
de uma versao legada em producao.

Para S3 externo, configure `S3_ENDPOINT_URL`, `S3_BUCKET`, `S3_REGION`,
`S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` e `S3_FORCE_PATH_STYLE`.
Em OKD, endpoint/bucket ficam no ConfigMap e credenciais no Secret; substitua
os exemplos antes do rollout. Use bucket privado e credenciais com privilegios
minimos de leitura, gravacao e exclusao dos objetos da aplicacao.
Nao ha armazenamento final de uploads no filesystem do pod.

Uploads aceitam JPEG, PNG, TIFF e WebP, por padrao ate 20 MiB
(`UPLOAD_MAX_BYTES`, `UPLOAD_ALLOWED_MIME_TYPES`). O backend confere
o conteudo real, calcula SHA-256, dimensoes e miniatura, e rejeita SVG e
arquivos invalidos. O envio e limitado e processado em memoria.

### Acesso e Indexacao

A fase 4 integra as imagens ao RBAC existente na aplicacao: mutacoes exigem
permissao explicita e autoria, com excecao de ADMIN. `RESTRITO` preserva
a protecao do criador (ou ADMIN); `INTERNO` exige autoria ou consulta
autorizada por escopo. Desde a fase 6, conteudo de imagens exige sessao:
visitantes acessam apenas imagens PUBLICO de publicacoes elegiveis.
O portal apresenta somente campos e referencias de snapshots elegiveis.
Originais e miniaturas de upload passam pelo endpoint autorizado de conteudo,
sem expor chaves S3. Respostas privadas usam `Cache-Control: private, no-store`.
Referencias externas dependem tambem das permissoes e CORS do provedor;
a aplicacao nao torna privada uma URL publica de terceiros.

O indice deriva `possui_imagens`, `total_imagens` e
`imagem_principal_thumbnail`, sem binarios ou URLs S3 temporarias.
A projecao persistida inclui somente imagens publicas; resultados autenticados
sao enriquecidos com as imagens acessiveis ao usuario. A consulta de resumos
e feita em lote, evitando uma consulta por registro. Falhas Redis nao desfazem
o cadastro canonico; reindexe para reparar uma projecao defasada:

```bash
docker compose exec backend python -m app.scripts.reindexar_instrumentos
```

### API e Validacao

- `GET/POST /api/v1/imagens`
- `POST /api/v1/imagens/upload` (multipart)
- `GET/PUT/DELETE /api/v1/imagens/{id}`
- `GET /api/v1/imagens/{id}/conteudo?thumbnail=true`
- `GET/POST /api/v1/instrumentos/{id}/registros/{registro_id}/imagens`
- `PATCH /api/v1/instrumentos/{id}/registros/{registro_id}/imagens/reordenar`
- `PATCH/DELETE /api/v1/instrumentos/{id}/registros/{registro_id}/imagens/{imagem_id}`

Testes cobrem validacao, acesso, CRUD, compartilhamento, exclusao bloqueada,
auditoria, ordenacao, upload, compensacao de falhas e indexacao em lote.
Execute a suite backend em bancos PostgreSQL/MongoDB exclusivos de testes:
os testes funcionais limpam dados. Nao aponte a suite para bancos de producao
ou cadastros que deseja preservar.

O teste de navegador `frontend/tests/e2e/imagens.smoke.cjs` usa a API e S3
reais; somente o manifest IIIF externo e simulado. Confira os comandos no
[README frontend](frontend/README.md).

A fase 6 atualizou dependencias e gerou lockfile. O audit de producao npm
na validacao local nao apontou vulnerabilidades; restam alertas de desenvolvimento
e de dependencias Python sem correcao publicada, documentados no guia operacional.

## Cadastro de Usuarios

Administracao -> Gestao de Usuarios oferece cadastro, filtros e paginacao no
padrao do Gestor. A primeira coluna e o botao Visualizar abrem um popup;
criacao e edicao usam paginas proprias. O formulario inclui nome, usuario,
CPF, e-mail, ativo e observacoes.

O CPF validado vincula a identidade gov.br ao cadastro, quando existente.
Visitantes sem cadastro consultam apenas publicacoes elegiveis; nao recebem
perfis nem acesso interno. Contas inativas/excluidas nao podem contornar o
bloqueio como visitantes. Login nao cria Usuario nem sobrescreve nome/e-mail.
Desativacao e exclusao logica revogam sessoes, preservando o historico.

A migration `20261012_000008` preserva IDs e concessoes existentes. Cadastros
legados sem CPF valido ou com duplicidade ficam inativos para regularizacao.
Consulte [Administracao de Acessos](docs/administracao_acessos.md), incluindo
o cadastro inicial de administrador antes do primeiro login institucional.

## Permissoes por Operacao

Os oito CRUDs (instrumentos, campos, registros, imagens, galerias, usuarios,
perfis e concessoes) usam codigos independentes para Consultar, Incluir,
Editar e Excluir, inclusive na administracao. Menus e botoes respeitam esses
codigos; a autorizacao efetiva permanece no backend, com escopos por instrumento
e protecao contra escalada de privilegios na delegacao administrativa.

As permissoes dos varios perfis ativos do usuario sao somadas, respeitando
o escopo de cada concessao; perfis inativos nao autorizam operacoes.
A API retorna 403 em tentativas nao autorizadas, inclusive por acesso direto,
e 401 quando nao ha sessao valida. Ocultar um botao nao substitui essa validacao.
Alteracoes de concessoes/perfis valem na proxima requisicao ao backend;
uma tela ja aberta pode precisar de recarga para atualizar menus e botoes.

Com dev_admin_enabled e govbr_dev_login habilitados em dev/test, Entrar em
desenvolvimento provisiona a concessao ADMIN global para a conta reservada
de desenvolvimento. Essa conta possui acesso total e nao serve para avaliar
restricoes de um perfil comum. Os testes de permissoes usam usuarios sem ADMIN
na stack isolada. A massa sintetica nao cria senhas nem sessoes para seus usuarios.

A migration `20261013_000009` preserva os perfis e acessos atuais e substitui
os agrupamentos antigos por permissoes granulares. O catalogo de Permissoes
permanece somente leitura. Consulte a matriz e as regras de rollback em
[Administracao de Acessos](docs/administracao_acessos.md).

Validacao: 230 testes backend e 41 contratos frontend, executados no Docker
isolado. O teste `frontend/tests/e2e/permissoes-crud.smoke.cjs` cobre a
interface com usuario nao administrador e verificacoes desktop/mobile.

## Cadastro Sem Perfil

Desde a migration `20261014_000010`, o cadastro de usuarios nao atribui perfis.
Permissoes sao concedidas exclusivamente em Concessoes de acesso, globais ou
por instrumento. Varios perfis podem coexistir, sem perfil principal.
Os vinculos antigos, IDs e historico foram preservados; origem USUARIO dos
legados e apenas procedencia historica.

Apos cadastrar, Conceder acesso aparece somente para quem possui essa permissao.
Usuarios ativos sem concessoes podem autenticar-se, mas a interface informa
Acesso nao concedido e as APIs internas continuam protegidas. Consultas de
usuarios mostram os perfis concedidos e a situacao de acesso. A protecao do
ultimo administrador tambem cobre revogacoes simultaneas.

O teste `concessoes-independentes.smoke.cjs` cobre o novo fluxo em desktop/mobile.

## Concessoes em Lote

O cadastro de acesso pesquisa usuario por nome, nome de usuario e email,
mostra seus acessos existentes e permite selecionar varios perfis ativos.
O escopo global desabilita a pesquisa de instrumentos; no escopo por instrumento,
a pesquisa usa Nome, Tipo e Status e permite selecionar varios instrumentos.
Um resumo apresenta os acessos que serao criados antes da confirmacao.

POST /api/v1/acessos/lote valida todos os vinculos antes de inserir e grava
o lote em uma unica transacao, sem inclusoes parciais. Duplicidades,
sobreposicoes global/instrumento para o mesmo perfil, referencias invalidas
e delegacao superior aos privilegios do operador sao rejeitadas. A edicao
em pagina propria e o popup de visualizacao permanecem disponiveis.

Validado no Docker isolado: 230 testes backend, 41 contratos frontend e
teste de navegador concessoes-lote.smoke.cjs com layout desktop/mobile.

## Massa de Acessos para Desenvolvimento

O gerador app.scripts.seed_acessos cria 60 usuarios e 24 perfis sinteticos,
com situacoes ativas/inativas, usuarios sem acesso e multiplas concessoes.
E idempotente, restrito a dev/test e nao sobrescreve cadastros existentes.
Consulte [Massa de testes de acessos](docs/massa_teste_acessos.md).
A inclusao de concessoes reutiliza a identidade visual de Usuarios e Perfis,
com Cadastro, controles do tema, buscas com Limpar e paginacao compartilhada.

## Edicao de Acessos e Sessao Ativa

Inclusao e edicao reutilizam o mesmo formulario: usuario, acessos existentes,
multiplos perfis e escopo global ou varios instrumentos. A edicao carrega as
selecoes atuais e salva em PUT /api/v1/acessos/{id}/lote. Preserva o ID original,
datas/origem e os outros acessos; somente as combinacoes adicionais sao inseridas.
A operacao exige acessos_editar, e acessos_incluir quando gera novos vinculos.
Duplicidades, sobreposicoes, delegacao indevida e remocao do ultimo administrador
sao bloqueadas, com rollback de toda a operacao.

As rotas abertas sao /, /consulta e /login; registros em /consulta/{id}
e /consulta/{id}/{registroId} exigem sessao. A guarda revalida as telas
protegidas ao navegar, retornar a aba/janela e a cada 60 segundos.
401 dos clientes de recursos protegidos, incluindo imagens/upload, inicia login.
O portal usa /auth/estado para consultar sessao opcional sem redirecionamento.
Respostas 403 indicam falta de permissao e nao encerram uma sessao valida.

O parametro next preserva caminho, filtros e fragmento da pagina solicitada.
O login de desenvolvimento e o callback CyberArk so aceitam destinos internos;
enderecos externos e retornos para login sao recusados. No callback, o destino
fica em cookie HttpOnly temporario e e revalidado, mantendo state e as
verificacoes do token. Desde a fase 6, as APIs de registros
publicados tambem exigem sessao; somente a descoberta de instrumentos e anonima.

Validacao: 230 testes backend e 41 contratos frontend no Docker isolado.
Os testes sessao.smoke.cjs e concessoes-edicao.smoke.cjs verificam navegacao
direta, expiracao durante o uso, retorno seguro e edicao desktop/mobile.

## Licenca

Este software usa a GNU Affero General Public License v3.0 ou posterior, a mesma licenca do `thor_gestor_de_arquivos_digitais`.

Consulte `LICENSE` e `NOTICE.md`.
