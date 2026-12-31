
# Thor Pesquisador - Diretrizes de Desenvolvimento

## 1. Objetivo

Manter a evolucao organizada do Thor Pesquisador, preservando sua arquitetura, funcionalidades existentes, qualidade do codigo e sustentabilidade tecnica.

As diretrizes globais do Codex tambem devem ser observadas.

## 2. Contextualizacao do projeto

Antes de iniciar uma tarefa:

- Identifique o componente diretamente relacionado a solicitacao.
- Consulte o estado atual do projeto, quando necessario.
- Consulte a documentacao arquitetural apenas quando pertinente.
- Leia somente a especificacao relacionada a funcionalidade solicitada.
- Utilize buscas direcionadas para localizar os arquivos relevantes.
- Nao realize uma nova analise completa do sistema a cada tarefa.

## 3. Documentacao de referencia

Quando existentes, utilize os seguintes documentos:

- README.md: apresentacao e execucao do sistema.
- docs/ARCHITECTURE.md: arquitetura e componentes.
- docs/PROJECT_STATE.md: estado atual do desenvolvimento.
- docs/DECISIONS.md: decisoes arquiteturais.
- docs/TASKS.md: tarefas pendentes.
- docs/specifications/: especificacoes funcionais.

Esses documentos devem ser consultados sob demanda.

Nao carregue toda a documentacao do projeto automaticamente.

## 4. Arquitetura e implementacao

- Preserve a arquitetura tecnologica existente.
- Respeite a separacao de responsabilidades entre componentes.
- Reutilize servicos, funcoes e componentes existentes.
- Preserve os contratos das interfaces e APIs existentes.
- Mantenha a compatibilidade com as funcionalidades implementadas.
- Nao introduza novas dependencias sem justificativa tecnica.
- Nao realize migracoes tecnologicas sem autorizacao.
- Preserve a compatibilidade com os ambientes suportados pelo projeto.

## 5. Inteligencia artificial

Quando a tarefa envolver recursos de inteligencia artificial:

- Preserve a separacao entre regras de negocio e integracoes com modelos.
- Evite vincular desnecessariamente o sistema a um unico fornecedor.
- Evite chamadas redundantes a modelos de linguagem.
- Envie aos modelos apenas o contexto necessario.
- Utilize cache quando adequado.
- Considere o custo computacional das implementacoes.
- Utilize mocks nos testes de integracoes com modelos, quando possivel.
- Nao execute chamadas pagas durante testes sem necessidade ou autorizacao.

## 6. Dados e seguranca

- Preserve a integridade dos dados existentes.
- Nao execute operacoes destrutivas sem autorizacao.
- Nao utilize dados reais quando dados sinteticos forem suficientes para testes.
- Nao exponha credenciais ou informacoes sensiveis.
- Evite carregar integralmente grandes conjuntos de dados.
- Preserve os mecanismos existentes de autenticacao e autorizacao.

## 7. Interface do usuario

- Preserve a identidade visual existente.
- Reutilize componentes de interface.
- Mantenha consistencia entre telas e funcionalidades.
- Evite alteracoes visuais nao relacionadas a tarefa.
- Preserve os recursos de acessibilidade existentes.

## 8. Validacao

- Execute os testes diretamente relacionados a funcionalidade.
- Valide integracoes afetadas pela alteracao.
- Verifique possiveis regressoes.
- Registre falhas e limitacoes identificadas.
- Nao altere testes apenas para obter resultados positivos.

## 9. Atualizacao da documentacao

Quando houver mudanca relevante:

- Atualize pontualmente docs/PROJECT_STATE.md.
- Registre decisoes arquiteturais relevantes em docs/DECISIONS.md.
- Atualize especificacoes diretamente afetadas.
- Registre tarefas pendentes em docs/TASKS.md.

Nao reescreva integralmente documentos para registrar pequenas alteracoes.
Nao crie documentacao redundante.

## 10. Criterios de conclusao

Uma tarefa sera considerada concluida quando:

- A funcionalidade solicitada estiver implementada.
- Os criterios de aceitacao forem atendidos.
- Os testes pertinentes forem executados.
- As funcionalidades existentes forem preservadas.
- A documentacao afetada estiver atualizada, quando necessario.

Apos atender esses criterios, apresente um resumo conciso e encerre a execucao.
