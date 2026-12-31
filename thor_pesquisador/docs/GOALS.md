# Objetivos do projeto — Thor Pesquisador

- Revisão: 2026-12-31
- Versão do documento: 1.2
- Responsável pelo projeto: Carlos Eduardo Carvalho Amand
- Situação: diretrizes estratégicas validadas; detalhamento funcional e critérios de homologação a consolidar
- Padrão documental: Thor Development Standard (TDS) 1.0

## Prioridade imediata — primeira entrada em produção

A prioridade definida pelo responsável pelo projeto em 2026-12-31 é estabilizar, corrigir, validar e disponibilizar com segurança a versão já implementada, com escopo funcional delimitado e homologado. A primeira entrada em produção não depende da cobertura integral dos objetivos de longo prazo ou da substituição dos sistemas institucionais legados.

Os seis domínios críticos são:

1. Funcionamento integral do portal de pesquisa no escopo existente.
2. Gestão de instrumentos de pesquisa existentes, seus campos, configurações e fluxo editorial.
3. Gestão de registros dos instrumentos, incluindo validação, consulta, edição, objetos digitais e publicação conforme o escopo disponível.
4. Importação de registros de instrumentos de pesquisa, da seleção e mapeamento dos dados à validação, execução, acompanhamento, conciliação, tratamento de erros e retomada segura, nos formatos e modos existentes.
5. Configuração geral do sistema e inicialização institucional.
6. Usuários, permissões e acesso, incluindo autenticação institucional e proteção de conteúdo restrito.

O ciclo de estabilização inclui segurança, integridade, regressão, desempenho, recuperação, implantação e operação. A política de acesso vigente permanece válida. Recursos ausentes não passam automaticamente a integrar esta entrega: falhas e lacunas que impedem fluxos críticos exigem avaliação e correção aprovada; ampliações não essenciais ficam para o ciclo seguinte. Não se declara prontidão sem evidências, tratamento de bloqueadores e autorização explícita do responsável.

Os critérios de liberação da primeira versão estão em [plans/PRODUCTION_READINESS.md](plans/PRODUCTION_READINESS.md), e os marcos em [PLANS.md](PLANS.md). A visão, os objetivos específicos e os critérios CS-01 a CS-16 abaixo continuam como referência de evolução estratégica; não são todos pré-requisitos da primeira liberação operacional.

## Visão do produto

O Thor Pesquisador tem por finalidade constituir uma plataforma de software livre, configurável e interoperável para a descrição arquivística, a catalogação de acervos, a gestão e publicação de instrumentos de pesquisa e a difusão de informações e objetos digitais custodiados por instituições de arquivo e outras instituições de memória.

O sistema deverá reunir, em uma única plataforma, as capacidades necessárias para substituir as soluções institucionais utilizadas na descrição arquivística multinível, na publicação de instrumentos de pesquisa e na organização, catalogação, difusão e consulta de coleções digitais. A substituição deverá ser funcional e acompanhada de meios de migração, interoperabilidade e validação dos dados, não consistindo na reprodução de interfaces ou arquiteturas de outras aplicações.

A plataforma deverá permitir a representação de fundos arquivísticos, coleções, conjuntos documentais e bases temáticas de diferentes naturezas e graus de complexidade, sem exigir o desenvolvimento de uma aplicação específica para cada acervo. Deverá preservar a distinção entre fundos constituídos organicamente, coleções reunidas intencionalmente e agregações temáticas, bem como os vínculos de proveniência, organicidade e contexto documental.

O produto compreenderá uma área interna destinada à administração, descrição, catalogação, curadoria, revisão e publicação, e um portal institucional de pesquisa e difusão, permitindo a descoberta dos instrumentos e o acesso às descrições, registros e representações digitais autorizados.

O Arquivo Público do Estado de São Paulo (APESP) constitui o contexto inicial de referência, sem restringir a adoção da plataforma por outras instituições custodiadoras.

### Problema a ser resolvido

A utilização de aplicações distintas para descrição arquivística, gestão de coleções digitais, publicação de instrumentos de pesquisa e disponibilização de bases temáticas pode resultar em fragmentação das informações, duplicidade de registros, dificuldades de integração, custos de manutenção e experiências de pesquisa inconsistentes.

Busca-se superar essa fragmentação por meio de uma plataforma comum, capaz de atender tanto às particularidades da descrição arquivística contextual e hierárquica quanto aos requisitos de catalogação flexível e exploração de coleções heterogêneas, proporcionando maior autonomia tecnológica e ampliação do acesso à informação.

### Público-alvo

- Instituições arquivísticas públicas e privadas, museus, centros de documentação e outras instituições de memória e custódia de acervos.
- Arquivistas, documentalistas, catalogadores, curadores e equipes responsáveis pela descrição, gestão e difusão de acervos.
- Administradores, responsáveis pela configuração institucional, segurança e operação do sistema.
- Pesquisadores, consulentes internos e externos e cidadãos interessados no acesso aos acervos.

## Objetivos

### Geral

Desenvolver uma plataforma de software livre capaz de prover, de forma integrada, a descrição arquivística, a catalogação de coleções, a gestão e publicação de instrumentos de pesquisa de fundos arquivísticos e coleções e a disponibilização de informações e representações digitais para consulta, com cobertura funcional suficiente para substituir as soluções institucionais dedicadas a essas atividades, promovendo autonomia tecnológica, interoperabilidade e ampliação do acesso à informação.

### Específicos

- OE-01 — Representar fundos, coleções, seções, séries, subséries, dossiês, processos, itens documentais e demais unidades de descrição, em estruturas hierárquicas e relacionais que preservem o contexto arquivístico.
- OE-02 — Permitir a criação e configuração de instrumentos de pesquisa e coleções com campos, formulários, metadados, regras de validação e formas de apresentação adequados à natureza do acervo.
- OE-03 — Apoiar a descrição normalizada e a gestão de registros de autoridade, entidades produtoras e custodiadoras, funções, vocabulários controlados e pontos de acesso.
- OE-04 — Apoiar o cadastro, edição individual e em lote, importação, mapeamento, validação e qualificação de registros, reutilizando bases existentes, a exemplo da Base Temática Migrantes.
- OE-05 — Elaborar, gerar, incorporar, revisar, versionar e publicar instrumentos de pesquisa de fundos e coleções, incluindo guias, inventários, catálogos e índices, em formatos navegáveis e, quando aplicável, em documentos para download e impressão.
- OE-06 — Organizar a curadoria e o fluxo editorial de descrições, registros e instrumentos de pesquisa, separando conteúdos em elaboração das versões aprovadas e publicadas.
- OE-07 — Proporcionar descoberta de acervos, busca simples e avançada, pesquisa facetada, navegação hierárquica, filtros, ordenação e visualizações adequadas à natureza dos materiais.
- OE-08 — Permitir a vinculação, gestão e disponibilização de representações digitais e seus metadados, respeitando direitos, condições de acesso e relações com as unidades descritas.
- OE-09 — Gerenciar usuários, grupos, permissões, visibilidade e restrições, garantindo que a divulgação ocorra de acordo com as políticas institucionais.
- OE-10 — Favorecer a rastreabilidade, o controle de qualidade e a auditoria das ações de administração, descrição, curadoria, revisão, publicação e acesso.
- OE-11 — Permitir a configuração da identidade institucional, do portal e das formas de apresentação das coleções, incluindo páginas temáticas e exposições digitais.
- OE-12 — Prover mecanismos de migração, importação, exportação, intercâmbio e integração com outros sistemas, preservando identificadores, metadados, relacionamentos e estruturas hierárquicas.
- OE-13 — Promover autonomia tecnológica, sustentabilidade do desenvolvimento, documentação, acessibilidade, padrões abertos e evolução modular da plataforma.

## Escopo

As capacidades abaixo constituem o escopo-alvo do produto. Não representam declaração de que as funcionalidades já estão implementadas. As especificações detalhadas, regras de negócio e critérios de aceite deverão ser registradas em docs/specifications/; a situação efetiva deverá constar em PROJECT_STATE.md.

### 1. Descrição arquivística e estruturas de acervo

- Cadastro e gestão de fundos, coleções, conjuntos documentais e bases temáticas, com identificação de suas diferentes naturezas.
- Descrição do geral para o particular, em múltiplos níveis configuráveis, incluindo criação, edição, reorganização e navegação na hierarquia.
- Vínculos entre níveis de descrição, produtores, custodiadores, funções, unidades relacionadas e documentos digitais; representação de relações transversais sem alterar a proveniência.
- Modelos descritivos compatíveis com normas arquivísticas aplicáveis, contemplando identificação, contexto, conteúdo e estrutura, condições de acesso e uso, fontes relacionadas, notas, controle da descrição e pontos de acesso.
- Controle de códigos de referência, identificadores estáveis e alternativos, datas-limite, dimensão e suporte, história arquivística, avaliação e organização, quando pertinentes à descrição.
- Registro ou vinculação de informações de ingresso, baixa, doação, localização física e custódia necessárias à identificação e contextualização do acervo, sem assumir a operação integral de admissão, eliminação ou armazenamento preservacional.

### 2. Registros de autoridade e vocabulários

- Cadastro e manutenção de pessoas, famílias, entidades coletivas, instituições custodiadoras e funções, com identificação, formas autorizadas e variantes de nomes, contexto histórico e relações.
- Associação das autoridades aos produtores, autores, titulares de direitos e outros agentes, distinguindo seus papéis no contexto documental.
- Gestão de assuntos, locais, gêneros e tipos documentais, taxonomias e vocabulários controlados, incluindo hierarquias de termos, variantes, equivalências e reutilização entre acervos.
- Utilização dos registros de autoridade e termos como pontos de acesso e mecanismos de navegação e recuperação de informações.

### 3. Catalogação flexível e gestão de coleções

- Criação de coleções digitais ou referências a objetos físicos e de conjuntos temáticos, com modelos de metadados reutilizáveis e configuráveis.
- Definição de campos tipados, obrigatoriedade, multiplicidade, validação, padrões de preenchimento, visibilidade, relacionamentos e filtros.
- Suporte a valores textuais, numéricos, datas, listas, taxonomias, referências, relações entre registros, campos compostos e dados geográficos, conforme a necessidade.
- Cadastro, edição, validação, atualização em lote, tratamento de duplicidades, histórico de alterações e manutenção da qualidade dos metadados.
- Reutilização de registros ou vínculos entre instrumentos e coleções sem criar duplicidades desnecessárias, preservando suas identidades e os contextos de origem.

### 4. Instrumentos de pesquisa e publicação

A publicação de instrumentos de pesquisa constitui uma função central do Thor Pesquisador. Um instrumento de pesquisa não deve ser tratado apenas como um formulário ou como uma coleção de registros. Deve ser possível representar o instrumento como um produto intelectual de acesso ao acervo, com identificação, abrangência, autoria, versão, data, contexto, estrutura e relações com as unidades descritas.

- Criar, organizar e publicar instrumentos de pesquisa relativos a um fundo, uma coleção, parte deles ou conjuntos relacionados, conforme sua finalidade e abrangência declarada.
- Suportar guias, inventários, catálogos e índices, assim como instrumentos de natureza temática ou outros tipos definidos pela instituição.
- Constituir instrumentos dinamicamente a partir de descrições arquivísticas, registros catalográficos e critérios de seleção, preservando a referência à estrutura e aos registros de origem.
- Incorporar instrumentos previamente produzidos, inclusive em formato digital, associando-os ao acervo correspondente.
- Publicar uma representação navegável no portal e gerar, disponibilizar ou substituir, por nova versão aprovada, documentos consolidados para consulta, download e impressão (PDF e formatos editáveis ou interoperáveis quando pertinentes).
- Permitir a identificação da edição publicada, do escopo, dos responsáveis e da data de publicação; sinalizar a necessidade de atualização de instrumentos derivados de descrições alteradas.
- Preservar a versão aprovada durante a elaboração de revisões e permitir retirada, substituição ou republicação controlada.
- Garantir que conteúdo não autorizado, rascunhos, campos privados e informações restritas não sejam expostos nos instrumentos publicados, inclusive em documentos gerados e exportações.

#### Modelo conceitual de elaboração e publicação dos instrumentos

O diagrama sintetiza as relações entre os acervos, a descrição arquivística multinível, a catalogação dos registros e o processo de elaboração, revisão e publicação dos instrumentos de pesquisa. Trata-se de uma visão conceitual, não de um modelo de dados ou de uma arquitetura técnica.

```mermaid
flowchart TD
    A["Fundos e coleções arquivísticas"]
    B["Descrição multinível<br/>Fundo, seção, série, dossiê e item documental"]
    C["Catalogação de registros<br/>Metadados, autoridades e objetos digitais"]
    D["Elaboração dos instrumentos de pesquisa"]
    E["Guia"]
    F["Inventário"]
    G["Catálogo"]
    H["Índice"]
    I["Revisão, aprovação e publicação"]
    J["Portal de pesquisa<br/>Instrumento navegável"]
    K["Documento publicado<br/>Download e impressão"]

    A --> B
    A --> C
    B --> D
    C --> D
    D --> E
    D --> F
    D --> G
    D --> H
    E --> I
    F --> I
    G --> I
    H --> I
    I --> J
    I --> K
```

A descrição e a catalogação fornecem informações para a elaboração dos instrumentos. Os tipos de instrumento apresentados são exemplos, não etapas sucessivas ou obrigatórias. As duas formas de disponibilização devem respeitar as regras de publicação, direitos e restrições de acesso.

### 5. Objetos digitais, direitos e acesso

- Vincular um ou mais objetos digitais, arquivos, anexos ou referências externas às unidades de descrição e aos registros de coleções.
- Apresentar, quando disponíveis e autorizadas, imagens, documentos textuais, áudio, vídeo e outros formatos de acesso, com visualizadores apropriados, miniaturas e representações derivadas.
- Registrar identificadores, metadados técnicos e descritivos necessários ao acesso, direitos, licenças de uso, condições de reprodução, restrições e vínculos com objetos de origem.
- Permitir, conforme autorização, visualização e download em níveis distintos; controlar o acesso a arquivos, miniaturas e derivados, inclusive por endereço direto.
- Favorecer a vinculação entre representações de acesso e documentos preservados em sistemas próprios, evitando tratar o repositório de acesso como substituto de um repositório de preservação digital confiável.

### 6. Pesquisa, descoberta e difusão

- Catálogo de fundos, coleções, bases temáticas e instrumentos publicados; busca transversal ou circunscrita a acervo, coleção, instrumento ou nível de descrição.
- Busca textual simples e avançada, combinação de critérios, filtros facetados configuráveis, intervalos de datas, ordenação e paginação.
- Recuperação por autoridades, produtores, instituições, funções, assuntos, lugares, tipos documentais e códigos de referência; pesquisa no conteúdo textual extraído quando disponível e permitido.
- Navegação hierárquica e contextual, visualização da posição da unidade no conjunto documental, acesso a registros relacionados e diferentes formas de apresentação, como lista, tabela e galeria.
- Endereços estáveis para referência e compartilhamento, seleção de resultados e exportação de referências ou registros autorizados.
- Portal institucional configurável, páginas de apresentação, destaques, exposições digitais e narrativas temáticas com referência aos registros de origem.
- Acessibilidade, responsividade e possibilidade de localização linguística dos elementos da interface e dos conteúdos, conforme a política institucional.

### 7. Curadoria, administração e governança

- Fluxo editorial com estados e responsabilidades definidos, revisão, aprovação, publicação, retirada e versionamento de conteúdo.
- Perfis e permissões de administração, descrição, catalogação, curadoria, revisão, publicação e consulta; controle por acervo, instrumento, registro, campo e objeto, quando aplicável.
- Catálogo limitado a conteúdos elegíveis e acesso à informação condicionado à classificação, visibilidade, direitos e política institucional.
- Rastreabilidade, auditoria, histórico, relatórios, acompanhamento de operações em lote, qualidade de dados e tratamento de erros.
- Configuração institucional, identidade visual, parâmetros do portal, formatos de apresentação e políticas de acesso.
- Possibilidade de submissão ou colaboração externa moderada, quando habilitada pela instituição, sem publicação automática de conteúdo não aprovado.

### 8. Migração e interoperabilidade

- Importação em lote de registros, estruturas hierárquicas, autoridades, taxonomias, metadados e referências a objetos digitais, com mapeamento configurável, validação prévia, relatórios de inconsistências e tratamento de duplicidades.
- Exportação de descrições, registros, instrumentos, autoridades e vocabulários em formatos documentados, preservando identificadores, relacionamentos, hierarquias e a expressividade dos metadados.
- Intercâmbio por CSV, JSON e XML e suporte, conforme especificação, a padrões de descrição e representação como EAD, EAC-CPF, Dublin Core, SKOS e JSON-LD.
- APIs documentadas para integração e serviços de coleta de metadados publicados, incluindo OAI-PMH, quando aplicável.
- Integração com sistemas de gestão e preservação da família Thor e outras soluções institucionais, sem impor a duplicação de responsabilidades ou o armazenamento de objetos originais desnecessariamente.
- Migração piloto, conciliação, validação de dados e aceitação pelos usuários antes da desativação de sistemas legados.

### Política de acesso

A configuração vigente documentada distingue descoberta anônima dos instrumentos elegíveis de consulta autenticada aos registros. Essa política deverá ser preservada enquanto não houver decisão institucional em contrário. Como capacidade estratégica, o sistema deverá admitir modalidades configuráveis de acesso público e autenticado, inclusive consulta anônima de descrições e representações digitais expressamente autorizadas, quando adotada pela instituição. Em nenhum caso a publicação ou a autenticação, isoladamente, deve dispensar a verificação das condições de acesso, direitos e restrições. A definição dos padrões e exceções por tipo de acervo deverá ser detalhada e homologada.

## Fora do escopo

- Executar integralmente as funções de um SIGAD, incluindo produção, tramitação, classificação e destinação de documentos correntes.
- Atuar como RDC-Arq ou substituir as funções de preservação digital de longo prazo, incluindo processamento preservacional de SIP e AIP, armazenamento arquivístico confiável, monitoramento de mídias e planejamento de preservação.
- Substituir os demais sistemas da família Thor destinados à gestão e à preservação dos acervos. A representação de contexto de custódia, localização ou ingresso para fins de descrição não equivale a assumir todo o processo operacional.
- Executar a digitalização física como função central ou realizar intervenções de conservação e restauração material.
- Disponibilizar irrestritamente informações privadas, sigilosas, não publicadas ou sujeitas a limitações de acesso e uso.
- Constituir uma plataforma genérica de pesquisa bibliográfica, geração de textos científicos ou automação de pesquisa acadêmica por agentes de IA.
- Reproduzir código, identidade visual ou arquitetura de outras aplicações como condição da substituição funcional.

## Requisitos estratégicos

- RE-01 — Software livre: observar a licença GNU AGPL-3.0-or-later vigente no projeto, preservar créditos de autoria e cumprir as obrigações de distribuição aplicáveis.
- RE-02 — Autonomia tecnológica: privilegiar padrões abertos, documentação, portabilidade e redução de dependências proprietárias evitáveis.
- RE-03 — Cobertura funcional: reunir as capacidades de descrição arquivística, gestão de coleções digitais, instrumentos de pesquisa, publicação e migração em nível suficiente para substituir as soluções legadas nos fluxos institucionais homologados.
- RE-04 — Aderência arquivística: respeitar proveniência, organicidade, contexto, distinção entre fundo e coleção, descrição multinível e relações entre unidades, com referência à NOBRADE, ISAD(G), ISAAR(CPF), ISDIAH e ISDF, considerando a evolução dos modelos de descrição e o Records in Contexts (RiC). Os perfis, versões e correspondências deverão ser especificados; não se declara conformidade já alcançada.
- RE-05 — Flexibilidade: criar novos instrumentos, esquemas de metadados, coleções, filtros e modelos de apresentação por configuração, sem alterações de código sempre que possível.
- RE-06 — Interoperabilidade e portabilidade: utilizar identificadores estáveis, formatos abertos, vocabulários, mapeamentos e contratos documentados; preservar hierarquias, contexto e relações nas migrações.
- RE-07 — Segurança e privacidade: aplicar autenticação e autorização proporcionais aos riscos, segregação entre conteúdo público e restrito, proteção de credenciais e observância das políticas institucionais e normas aplicáveis de acesso à informação e proteção de dados.
- RE-08 — Acessibilidade e usabilidade: promover acesso inclusivo, navegação contextual compreensível, interfaces consistentes e pesquisa eficiente.
- RE-09 — Escalabilidade e confiabilidade: suportar diferentes volumes de registros, objetos e operações em lote, com integridade, observabilidade, tratamento explícito de falhas e retomada quando aplicável. Metas quantitativas serão definidas por testes representativos.
- RE-10 — Sustentabilidade do desenvolvimento: aplicar TDS 1.0, testes proporcionais ao impacto, documentação seletiva, decisões registradas e evolução modular, sem comprometer a qualidade ou a segurança.
- RE-11 — Inteligência artificial: tratá-la como recurso complementar, sujeito a aprovação e avaliação, para apoiar recuperação e análise da informação, extração de texto ou enriquecimento de metadados, sem substituir a descrição validada por profissionais, a curadoria, as fontes documentais ou as regras de acesso. Não constitui condição de substituição funcional inicial.
- RE-12 — Adoção institucional: considerar prioritariamente as necessidades do APESP, permitindo a adoção por outras instituições, com configuração da identidade e políticas locais e possibilidade de integração entre sistemas independentes.

## Critérios de sucesso

A substituição funcional somente poderá ser considerada alcançada quando as capacidades essenciais forem especificadas, implementadas, testadas e homologadas em fluxos representativos. Não se presume que recursos descritos neste documento já existam. Metas quantitativas de capacidade, desempenho, disponibilidade, qualidade e acessibilidade deverão ser acordadas.

| ID | Resultado verificável | Forma de verificação |
|---|---|---|
| CS-01 | Um fundo e uma coleção são representados com distinção conceitual e estruturas descritivas apropriadas. | Criar unidades multinível, navegar pela hierarquia e validar contexto, códigos de referência e vínculos. |
| CS-02 | Autoridades, funções e vocabulários podem ser cadastrados, relacionados e reutilizados. | Vincular produtores e termos a diferentes descrições, localizar resultados e verificar relações. |
| CS-03 | Duas coleções com estruturas de metadados distintas são configuradas sem alterações no código-fonte. | Criar modelos, campos tipados, relacionamentos e facetas; cadastrar e consultar registros. |
| CS-04 | Uma base temática existente pode ser importada com conciliação, validação e tratamento explícito de exceções. | Executar importação representativa da Base Temática Migrantes ou massa equivalente, conferir quantidades e amostras. |
| CS-05 | Um instrumento de pesquisa de fundo ou coleção pode ser elaborado, versionado e publicado. | Gerar inventário ou catálogo a partir dos registros, publicar versão navegável e documento para download e verificar abrangência, autoria e vínculos. |
| CS-06 | Um instrumento preexistente pode ser incorporado e associado ao acervo correto. | Publicar arquivo autorizado, localizar pelo catálogo e acessar de acordo com a política de permissão. |
| CS-07 | Uma revisão em elaboração não substitui indevidamente a versão aprovada. | Demonstrar revisão, aprovação, publicação e retirada controlada, verificando rascunhos e histórico. |
| CS-08 | Pesquisadores recuperam conteúdos pertinentes por pesquisa simples, avançada, facetada e navegação contextual. | Testar consultas conhecidas, filtros combinados, resultados relacionados, ausência de resultados e escopo autorizado. |
| CS-09 | Representações digitais podem ser vinculadas, visualizadas e obtidas segundo seus direitos e permissões. | Validar amostras de imagem, documento textual e mídia audiovisual; testar visualização e download autorizado e negado. |
| CS-10 | Conteúdo não autorizado não é exposto por interfaces, resultados de busca, arquivos, derivados, APIs, índices ou exportações. | Executar testes positivos e negativos de autorização, acesso direto, publicação e retirada de acesso. |
| CS-11 | Informações autorizadas podem ser migradas e exportadas sem perda de identificadores, hierarquias, relações e metadados essenciais. | Executar migração piloto; conciliar contagens, referências, registros de autoridade, termos, arquivos e amostras; registrar divergências e aprovação. |
| CS-12 | Integrações e coleta de metadados respeitam contratos, formatos e políticas de acesso. | Validar exportações estruturadas, API e mecanismo de coleta representativos, incluindo restrições. |
| CS-13 | Operações relevantes são rastreáveis. | Verificar auditoria e histórico de ações de administração, curadoria, revisão e publicação. |
| CS-14 | A identidade institucional e a apresentação temática podem ser configuradas sem alteração do código. | Configurar outra identidade e publicar uma página ou exposição temática referenciando registros autorizados. |
| CS-15 | O produto pode ser instalado, operado e testado de forma reproduzível em volumes representativos. | Definir metas, executar testes de carga, validações de acessibilidade e procedimentos de DEVELOPMENT.md. |
| CS-16 | A plataforma atende aos fluxos institucionais necessários à substituição dos sistemas legados. | Homologar matriz de cobertura funcional, migrações piloto, critérios de aceite, continuidade de acesso e pendências; aprovar a transição antes da desativação. |

## Questões pendentes e próximos passos

1. Elaborar uma matriz de cobertura funcional e especificações por domínio, identificando os fluxos essenciais para a substituição institucional, funcionalidades existentes, lacunas e prioridades.
2. Definir os perfis de descrição, campos obrigatórios, níveis, regras de relacionamento, vocabulários e mapeamentos para normas e modelos de representação.
3. Detalhar os tipos de instrumentos de pesquisa, critérios de agregação, modelos de geração, formatos de publicação e relação com versões das descrições utilizadas.
4. Homologar a política de acesso, autenticação, permissões por nível de informação e eventual consulta anônima de registros e objetos autorizados.
5. Definir contratos e limites de responsabilidade das integrações com os sistemas da família Thor e sistemas externos, incluindo vínculos de acesso com documentos preservados.
6. Planejar a migração dos dados existentes, incluindo hierarquias, autoridades, taxonomias, objetos digitais, direitos, endereços de referência, validação e estratégia de transição.
7. Estabelecer volumes, desempenho, disponibilidade, recuperação, acessibilidade e testes de aceite representativos.
8. Definir as regras de curadoria, colaboração externa, direitos, privacidade, auditoria e retenção, assim como a estratégia de adoção por outras instituições.
9. Identificar oportunidades de aplicação complementar de IA sem comprometer os objetivos funcionais centrais.
10. Usar os objetivos e critérios deste documento para orientar ARCHITECTURE.md, PROJECT_STATE.md, DECISIONS.md, TASKS.md, PLANS.md e DEVELOPMENT.md, distinguindo a situação real das capacidades pretendidas.

## Referências de elaboração

- Histórico de conversas sobre o projeto e as diretrizes do TDS, incluindo trabalho de 12/11/2026 relacionado à importação CSV da Base Temática Migrantes, publicação, revisão e instrumentos.
- Documentação do próprio projeto: README.md, docs/instrumentos_portal.md e NOTICE.md.
- Levantamento funcional de documentação oficial de soluções de descrição arquivística, publicação de instrumentos de pesquisa e gestão de coleções digitais, consultada para identificar capacidades de referência em 30/12/2026.
- Premissas estratégicas validadas pelo responsável: adoção inicial pelo APESP com possibilidade de uso por outras instituições, integração sem duplicação funcional, IA complementar e ampliação da cobertura para substituição dos sistemas institucionais de descrição e difusão.

O levantamento não constitui auditoria de implementação nem certificação de conformidade normativa. A nomeação das soluções de referência foi omitida para manter o documento centrado nas capacidades e objetivos próprios do Thor Pesquisador.
