# ADR-005 — Nomenclatura: "Preparo" no lugar de "Produção", e nomes de cozinha nas fichas

| Campo | Valor |
|-------|-------|
| Status | Aceita (2026-12-30): trocas aceitas pelo usuário, inclusive na importação e "Situação" no lugar de "Status" ([acordo](../../tech-spec/ACORDO-REVISAO-FICHAS.md) §6) |
| Módulos | `inventory`, `tech-spec` (`recipes`), `production`, `purchasing`, `sales`, `stock-count`; `transactions` avaliado, sem troca |
| Substitui | Em parte a [ADR-002](./ADR-002-NOMENCLATURA-DE-INSUMOS-E-FICHAS.md): §2.2 (tipo "Produção" e coluna "Receita"), §2.4 ("Processo") e §2.5; e §3 no que toca o nome do grupo de sistema. Muda o **nome** do grupo da [ADR-003](./ADR-003-GRUPOS-DE-INSUMO.md) §2.4, não a regra |
| Specs | [Inventory 70](../../../specs/inventory/completed/SPEC-70-PREPARO-NAMING-INVENTORY.md), [Tech-spec 34](../../../specs/tech-spec/completed/SPEC-34-IMPORT-WORKBOOK-NAMING-TECH-SPEC.md) e [35](../../../specs/tech-spec/completed/SPEC-35-FRONT-NAMING-TECH-SPEC.md) |

> **Revisão (2026-12-31), aprovada pelo usuário, ainda não implementada ([acordo da remodelagem de vendas](../../sales/ACORDO-REMODELAGEM-VENDAS.md) 258):** em Vendas, "receita" sai também como faturamento. Passa a ser **"Faturamento"** em tudo, e "Cobertura da receita" vira **"Faturamento com ficha ou revenda"**, em Vendas e na Contagem. Revê a linha "Receita (a ficha)" da §2.1, no que diz de Vendas, e a última linha da §2.2. O filtro de tipo de Vendas, que ainda dizia "Bruto", passa a "Comprado".

## 1. Contexto

A ADR-002 deixou "Produção" com três sentidos (a ordem, o tipo de ficha e o "processo" da Nova Produção) e previu uma próxima revisão (§5.2). Na prática a tela já mistura: a aba diz "Produção", o rodapé "preparos", a busca de ordens "preparo", a Nova Produção "processo", o subtítulo "preparações" e o relatório da contagem "sub-receita".

## 2. Decisão

1. **Preparo** é a ficha do que a cozinha faz e guarda. **Produção** é só o ato e a ordem de produzir.
2. **O preparo (ficha) gera um insumo produzido (estoque).** "Comprado" e "Produzido" continuam: dizem de onde o insumo veio, e não competem com "Preparo".
3. O grupo de sistema do Estoque passa a se chamar **"Preparos"**, no banco. "Produção" e "Preparos" ficam reservados.
4. Troca que toca o Estoque sai no mesmo PR nos dois lados.

### 2.1. Tabela de trocas

"—" = o termo não aparece ali.

| Termo antigo | Novo | Fichas | Estoque | Demais módulos |
|--------------|------|--------|---------|----------------|
| Produção (tipo de ficha, aba, selo, grupo de categorias) | **Preparo**, **Preparos** | Abas, cartões de tipo, filtro, selos, composição, avisos, `_GROUP_LABEL`, `RECIPE_GROUP_LABELS` | Grupo de sistema (dado gravado), "Insumos produzidos pelas fichas de produção", detalhe do grupo, "Este insumo é de uma produção" | Planilha de importação: aba, colunas e listas |
| Processo | **Preparo** | — | — | Produções: Nova Produção e `RECIPE_NOT_SUB_RECIPE` |
| Preparações | **Preparos** | — | — | Produções: subtítulo da Visão Geral |
| Sub-receita | **Preparo** | Só na URL, que não muda | — | Contagem: "Só em sub-receita" → "Só em preparos" |
| Semi-preparado, "semi" | **Produzido** (é o insumo) | — | Categoria antiga gravada: não muda | Contagem (cartão de medição e aviso da conferência); Compras (busca de insumo) |
| Bruto (tipo de insumo) | **Comprado** | — | Já é "Comprado" | Contagem: filtro de tipo, resto da ADR-002 |
| Dose, porções / doses, unidade/dose | **Porção** | Lista, formulário, vazio | — | — ("Porção" do lote já é o termo de Produções, Estoque e Contagem) |
| Receita (a ficha) | **Ficha técnica**, ou "prato" quando só há prato | Lista, busca, formulário, rodapé | — | Produções: "Insumos da receita", "Quantidade da receita". **Vendas: "receita" é faturamento e fica** |
| Ingrediente | **Insumo** | Composição, busca, avisos, importação | — | Produções: busca da Nova Produção; planilha |
| Preço no cardápio | **Preço de venda** | Formulário, barra, mensagens | — | Planilha |
| Custo porção (CMV) | **Custo do prato (CMV)** | Lista | — | — |
| Custo total consolidado | **Custo total** | Formulário | — | — |
| Margem real, de lucro real, de contribuição | **Margem de lucro** | Formulário, barra | — | — |
| Tipo de embalagem | **Recipiente de serviço** | Formulário, mensagem de tamanho | — | Planilha: "Embalagem" → "Recipiente de serviço" |
| Status (rótulo de tela) | **Situação** | Lista, filtros, categorias, modos de conservação | Insumos e categorias | Ordens de produção, Equipe e Dispositivos. Compras, Vendas, Lotes, Contagem e importações já usam |
| Voltar ao painel | **Voltar para Fichas Técnicas** | Não encontrada, diálogo de salvo | — | — |

### 2.2. Avaliado e mantido

| Texto | Por que fica |
|-------|--------------|
| "Produção" como origem (Movimentações) e no CMV da Contagem; "Entrada de produção", "Consumo em produção", "Ordem de produção", "Concluir produção", "Nova Produção", "Produções" | É o ato ou a ordem |
| "Saldo de cada produção" (lotes do insumo) e "Produzido entra pela produção" | Cada lote vem de uma ordem |
| "Modo de preparo", "Tempo de preparo", "Erro de preparo", "Custo estimado de preparo" | É o ato de preparar; expressão corrente |
| "Embalagem, gás e energia" e "Embalagem danificada" | É embalagem mesmo, não o recipiente |
| "Cobertura da receita" e a coluna "Receita" em Vendas | Faturamento |

## 3. O que não muda

- Identificadores, rotas, códigos de erro, enums (`sub_recipe`, `production`, `semi_prepared`) e URLs (`?tipo=sub-receita`, `?grupo=producao`).
- Textos já gravados: categoria "Semi-preparados" que ainda exista, motivo "Produção: {ficha}" dos lançamentos e nomes de grupo copiados nas contagens.
- Specs e docs concluídos mantêm o vocabulário da época.

## 4. Consequências

- **Migração de dados** no nome do grupo (Inventory 70). Empresa que já tem um grupo comum chamado "Preparos" o vê virar "Preparos (comprados)", a mesma regra que a Inventory 46 usou com "Produção".
- Contagens abertas ou fechadas antes da troca mostram "Produção" no cartão, porque copiam o nome.
- As telas de importação aprovadas em 2026-12-30 mudaram de texto antes de integradas (P2), sem aceitar a planilha antiga. O Figma não precisa ser refeito: vale esta tabela.
- "Preparo" passa a nomear a ficha e, em "modo de preparo", o ato. O contexto separa os dois.

## 5. Alternativas descartadas

| Alternativa | Por que não |
|-------------|-------------|
| Trocar só a constante do grupo | Empresas novas teriam "Preparos" e as antigas "Produção"; o nome reservado deixaria de bater com o gravado |
| Trocar o texto só na tela, traduzindo o grupo de sistema | A busca por nome, a auditoria e a Contagem leem o nome gravado e ficariam diferentes |
| "Insumo produzido" → "Preparo" também no Estoque | "Comprado" e "Produzido" respondem a origem, e é o par que a Contagem, as Compras e Vendas usam |

## 6. Como reverter

Textos: `git revert`. Grupo: o `downgrade` devolve "Produção" ao grupo de sistema. O grupo comum renomeado para "Preparos (comprados)" não volta sozinho; o admin pode renomeá-lo.
