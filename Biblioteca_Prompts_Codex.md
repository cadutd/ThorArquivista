# Biblioteca de prompts reutilizáveis para o Codex

Versão 1.0 | Família Thor

Copie apenas o modelo pertinente à tarefa e preencha os campos entre colchetes. As regras permanentes devem permanecer nos arquivos AGENTS.md global e do projeto. Não carregue esta biblioteca inteira no contexto do Codex.

## 1. Nova funcionalidade

**Esforço sugerido:** Medium.

```markdown
# Nova funcionalidade
Objetivo: [funcionalidade e finalidade]
Escopo: [componentes envolvidos]
Referência: [especificação ou arquivos, se conhecidos]
Requisitos: [comportamentos esperados]
Critérios de aceitação: [resultados verificáveis]

Observe os AGENTS.md. Localize os componentes por buscas direcionadas. Preserve a arquitetura e reutilize componentes existentes. Não implemente melhorias fora do escopo. Execute testes pertinentes e atualize pontualmente a documentação afetada.

Ao concluir, informe alterações, arquivos modificados, testes e pendências. Encerre quando os critérios forem atendidos.
```

## 2. Lista de correções e alterações

**Esforço sugerido:** Medium.

```markdown
# Correções e alterações
Objetivo: implementar os itens abaixo preservando as funcionalidades existentes.

1. [problema ou alteração; comportamento esperado; evidência]
2. [problema ou alteração; comportamento esperado; evidência]
3. [problema ou alteração; comportamento esperado; evidência]

Observe os AGENTS.md. Identifique dependências entre itens e agrupe os que afetam os mesmos componentes. Reutilize o contexto já obtido. Não refatore fora do escopo. Se um item estiver impedido, registre-o e prossiga com os demais itens independentes. Solicite decisão apenas quando necessária.

Execute testes direcionados e uma validação integrada quando pertinente, evitando repetições desnecessárias. Atualize a documentação afetada pontualmente.

Apresente uma tabela por item com situação (concluído, parcial ou impedido), alteração e validação. Informe arquivos modificados e pendências.
```

## 3. Investigação e correção de erro

**Esforço sugerido:** Medium; High para problemas complexos.

```markdown
# Investigação e correção de erro
Problema: [descrição]
Comportamento atual: [resultado observado]
Comportamento esperado: [resultado correto]
Reprodução: [passos]
Evidências: [trechos relevantes de logs ou mensagens]

Observe os AGENTS.md. Investigue inicialmente os componentes relacionados. Reproduza o erro quando possível e identifique sua causa antes de modificar código. Aplique a menor correção eficaz. Após duas tentativas malsucedidas sobre o mesmo problema, apresente diagnóstico e próximos passos antes de insistir.

Valide a correção e possíveis regressões. Informe causa confirmada ou hipótese ainda não comprovada, solução, arquivos, testes e pendências.
```

## 4. Alteração de interface

**Esforço sugerido:** Low ou Medium.

```markdown
# Alteração de interface
Tela/componente: [identificação]
Estado atual: [descrição]
Alterações desejadas: [lista]
Referência visual: [imagem ou arquivo, se houver]
Critérios de aceitação: [aparência, comportamento e resoluções relevantes]

Observe os AGENTS.md. Reutilize componentes e estilos existentes. Preserve identidade visual, acessibilidade e regras de negócio. Não altere APIs ou dependências sem necessidade. Valide estados relevantes da interface e informe o que não pôde ser verificado visualmente.

Resuma alterações, arquivos e testes.
```

## 5. Análise técnica

**Esforço sugerido:** Medium ou High.

```markdown
# Análise técnica
Questão: [problema ou decisão]
Escopo: [componentes]
Restrições: [tecnologias, compatibilidade, desempenho ou custo]
Alternativas conhecidas: [opcional]

Observe os AGENTS.md. Trabalhe em modo de análise, sem modificar arquivos. Consulte apenas evidências relevantes. Compare alternativas quanto a complexidade, manutenção, riscos, custo e compatibilidade. Distinga fatos verificados de hipóteses.

Entregue diagnóstico, alternativas, recomendação fundamentada e questões pendentes. Não implemente a solução.
```

## 6. Refatoração

**Esforço sugerido:** Medium ou High.

```markdown
# Refatoração
Alvo: [arquivo, módulo ou componente]
Problema estrutural: [descrição]
Objetivo: [melhoria pretendida]
Limites: [contratos e comportamentos que devem permanecer]

Observe os AGENTS.md. Identifique os consumidores do componente e os testes existentes. Preserve comportamento, contratos públicos e compatibilidade. Não misture novas funcionalidades com a refatoração. Evite abstrações desnecessárias. Faça alterações incrementais e valide os pontos afetados.

Informe melhorias, arquivos, testes e riscos residuais.
```

## 7. Revisão de segurança

**Esforço sugerido:** High.

```markdown
# Revisão de segurança
Escopo autorizado: [componentes ou alterações]
Preocupações: [autenticação, autorização, dados, dependências etc.]
Ambiente: [local ou teste]

Observe os AGENTS.md. Realize análise somente leitura. Não execute ataques, operações destrutivas ou testes em produção. Não exponha segredos. Verifique controles pertinentes, entradas, permissões, armazenamento e dependências. Diferencie vulnerabilidades comprovadas de suspeitas.

Apresente achados priorizados por gravidade, evidências, impacto e correção recomendada. Informe limitações. Não modifique código sem solicitação.
```

## 8. Atualização de documentação

**Esforço sugerido:** Low.

```markdown
# Atualização de documentação
Documento: [caminho]
Alteração a registrar: [descrição]
Referência: [código, decisão ou especificação]
Público-alvo: [desenvolvedor, usuário etc.]

Observe os AGENTS.md. Verifique apenas as fontes necessárias. Atualize as seções afetadas, preservando estrutura e estilo. Não invente funcionalidades nem reescreva o documento integralmente sem necessidade. Não altere código.

Informe seções modificadas e eventuais divergências encontradas.
```

## 9. Planejamento de implementação

**Esforço sugerido:** Medium ou High.

```markdown
# Planejamento de implementação
Objetivo: [resultado desejado]
Requisitos: [lista]
Restrições: [arquitetura, prazo, dependências]
Critérios de aceitação: [resultados verificáveis]

Observe os AGENTS.md. Consulte os componentes e documentos diretamente relacionados. Não modifique arquivos nem implemente código. Identifique dependências, riscos e decisões necessárias. Divida o trabalho em etapas pequenas e verificáveis, agrupando alterações relacionadas.

Entregue um plano objetivo com etapas, componentes prováveis, testes e critérios de conclusão. Destaque dúvidas que impedem a implementação.
```

## 10. Revisão de código

**Esforço sugerido:** Medium.

```markdown
# Revisão de código
Escopo: [diff, commit, branch ou arquivos]
Objetivo das alterações: [descrição]
Critérios: [correção, regressões, segurança, manutenção]

Observe os AGENTS.md. Analise primeiro o diff e consulte o código adjacente somente quando necessário. Priorize defeitos concretos e regressões, não preferências estilísticas. Não modifique arquivos nem crie commits. Execute testes direcionados se necessário e seguro.

Apresente achados por gravidade com arquivo, linha quando disponível, evidência, impacto e sugestão. Informe testes e limitações. Se não encontrar problemas, declare isso sem garantir ausência de defeitos.
```

## Recomendações de utilização

- Use uma sessão por objetivo coerente; agrupe pequenas correções relacionadas.
- Evite repetir no prompt as regras já presentes nos AGENTS.md.
- Informe caminhos e evidências relevantes quando conhecidos.
- Use Medium como ponto de partida, ajustando conforme complexidade e opções disponíveis no modelo.
- Os modelos de análise, planejamento, segurança e revisão são somente leitura por padrão.
- Não inclua credenciais, dados sensíveis ou logs integrais desnecessários.
- A economia de tokens depende da execução real, do cache e do modelo; estes modelos não garantem uma redução específica.
