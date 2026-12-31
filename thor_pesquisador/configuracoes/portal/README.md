# Configurações do portal

Em **Configuração geral do sistema** (`/configuracao`), importe um JSON, confira a prévia e clique em
**Salvar configuração**. Importar ou enviar uma imagem não altera o portal antes
de salvar. O botão de exportação baixa a configuração persistida, incluindo as
imagens personalizadas das duas áreas; alterações ainda na prévia não são exportadas.

O nome da instituição é geral. As seções **Configuração do portal** e
**Configuração da área interna** possuem paletas, imagens e cabeçalhos próprios.
O logo substitui o ícone; ocultar o nome afeta apenas a marca no cabeçalho.
A imagem da área principal do portal fica atrás da busca. Na área interna,
ela forma uma faixa acima do conteúdo. O login utiliza a identidade da área de
destino: `next=/consulta...` usa o portal; o acesso à administração usa a área interna.

As dimensões padrão são as seguintes (largura × altura); o logo permite os limites descritos abaixo:

| Campo | Dimensões |
|---|---|
| Login | 1920 × 1080 px |
| Área principal | 1920 × 600 px |
| Cabeçalho | 1920 × 160 px |
| Logo | Recomendado 320 × 160 px; aceita original horizontal nos limites abaixo |
| Capa padrão | 960 × 540 px |

Apenas o logo permite dimensões nativas para preservar a marca institucional:
largura entre 64 e 2048 px, altura entre 32 e 512 px e largura maior ou igual
à altura. O limite de arquivo continua sendo 1 MiB. Os demais campos exigem
as dimensões exatas da tabela. O logo oficial baixado está em [assets](assets/README.md).

A validação ocorre no navegador e na API, inclusive na importação. Imagens já
salvas antes dessa mudança são preservadas, sem impedir mudanças de cores ou nome.
Ao substituí-las, o novo arquivo deve obedecer ao padrão. Cores de texto e fundo
do cabeçalho também exigem contraste mínimo de 4,5:1.

- `portal-atual.json`: configuração pública lida do ambiente local em 27/12/2026,
  antes desta alteração (Thor Pesquisador, versão 1).
- `portal-apesp.json`: nome do Arquivo Público do Estado de São Paulo e paleta
  extraída do [CSS do site do APESP](https://web.arquivoestado.sp.gov.br/web/assets/css/style.css),
  consultado em 27/12/2026: terracota `#9c441b`, azul escuro `#393f57`, cinza
  `#333333`, texto `#262626` e fundo branco. É uma adaptação do site publicado,
  não uma certificação de conformidade com manual de identidade visual.

Os dois arquivos mantêm as imagens originais do Thor (`null`). Nenhuma fotografia
ou marca do APESP foi copiada. Para personalizar, envie imagens nos campos de
login, portal e imagem padrão dos instrumentos. PNG, JPEG e WebP são aceitos,
com até 1 MiB por arquivo e 16 megapixels; a versão normalizada também deve
caber em 1 MiB. O servidor verifica o conteúdo e normaliza para PNG, removendo
metadados. SVG e endereços externos não são aceitos. As imagens são públicas.

O JSON é portátil: imagens personalizadas são incorporadas em base64, sem
dependência de links externos ou do armazenamento da instalação de origem.
O formato atual é `thor-sistema`, `versao_arquivo: 2`, com as duas identidades.
Os exemplos `thor-portal`, versão 1, continuam aceitos e preservam a identidade
interna e os novos campos de cabeçalho/logo que não existiam no arquivo antigo.
Ao importar, a tela
usa a versão da configuração carregada no destino para manter o controle de
concorrência; se outra pessoa salvar enquanto isso, recarregue antes de aplicar.

A migração `20261227_000019` adiciona o campo de imagens sem alterar as cores,
o nome ou as imagens originais. Reinicie com `dev.cmd` para reconstruir as imagens
Docker e aplicar a migração. A migração `20261230_000021` adiciona cabeçalho e
identidade interna sem alterar a identidade existente do portal.
O limite de importação é 16 MiB; cada imagem continua limitada a 1 MiB.
As permissões globais existentes `portal_configuracao_consultar/editar` passam
a controlar a tela geral; permissões restritas a um instrumento não dão acesso.
Os arquivos de exemplo não são aplicados automaticamente.

Para reproduzir os testes de navegador, gere as imagens sintéticas dentro do
backend com `python -m app.tests.gerar_imagens_identidade --destino /reports/images`.
O teste `frontend/tests/e2e/configuracao-sistema.smoke.cjs` recebe `BASE_URL`,
`API_URL`, `TEST_IMAGES` e exige `THOR_E2E_ISOLATED=true`. Utilize somente dados
de teste: ele salva configurações temporárias e restaura o estado ao terminar.
O ponto de entrada anterior `portal-configuracao.smoke.cjs` executa esse mesmo teste.
