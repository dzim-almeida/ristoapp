# Fichas Técnicas (`tech-spec`) — Resumo da implementação

_Última atualização: 2026-12-31 (Tech-spec 39, selo do prato no contrato público); 2026-12-31 (develop junta na `feat/dashboard`); 2026-12-30 (Tech-spec 25 a 38: importação de pratos e preparos e revisão das fichas, juntas); 2026-12-27 (Tech-spec 24: custo, preço e CMV % dos pratos no contrato público); 2026-12-23 (Tech-spec 23: fichas na troca de unidade do insumo); 2026-12-12 (Tech-spec 20 e 21, fim da série dos grupos); 2026-11-06 (Tech-spec 10 e 11, série da parte 3 do `production`); 2026-10-26 (Tech-spec 08, fim da série; verificação final feita)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Backend | Insumo com `kind` (`raw` · `semi_prepared`) e FC padrão; filtro `kind` na lista e no resumo do estoque | Inventory 11 |
| Backend | `inventory/public.py` (unidades, leitura, criação e sincronização do insumo semi-preparado); travas do insumo semi-preparado; `ITEM_IN_USE` | Inventory 12 |
| Backend | Módulo `recipes` e categorias de ficha (`/api/v1/recipes/categories`, sugeridas, escrita só admin) | Tech-spec 01 |
| Backend | Ficha, composição e passos; árvore (ciclo e limite de 5 níveis); custeio na leitura, sem custo gravado | Tech-spec 02 |
| Backend | Cadastro, edição e status da ficha; sub-receita cria e sincroniza o insumo semi-preparado; prévia `POST /recipes/costing`; código `REC-NNN` | Tech-spec 03 |
| Backend | Lista com busca por nome, categoria ou ingrediente em qualquer nível e filtros; resumo do painel; custo teórico por insumo (`/by-item`) | Tech-spec 04 |
| Frontend | Estoque: seletor de tipo, selo "Semi-preparado", campo FC, insumo semi-preparado travado com o custo teórico e o link para a ficha, Entrada indisponível no modal | Inventory 13 |
| Frontend | Feature `features/recipes/`: menu "Fichas Técnicas" e tela Categorias de Ficha (só admin) | Tech-spec 05 |
| Frontend | Painel `/fichas-tecnicas`: cards, busca e filtros na URL, tabela com selos de saúde, inativar e reativar (sub-receita lista as fichas afetadas) | Tech-spec 06 |
| Frontend | Formulário `/fichas-tecnicas/nova` e `/fichas-tecnicas/:recipeId`: dados, composição (dois de três entre bruta, líquida e FC), modo de preparo, financeiro do Prato Final com prévia ao vivo e barra de margem; leitura do cozinheiro | Tech-spec 07 |
| Frontend | Sub-receita no mesmo formulário: unidade de controle, estoque do insumo semi-preparado (inclusão), vínculo com o insumo (edição) e financeiro do lote | Tech-spec 08 |
| Backend | Validade por modo de conservação na sub-receita (`recipe_shelf_lives`, teto do modo, `SHELF_LIFE_REQUIRED` na criação) e no `public.py` para a OP | Tech-spec 10 |
| Backend | Categorias de ficha por grupo fixo (`dish` e `production`, até 15 cada); a ficha só aceita categoria ativa do grupo do seu tipo; resumo por tipo (`without_shelf_life`, `counts`); categoria do insumo produzido acompanha a da sub-receita | Tech-spec 20 |
| Frontend | Abas Pratos e Preparos na Visão Geral (cards, colunas e filtros por aba), formulário com a categoria do grupo do tipo, Categorias de Ficha por grupo (limite, vincular, tirar do grupo) e importação sem criar categoria | Tech-spec 21 |
| Frontend | Página "Modos de conservação" (`/fichas-tecnicas/modos-conservacao`, sugeridos, teto, inativar) e bloco "Validade" na sub-receita, com o erro do teto no campo | Tech-spec 11 |
| Backend | Fichas na troca de unidade do insumo: toda ficha passa para o insumo novo com a quantidade convertida, conferida pela pessoa antes | Tech-spec 23 |
| Backend | `get_dish_financials` no `public.py`: custo de uma porção, preço, CMV % e selo dos pratos, iguais aos da tela da ficha | Tech-spec 24 |
| Backend | Importação de pratos e preparos: modelo Excel com as listas da empresa, prévia (validação, unidades, dependências entre fichas) e confirmação tudo ou nada | Tech-spec 25 a 27 |
| Backend | Prato gravado com mais de 1 porção: prévia e conversão, dividindo por N ou só corrigindo para 1 | Tech-spec 28 |
| Frontend | Tela `/fichas-tecnicas/importar`: guia, envio, conferência em abas, confirmação e resultado | Tech-spec 29 |
| Frontend | Aviso e diálogo do prato com mais de 1 porção, no detalhe e no formulário | Tech-spec 30 e 38 |
| Backend | Custo incompleto: ficha com insumo sem custo fica sem saúde, CMV e preço sugerido, e fora da média; custo total, rendimento, custo por unidade e validade na lista | Tech-spec 31 |
| Backend | Histórico de alterações (`GET /recipes/{id}/history`), com valores antes e depois, também na importação e na divisão do prato antigo; tabela somente-inserção | Tech-spec 32 |
| Backend | `DELETE /recipes/{id}` (só admin) para ficha nunca usada; no preparo, sai também o insumo produzido | Tech-spec 33 |
| Frontend | Nomes de cozinha em todas as telas: Prato, Preparo, Insumo, Preço de venda, porção, Situação ([ADR-005](../inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md)) | Tech-spec 35 |
| Frontend | Lista com colunas por tipo, "Custo incompleto" e cartões no celular | Tech-spec 36 |
| Frontend | Formulário com custos que somam o total, aviso do insumo sem custo, pergunta antes de sair e cópia (`?copiar={id}`) | Tech-spec 37 |
| Frontend | Página de detalhe para todos os papéis e para o aparelho, com exclusão, duplicação e histórico; edição em rota própria | Tech-spec 38 |
| Backend | `dish_cmv` no contrato público: CMV % e selo de qualquer custo e preço, com a régua da ficha, para o Painel | Tech-spec 39 |

## Arquivos principais
- `backend/src/modules/recipes/` — `routers/`, `services/` (`recipes.py`, `listing.py`, `composition.py`, `costing.py`, `tree.py`, `import_*.py` e `imports.py` da importação, `single_dish.py`), `costing.py` (contas puras), `database/`, `schemas/`
- `backend/src/modules/inventory/public.py` — contrato do estoque usado pelas fichas
- `frontend/src/features/recipes/service.ts` — todas as rotas de `/recipes` e a busca de insumos (`GET /inventory/items`)
- `frontend/src/features/recipes/schemas/recipe-form.schema.ts` — regras do formulário, corpos de `POST` e `PATCH`, prévia e mapeamento de erros
- `frontend/src/features/recipes/import-service.ts` e `import-selection.ts` — chamadas da importação e as dependências entre as fichas marcadas
- `frontend/src/features/recipes/composition.ts` — bruta, líquida e FC em texto decimal (divisão exata com `BigInt`)
- `frontend/src/features/recipes/views/` — `RecipesView`, `RecipeDetailView` (leitura), `RecipeFormView` (cadastro e edição), `RecipeCategoriesView`

## Como usar / integrar
- Rotas de tela: `fichas-tecnicas` (mãe, menu), `fichas-tecnicas-visao-geral`, `fichas-tecnicas-categorias`, `ficha-tecnica-nova` (`?copiar={id}` duplica), `ficha-tecnica` (detalhe) e `ficha-tecnica-editar` (`params.recipeId`). O estoque aponta para `ficha-tecnica` pelo nome, escrito como texto.
- Chaves de consulta começam com `'recipes'`: invalidar `['recipes']` recarrega painel, ficha e categorias. Mudanças que mexem no insumo semi-preparado invalidam também `['inventory']`.
- Papéis: admin e estoquista escrevem; o cozinheiro lê sem valores em R$ (a API devolve `null`).
- Outros módulos leem as fichas só pelo `recipes/public.py` (Tech-spec 09): `get_production_recipes` (ficha, rendimento e composição na base, qualquer tipo e status) e `get_theoretical_costs` (custo dos insumos por lote e por unidade base, sem a mão de obra e as perdas da própria ficha). `get_recipe_ids_in_category` dá as fichas que estão numa categoria agora (filtro da lista de OPs). O `recipes` nunca importa o `production`.

## Pendências conhecidas
- **Na publicação:** antes da migração em produção, rodar a consulta da [Inventory 70](../../specs/inventory/completed/SPEC-70-PREPARO-NAMING-INVENTORY.md) §6.1 e avisar as empresas listadas; ajustar `HISTORY_STARTED_ON` (`frontend/src/features/recipes/constants.ts`) para o dia.
- Telas de categoria duplicadas entre `inventory` e `recipes` (Tech-spec 05 D2): unificar em `shared/` quando surgir a terceira.
- `BaseCombobox` sem opção desabilitada: o insumo repetido na composição é recusado ao escolher, com a mensagem, em vez de aparecer desabilitado (Tech-spec 07, revisão 1).
- A linha da composição não traz o código do preparo: a tela mostra só "Preparo".
- A story `Inventory/CategoriesView` não renderiza no Storybook (faltam as rotas do estoque no decorator); é anterior à série.
- **Prato de 1 porção com rendimento antigo:** sem correção na tela, mas já não erra o consumo esperado das vendas, que divide pelas porções (Sales 24).

## Importação de pratos e preparos

Decisões no [acordo](./ACORDO-IMPORTACAO.md) e colunas no [modelo de planilha](./MODELO-PLANILHA-IMPORTACAO.md).

- **Arquivo:** só o modelo do RistoApp em `.xlsx`, até 5 MB e 200 fichas, mesmo que todas sejam preparos ([acordo](./ACORDO-IMPORTACAO.md) §6). As abas são Preparos, Pratos, Insumos, Conservação e Modo de preparo (versão 2 do modelo). A versão 1, o formato em blocos e o CSV são recusados.
- **Rotas:** `GET /recipes/recipes/import/template`, `POST …/import/preview` e `POST …/import/confirm`, para admin e estoquista.
- **Prévia:** não grava nada. Cada ficha sai como pronta, com aviso, com erro ou já cadastrada. A ficha que usa um preparo com erro fica bloqueada.
- **Prato que rende N:** as quantidades e os gastos são divididos por N, e a ficha é gravada como 1 prato.
- **Confirmação:** recebe o arquivo de novo, o hash e as fichas marcadas, e refaz a leitura. Se os cadastros mudaram, responde `IMPORT_CHANGED` e nada entra. Entram todas ou nenhuma.
- **Preparo importado:** cria o insumo produzido sem saldo, com os limites pendentes quando a planilha não os traz.
- **Não importa:** saldo inicial, insumo, categoria nem modo de conservação. Ficha que já existe é ignorada.
