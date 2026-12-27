# Configurações do portal

Em **Configuração do Portal**, importe um JSON, confira a prévia e clique em
**Salvar configuração**. Importar ou enviar uma imagem não altera o portal antes
de salvar. O botão de exportação baixa a configuração persistida, incluindo as
três imagens personalizadas; alterações ainda na prévia não são exportadas.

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
O campo `versao_arquivo` identifica o formato (atualmente 1). Ao importar, a tela
usa a versão da configuração carregada no destino para manter o controle de
concorrência; se outra pessoa salvar enquanto isso, recarregue antes de aplicar.

A migração `20261227_000019` adiciona o campo de imagens sem alterar as cores,
o nome ou as imagens originais. Reinicie com `dev.cmd` para reconstruir as imagens
Docker e aplicar a migração. Os arquivos de exemplo não são aplicados automaticamente.
