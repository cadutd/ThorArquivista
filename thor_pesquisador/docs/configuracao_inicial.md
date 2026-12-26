# Configuracao Inicial e Primeiro Administrador

Script: `backend/app/scripts/configurar_sistema.py`. Revisao: 2026-11-05.
Nao altera DNS, TLS, banco de dados, bucket ou cluster automaticamente.
Nao substitui o cadastro de credenciais/callback no gov.br nem o runbook de
deploy do README. Nenhuma senha de usuario e criada: homolog/prod usam gov.br.

## Comandos

| Comando | Efeito |
| --- | --- |
| `modelo --ambiente dev\|homolog\|prod` | Imprime JSON de exemplo, sem ler segredos atuais. |
| `gerar-config --ambiente ... --entrada arquivo.json --destino diretorio-novo` | Valida e grava arquivos privados; nao conecta em dependencias. |
| `administrador --ambiente ... --operador "Nome / ticket" --confirmar` | Apos migrations, cria o primeiro ADMIN global de forma transacional e auditada. |

Geracao/modelo usam somente a biblioteca padrao: Python 3.12 no host e
suficiente, sem instalar as dependencias backend. Tambem podem ser executados
na imagem Python/backend com diretorio de saida montado. O comando administrador
deve rodar na imagem backend da release, com ConfigMap/Secret ou env corretos.

O gerador cria 31 variaveis em `config.env` (18), `secrets.env` (12) e
`frontend.env` (1). Em dev cria tambem `.env` no diretorio de destino,
compativel com o Docker Compose local; o script nao grava no `.env` da raiz. O
`.env` da raiz do repositorio nao e exclusivo de dev: o Compose o carrega
automaticamente quando nenhum `--env-file` e informado. Use-o apenas por
convencao em dev e passe os arquivos do ambiente explicitamente nos comandos.

Use `config.env` como ConfigMap e `secrets.env` como Secret nos generators
Kustomize `envs`. Para Docker Compose, passe os tres arquivos gerados com
`--env-file`, na ordem `config.env`, `secrets.env`, `frontend.env`; confirme
que `docker compose --help` mostra `--env-file stringArray`. `frontend.env`
fornece `NEXT_PUBLIC_API_BASE_URL` para o build do frontend. Nenhum desses
arquivos e um script para `source`/`eval`.
O Compose interpreta `$NOME` em valores nao protegidos de arquivos `--env-file`.
Se algum segredo tiver `$` literal, use uma copia exclusiva para Compose e
coloque esse valor entre aspas simples; mantenha os arquivos originais sem
aspas para Kustomize.

### Onde definir cada variavel gerada

Os nomes abaixo sao exatamente as chaves dos arquivos de saida do gerador.
As listas separam as configuracoes publicas, os segredos e a URL usada pelo
frontend:

| Arquivo | Variaveis | Uso |
| --- | --- | --- |
| `config.env` | `APP_ENV`, `AUTH_DISABLED_FOR_TESTS`, `CORS_ORIGINS`, `DEV_ADMIN_ENABLED`, `GOVBR_AUTHENTICATION_URL`, `GOVBR_AUTHORIZE_URL`, `GOVBR_DEV_LOGIN`, `GOVBR_REDIRECT_URI`, `GOVBR_TOKEN_URL`, `GOVBR_USERINFO_URL`, `MEILISEARCH_URL`, `MONGODB_DATABASE`, `PUBLIC_APP_URL`, `S3_BUCKET`, `S3_ENDPOINT_URL`, `S3_FORCE_PATH_STYLE`, `S3_REGION`, `SESSION_COOKIE_SECURE` | Configuracao nao secreta do backend e URLs do CyberArk. |
| `secrets.env` | `APP_SESSION_SECRET`, `DATABASE_URL`, `GOVBR_APPKEY`, `GOVBR_CLIENT_ID`, `GOVBR_CLIENT_SECRET`, `GOVBR_CUSTOMER_ID`, `GOVBR_USERNAME`, `MEILISEARCH_API_KEY`, `MONGODB_URL`, `REDIS_URL`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | Credenciais, URLs com credenciais e chaves; proteger como Secret. |
| `frontend.env` | `NEXT_PUBLIC_API_BASE_URL` | URL da API publica, passada ao build do frontend. |

No JSON de entrada do `gerar-config`, informe `API_BASE_URL` (URL da API
terminando em `/api/v1`): o gerador nao a grava diretamente; deriva dela
`GOVBR_REDIRECT_URI` em `config.env` e `NEXT_PUBLIC_API_BASE_URL` em
`frontend.env`. Tambem deriva `CORS_ORIGINS` de `PUBLIC_APP_URL` e
`SESSION_COOKIE_SECURE` do protocolo da API. `APP_ENV`, `GOVBR_DEV_LOGIN`,
`DEV_ADMIN_ENABLED` e `AUTH_DISABLED_FOR_TESTS` sao preenchidos pelo gerador,
nao precisam ser adicionados ao JSON de entrada. `APP_SESSION_SECRET` e
opcional na entrada; se omitido, e gerado aleatoriamente e escrito somente
em `secrets.env`.

Na homologacao CyberArk, a identidade e obtida sempre pelo endpoint
`GOVBR_USERINFO_URL`. As configuracoes de token e UserInfo ficam em
`config.env`:

```dotenv
GOVBR_TOKEN_URL=https://hml-prodesp.id.cyberark.cloud/OAuth2/Token/apesp_hml
GOVBR_USERINFO_URL=https://hml-prodesp.id.cyberark.cloud/OAuth2/UserInfo/apesp_hml
```

O `GOVBR_CLIENT_ID`, `GOVBR_CLIENT_SECRET`, `GOVBR_APPKEY`,
`GOVBR_CUSTOMER_ID` e `GOVBR_USERNAME` ficam em `secrets.env`.

`config.env` e `secrets.env` sao arquivos gerados. Altere os valores no JSON
privado de entrada e gere um novo diretorio de configuracao; nao reutilize nem
sobrescreva arquivos ativos inadvertidamente. O segredo de sessao e aleatorio
e nao e impresso.

O destino precisa ser novo; o script nunca sobrescreve uma instalacao existente
nem rotaciona segredos ao reexecutar. Se uma gravacao falhar, preserve/revise
os arquivos parciais privados e escolha outro destino. Em POSIX, diretorio 0700
e arquivos 0600; no Windows, restrinja a ACL ao operador e SYSTEM. Use `.local/`
ou um cofre/workspace protegido. Nao envie JSON, envs, CPF ou secrets ao Git/CI.

## Desenvolvimento sem Gov.br

Comandos a partir de `thor_pesquisador`, usando o Compose local HTTP:

```bash
python backend/app/scripts/configurar_sistema.py gerar-config --ambiente dev --destino .local/dev-inicial
docker compose --env-file .local/dev-inicial/.env --profile storage up -d --build minio backend frontend index_worker export_worker import_worker
docker compose --env-file .local/dev-inicial/.env exec backend python -m app.scripts.init_storage
docker compose --env-file .local/dev-inicial/.env exec backend python -m app.scripts.configurar_sistema administrador --ambiente dev --local --operador "Operador local / DEV-001" --confirmar
```

Se o S3 ainda estiver iniciando, aguarde sua disponibilidade e repita somente
`init_storage`; o comando e idempotente e mantem o bucket privado.
Abra http://localhost:3000/login e clique em Entrar em desenvolvimento.
`--local` prepara a mesma conta reservada `desenvolvimento` usada pelo login
local; nao cria sessao, senha ou uma pessoa com CPF real. Exige APP_ENV=dev,
GOVBR_DEV_LOGIN=true e DEV_ADMIN_ENABLED=true. A retencao nao e ligada pelo
comando acima; depende de revisao das politicas.

Esses comandos sao para instalacao nova. Nao os execute sobre o perfil HTTPS
existente sem planejar a mudanca de origem/segredo: o novo `.env` e separado e
nao substitui o atual. Para manter HTTPS local, siga `docs/govbr_local.md` e
execute apenas `administrador --local` no backend desse perfil ja configurado.
Personalizar URLs de dev exige ajustar tambem proxy/build; o Compose base tem
hosts internos de dependencia fixos. Ele nao deve ser usado para homolog/prod.

## Homologacao e Producao

Use ambiente/dados/credenciais separados. Gere o modelo no host e preencha-o
em arquivo privado; os placeholders nao sao aceitos na geracao operacional.
O exemplo Bash aplica umask antes de criar arquivos de entrada:

```bash
umask 077
mkdir -p .local
python backend/app/scripts/configurar_sistema.py modelo --ambiente homolog > .local/entrada-homolog.json
# Preencher o JSON com dominios e credenciais reais usando editor/cofre seguro.
python backend/app/scripts/configurar_sistema.py gerar-config --ambiente homolog --entrada .local/entrada-homolog.json --destino .local/config-homolog
```

Para producao, repita com `--ambiente prod`, arquivo `entrada-prod.json` e
outro destino `config-prod`; nao reutilize os segredos da homologacao.
Opcionalmente inclua `APP_SESSION_SECRET` no JSON para reutilizar um segredo
institucional existente (>=32 caracteres), evitando rotacao nao planejada.
`--entrada -` permite receber o JSON por stdin de um cofre sem valores em args.

| Configuracao gerada | dev | homolog | prod |
| --- | --- | --- | --- |
| APP_ENV | dev | homolog | prod |
| Login/admin local | habilitados | desabilitados | desabilitados |
| AUTH_DISABLED_FOR_TESTS | false | false | false |
| Cookie Secure | conforme HTTPS da API | conforme HTTPS da API | true |
| Provedor CyberArk | homologacao | homologacao | producao |
| Portal/API | HTTP local permitido | HTTP ou HTTPS | HTTPS obrigatorio |

Em homologacao, HTTP e aceito para o portal e a API. Quando a API usar HTTP,
`SESSION_COOKIE_SECURE=false` e necessario para que o navegador envie o cookie
de sessao; use HTTPS sempre que disponivel. Producao exige HTTPS no portal e
callback e cookie Secure.

O gerador e o backend recusam o host de homologacao
`hml-prodesp.id.cyberark.cloud` (incluindo seus subdominios) quando `APP_ENV=prod`.
Configure explicitamente os endpoints autorizados para producao; o bloqueio
do host de HML nao substitui a validacao institucional do provedor configurado.
Fora de desenvolvimento, as URLs PostgreSQL e MongoDB exigem usuario e senha.

Confirme junto ao administrador Asper/CyberArk os endpoints autorizados,
credenciais, callback registrado e identificadores por ambiente. O script nao
envia credenciais nem autentica contra o provedor ao gerar arquivos. Em
homologacao, o modelo usa o endpoint CyberArk `/run` e endpoints OAuth2
especificos de homologacao, incluindo `/OAuth2/Authorize/apesp_hml`; em
producao, substitua os placeholders pelos enderecos e credenciais fornecidos
para esse ambiente. O fluxo retorna primeiro do `/run` para a callback, que
inicia `/OAuth2/Authorize/` com `response_type=code`, `client_id`,
`redirect_uri`, `scope=openid` e `state`; a callback recebe entao `code` e
`state` para a troca segura do codigo.

Associe `config.env` e `secrets.env` ao overlay privado do ambiente, como
documentado no README. O REDIS_URL fica no Secret mesmo quando nao tem senha;
nao o duplique no ConfigMap personalizado. Use o valor de `frontend.env` no
build. Configure DNS/Routes/TLS e registre o callback gerado no CyberArk.
Provisione dependencias e bucket privado pela infraestrutura institucional;
o script exige URLs PostgreSQL/Mongo autenticadas, mas nao testa sua conexao,
certificados, permissao de bucket ou validade das credenciais.

Execute primeiro o Job Alembic da mesma release, ate head. O bootstrap recusa
schema defasado e nao executa migrations nem modifica perfis automaticamente.

## Administrador com CPF Real

Crie `.local/admin.json` protegido, substituindo todos os valores de exemplo:

```json
{
  "nome": "Nome completo do administrador autorizado",
  "username": "administrador.institucional",
  "cpf": "SUBSTITUIR_POR_CPF_REAL_VALIDO",
  "email": "administrador@instituicao.gov.br"
}
```

CPF e normalizado/validado pelo schema do CRUD; nome, username e email tambem
sao validados. Nao inclua senha, `govbr_sub`, permissoes ou campos extras.
O vinculo gov.br e confirmado somente pelo login real, nao pelo bootstrap.
Sem `--arquivo`, o comando solicita os dados em terminal interativo e oculta o
CPF; em automacao use arquivo/Secret ou `--arquivo -`, nunca CPF em argumentos.

No OKD, com a configuracao real aplicada e migration concluida, crie o Secret
temporario e uma copia de `deploy/jobs/bootstrap-admin.yaml` em `.local/`.
Na copia, substitua a imagem pela mesma imagem/tag backend da release e
configure imagePullSecret se necessario. O Job reutiliza ConfigMap/Secret
da aplicacao e recebe APP_ENV deles; nao tem atalho de login ou ServiceAccount token.

```bash
set -euo pipefail
export NS=thor-pesquisador-homolog
oc -n "$NS" create secret generic thor-pesquisador-bootstrap-admin --from-file=admin.json=.local/admin.json --from-literal=operador="Nome do operador / CHG-001"
BOOTSTRAP=$(oc -n "$NS" create -f .local/bootstrap-admin.yaml -o name)
oc -n "$NS" wait --for=condition=complete "$BOOTSTRAP" --timeout=360s
oc -n "$NS" logs "$BOOTSTRAP"
# Somente apos confirmar a conclusao e guardar evidencia sem dados pessoais:
oc -n "$NS" delete secret thor-pesquisador-bootstrap-admin
```

Interrompa o procedimento se create/wait falhar; nao remova o Secret de um Job
ainda em execucao. Para prod, selecione o namespace de producao e a copia/tag
correta; os args `--ambiente $(APP_ENV)` sao expandidos pelo Kubernetes.
O Secret temporario nao faz parte do overlay nem deve permanecer como acesso
de bootstrap permanente. O Job e manual, backoffLimit=0 e TTL de 24h.
Depois, o administrador entra pelo gov.br e administra pessoas/perfis/acessos
pelos CRUDs; nenhuma sessao administrativa e fabricada pelo script.

Se a API ja estiver rodando, o mesmo comando pode ser executado no container
backend com stdin vindo do arquivo privado (Bash/runner):

```bash
oc -n "$NS" exec -i deployment/thor-pesquisador-backend -- python -m app.scripts.configurar_sistema administrador --ambiente homolog --arquivo - --operador "Nome do operador / CHG-001" --confirmar < .local/admin.json
```

Em producao troque tambem `--ambiente homolog` por `--ambiente prod`.
Quando usar `exec -it` sem --arquivo, responda ao formulario interativo; nao
misture `-t` com entrada de arquivo. Nao habilite flags dev para executar o script.

### Recuperar HML com a conta reservada de desenvolvimento

Use este procedimento somente quando o banco de HML tiver como unico ADMIN
global ativo a conta reservada `desenvolvimento` (`cpf` e `govbr_sub` iguais a
`00000000000`), sem vinculo gov.br utilizavel. O comando recusa qualquer outro
ADMIN ativo, mais de um acesso ADMIN global, perfil ADMIN alterado, identidade
conflitante ou migration pendente. Ele nao habilita login de desenvolvimento.

Antes, confirme que o Compose ativo e o banco sao os de HML e faca um backup
protegido do PostgreSQL. Crie `.local/admin.json` com os dados reais do
administrador autorizado, com permissao restrita (`chmod 600 .local/admin.json`).
Depois que a alteracao estiver no checkout HML, reconstrua somente o backend
com as mesmas opcoes `-f`/`--env-file` usadas para iniciar esse Compose:

```bash
docker compose up -d --build --no-deps backend
docker compose exec -T backend python -m app.scripts.configurar_sistema recuperar-admin-hml --help
```

Confirme que o primeiro comando terminou e que o help do segundo mostra
`recuperar-admin-hml`. Entao, a partir da raiz desse checkout, execute:

```bash
docker compose exec -T backend python -m app.scripts.configurar_sistema recuperar-admin-hml --arquivo - --operador "Nome do operador / CHG-001" --confirmar < .local/admin.json
```

O comando cria ou reutiliza a conta real, concede ADMIN global, desativa a
conta reservada, revoga suas sessoes e registra os dois eventos de recuperacao
na mesma transacao. A conta antiga e mantida para historico; nao ha alteracao
manual de CPF ou `govbr_sub`. Nenhuma senha, sessao ou vinculo gov.br e criado.
O administrador deve entrar depois pelo gov.br usando o CPF cadastrado; o
vinculo ocorre no primeiro login real. Se o comando recusar, pare e revise o
estado do banco; nao tente corrigir com `UPDATE`/`DELETE` direto.

### Corrigir identidade ADMIN de HML antes do primeiro login

Se o administrador provisionado pela recuperacao acima nao consegue autenticar
porque a identidade informada nao esta cadastrada no provedor de HML, primeiro
escolha uma pessoa autorizada que tenha acesso gov.br/CyberArk habilitado nesse
ambiente. O sistema nao pode criar nem contornar cadastro no provedor.

Esse comando adicional so substitui o unico ADMIN global ativo quando ele ainda
nao tem `govbr_sub` e a auditoria comprova que foi criado pelo comando
`recuperar-admin-hml`. Se a pessoa ja fez login e vinculou a conta, se houver
outro ADMIN ou se a origem nao puder ser comprovada, o comando recusa a
operacao; nesse caso use o CRUD com um administrador acessivel ou trate a
recuperacao como mudanca operacional revisada, sem SQL manual.

Depois de atualizar o backend para a versao que contem o comando, fazer backup
protegido e criar `.local/admin.json` com a identidade autorizada, execute:

```bash
docker compose exec -T backend python -m app.scripts.configurar_sistema corrigir-admin-hml-nao-vinculado --arquivo - --operador "Nome do operador / CHG-002" --confirmar --identidade-hml-confirmada < .local/admin.json
```

O comando cria ou reutiliza a conta de destino, concede ADMIN global,
desativa a conta anterior, revoga as sessoes dela e registra a troca na
auditoria, tudo na mesma transacao. A conta anterior fica preservada para
historico; nenhuma senha, sessao ou vinculacao e fabricada. Use a flag
`--identidade-hml-confirmada` somente depois de confirmar que a pessoa de
destino esta autorizada e cadastrada no provedor de HML. O novo administrador
deve entrar pelo provedor real de HML para vincular o CPF.

## Garantias e Limites

- APP_ENV precisa coincidir com --ambiente; Settings e endpoints gov.br sao
  revalidados antes da gravacao. Local somente em dev com opt-in explicito.
- Lock administrativo existente serializa o bootstrap com alteracoes de
  concessoes. Usuario e concessao ADMIN global sao gravados na mesma transacao
  que o evento CONFIGURACAO_INICIAL_ADMIN na auditoria existente.
- O evento identifica o operador de infraestrutura informado, nao finge uma
  sessao do usuario novo. Logs/resultados nao imprimem CPF, email ou segredo.
- Reexecucao para a mesma conta ja ADMIN retorna ja_configurado, sem duplicar
  auditoria/concessao nem alterar nome/email/CPF. Conta existente consistente
  pode receber o primeiro ADMIN se ainda nao houver administrador ativo.
- Outro administrador ativo impede o bootstrap normal; use o CRUD quando houver
  um administrador acessivel ou o procedimento restrito de recuperacao HML
  acima quando a unica conta ativa for a conta reservada de desenvolvimento.
  A correcao da identidade so e permitida antes do primeiro vinculo e quando a
  conta foi provisionada pela recuperacao registrada em auditoria.
  Usuarios bloqueados/excluidos, colisao CPF/username/email, vinculo inconsistente
  ou perfil ADMIN inativo/alterado sao recusados, sem reparo silencioso.
- Nao redefine senha, nao reativa contas, nao emite sessao, nao cria massa,
  nao publica instrumentos/registros, nao executa retencao e nao apaga historico.
- O script nao e API publica. Restrinja exec/Jobs, cofre e credenciais de banco
  aos operadores autorizados. Nao o execute automaticamente a cada startup.

## Testes

Somente bancos isolados do Compose de testes:

```bash
docker compose -f docker-compose.test.yml up -d backend
docker compose -f docker-compose.test.yml exec -T backend python -m pytest -q -p no:cacheprovider app/tests/test_configuracao_inicial.py app/tests/functional/test_bootstrap_inicial.py
```

Os resultados historicos abaixo antecedem o comando de recuperacao HML e nao
validam essa alteracao. Reexecute os testes focados acima em Compose isolado
antes de publicar a nova release.
O .env tambem foi validado em processo real de container com caracteres especiais
sinteticos. Overlays homolog/prod e Job foram validados localmente, sem aplicar
recursos. Nao equivale a rollout no cluster ou login gov.br real.
