# tech-spec — Histórico de alterações (arquivo)

Entradas antigas movidas de [`../CHANGELOG.md`](../CHANGELOG.md) por `.agent/tools/rotate_changelogs.py`, da mais nova para a mais antiga.

## 2026-12-10 — Conferência da importação de fichas

- Cabeçalhos padrão equivalentes são reconhecidos por bloco. Duas colunas que disputam o mesmo campo são sinalizadas na prévia.
- A confirmação pede nova prévia quando os vínculos dos insumos ou das categorias mudam depois da conferência.

## 2026-12-09 — Separação de abas na importação

- Abas sem título de ficha e blocos vazios do modelo deixam de carregar dados para a ficha anterior. A prévia mantém a associação de colunas ao percorrer as abas.
- Cabeçalhos de utensílios e equipamentos encerram a composição. O leitor aceita rendimentos como “14 porções”, e os erros aparecem antes dos avisos na prévia.
- A quantidade líquida ausente ou zerada usa a bruta sem aviso quando não há fator de correção.
- A importação associa categorias ativas por grafia equivalente, singular ou plural, e sugere criar ou reativar uma categoria quando não encontra correspondência.

## 2026-12-08 — Importação de fichas técnicas (Tech-spec 17)

- Admin e estoquista podem importar pratos finais em Excel, com um bloco por ficha e associação das colunas de ingredientes.
- A prévia paginada mostra a composição e os avisos. A confirmação cadastra as fichas válidas selecionadas e retorna à lista.
- A importação usa categorias e insumos ativos da empresa. O custo dos ingredientes vem do Estoque.

## 2026-12-04 — Subtítulo das Fichas para quem não vê custos (F15)
**Módulos afetados:** tech-spec (frontend em `features/recipes`)
### Alterado
- O cozinheiro e o aparelho leem "Padronização de receitas e rendimento da cozinha." (Tech-spec 19, Revisão 3).

## 2026-12-03 — Tech-spec 19 Ficha sem nível de estoque para o cozinheiro (tela)
**Módulos afetados:** tech-spec (frontend em `features/recipes`), operational (aparelho, mesma tela)
### Alterado
- `recipeLineSchema.inventory_item.stock_level` opcional: a ficha abre para o cozinheiro e no aparelho com a resposta da Tech-spec 18, sem erro do zod.
- O selo de nível da composição só aparece quando a linha traz o nível (`CompositionLineValues.stockLevel` aceita `null`).
- "Ver insumo no estoque" no aviso da sub-receita só para quem edita (admin e estoquista); o texto e a unidade de controle ficam para todos.

## 2026-12-01 — Tech-spec 17 Uso direto ou só em sub-receita
**Módulos afetados:** tech-spec (código em `recipes`)
### Adicionado
- `get_item_recipe_use` e `ItemRecipeUse` no `recipes/public.py`: para cada insumo, se entra direto em prato final ou só em sub-receita, pelas fichas ativas. Lido pela Stock-Count 18.

## 2026-12-01 — Tech-spec 18 Ficha sem nível de estoque para o cozinheiro
**Módulos afetados:** tech-spec (código em `recipes`), operational (consumidor)
### Alterado
- `GET /recipes/recipes/{id}` e a leitura do aparelho: o cozinheiro recebe `RecipeCookOut`, sem a chave `stock_level` nos ingredientes (decisão 137 da contagem). Admin e estoquista, sem mudança.
### Decisões
- Classe própria por papel, da qual a do admin herda: campo novo de estoque só entra na classe do admin.
## 2026-11-20 — Barra de filtros e contador no rodapé (UI 15)
**Módulos afetados:** tech-spec (frontend), components
### Alterado
- Fichas, Categorias e Modos de conservação: as barras usam o `BaseFilterBar` e o contador saiu delas ("X de N modos ativos" fica); Categorias e Modos ganharam o intervalo no rodapé.

## 2026-11-13 — Tech-spec 16 Fichas técnicas em leitura no aparelho
**Módulos afetados:** tech-spec (frontend, feature `recipes`), operational (consumidor)
### Adicionado
- Rotas `/dispositivo/fichas` e `/dispositivo/fichas/:recipeId`, com "Fichas Técnicas" no menu do aparelho.
- `recipes/device/service.ts` (leituras pelo cliente do aparelho) e `useRecipesApi`, que escolhe serviço, chaves de cache, permissões e rotas pela rota atual.
- `views/recipes-device.test.ts`.
### Alterado
- No aparelho, lista e detalhe são só leitura: sem criar, editar, duplicar, inativar ou excluir, sem custos e sem os cards de resumo. O app continua igual.

## 2026-11-13 — Tech-spec 15 Leitura de fichas pelo contrato de tenant
**Módulos afetados:** tech-spec (código em `recipes`), operational (consumidor)
### Adicionado
- `recipes/public.py` exporta `list_recipes`, `get_recipe_out`, `list_recipe_category_options` e os schemas dessas leituras.
- `tests/modules/recipes/test_recipes_tenant_reads.py`.
### Alterado
- Leituras de fichas, custos, validades e as leituras da produção tipam `TenantContext` (CORE-02). Os valores escondidos do `cook` continuam escondidos pelo `role` do contexto.

## 2026-11-11 — Auditoria de responsividade: título do Modo de Preparo no celular
**Módulos afetados:** tech-spec (frontend, feature `recipes`)
### Alterado
- Seção "Modo de Preparo": no celular o título ocupa a linha inteira e o tempo de preparo fica abaixo dele, sem sobrepor ou apertar o título (ISSUE-006 e ISSUE-007). A partir de 640 px o layout é o mesmo de antes.

## 2026-11-11 — Auditoria de responsividade: nome da ficha fixo, composição e categorias
**Módulos afetados:** tech-spec (frontend, feature `recipes`)
### Alterado
- Lista de fichas técnicas: no celular saem Código/ID e Categoria; o nome do prato fica visível ao rolar (ENH-005).
- Composição da ficha: o insumo fica visível ao rolar na horizontal (ENH-006).
- Mensagens de sucesso de categorias de ficha: flutuam na parte de baixo da tela, sem empurrar filtros e tabela (ENH-003).

## 2026-11-11 — Auditoria de responsividade: cabeçalho, composição e tempo de preparo
**Módulos afetados:** tech-spec (frontend, feature `recipes`)
### Alterado
- Cabeçalho de Fichas Técnicas: os botões "Categorias", "Modos de conservação" e "Ficha técnica" empilham em largura total no celular, sem passar da borda.
- Composição da ficha: a tabela fica dentro da própria área de rolagem (título oculto e "Ações" não alargam a página).
- Tempo de preparo: a linha quebra em duas partes no celular em vez de sair da tela.

## 2026-11-10 — Tech-spec 14 Prato sem rendimento, vínculo líquida ↔ FC e composição do preço (telas)
**Módulos afetados:** tech-spec (frontend, feature `recipes`), série da revisão de estoque, fichas e produções
### Alterado
- Ficha de prato final: "Rendimento esperado: 1 prato" (só leitura) no lugar do rendimento e da unidade; a tela não envia mais o rendimento do prato. Prato antigo com outro rendimento mostra o aviso de que o valor é só registro.
- Composição: ícone de duas setas com dica entre "Qtd. líquida" e "Fator corr. (FC)".
- "Composição do Preço no Cardápio" redesenhada (imagem 4 da revisão): preço em destaque, barra, três células com valor e parte do preço, margem com selo da faixa e escala Crítico/Regular/Meta com a marca.

## 2026-11-10 — Tech-spec 13 Prato final rende sempre 1 prato (backend)
**Módulos afetados:** tech-spec (backend, módulo `recipes`), série da revisão de estoque, fichas e produções
### Alterado
- `POST /recipes` de prato final: `yield_quantity` e `yield_unit` opcionais, com padrão 1 `un`; outro valor volta `422 FINAL_DISH_YIELD_FIXED`. O `PATCH` recusa do mesmo jeito quando um dos dois é enviado.
### Decisões
- Prato salvo antes da regra mantém o rendimento antigo (P3b); ele nunca entrou no custo, que divide pelas porções.

## 2026-11-10 — Tech-spec 12 Nomes dos cards da visão geral e aviso do teto do prazo (telas)
**Módulos afetados:** tech-spec (frontend, feature `recipes`), série da revisão de estoque, fichas e produções
### Alterado
- Visão Geral de Fichas: "CMV médio do cardápio" virou "CMV do cardápio"; "Lucro médio operacional" virou "Lucro líquido unitário", com "/ porção, em média".
- Modo de conservação: o aviso do formulário explica o prazo padrão e o teto opcional.

## 2026-11-06 — Tech-spec 11 Modos de conservação e validade na ficha (telas)
**Módulos afetados:** recipes (frontend), shared/api (`ApiError.details`), série da produção parte 3
### Adicionado
- Página "Modos de conservação" (`/fichas-tecnicas/modos-conservacao`, só admin) e botão ao lado de "Categorias": tabela com faixa, prazo padrão, teto ("Sem teto"), fichas e status; busca, status e "N de 10 modos ativos"; novo, editar (inclusive tirar o teto), inativar, reativar, excluir com a explicação de modo em uso e "Usar modos sugeridos" no estado vazio.
- Diálogo do modo com os erros da API no campo (`CONSERVATION_MODE_ALREADY_EXISTS`, `DEFAULT_SHELF_LIFE_ABOVE_MAX`) e a lista de fichas de `SHELF_LIFE_CEILING_BELOW_RECIPES`.
- Bloco "Validade" na sub-receita (nova e edição): modo com o prazo padrão, prazo em horas ou dias, teto do modo, "Padrão na conclusão" na primeira linha, subir e descer, remover, "Gerenciar modos" (admin, nova aba); erro do teto ao vivo e erros da API por linha.
- Selo âmbar "Sem validade" ao lado do nome da sub-receita sem validade na lista.
- `ApiError.details` com todos os detalhes do erro, em ordem.
### Alterado
- Sub-receita só salva com pelo menos um modo; a ficha antiga sem validade pede o bloco na primeira edição.
### Verificado
- 29 testes novos ou alterados; recipes e `shared/api` com 188 testes verdes; `vue-tsc` e lint limpos; axe sem violações em 5 stories (modos, vazio, sub-receita com e sem validade, cozinheiro).

## 2026-11-05 — Tech-spec 10 Validade na ficha técnica
**Módulos afetados:** recipes (backend), inventory (consulta de uso dos modos), série da produção parte 3
### Adicionado
- Tabela `recipe_shelf_lives` (migração `a136dc1daafd`): um prazo em horas por modo de conservação, na ordem da ficha (a primeira linha é o padrão na conclusão), FK `RESTRICT` para `conservation_modes`. Fichas existentes ficam sem linhas ("Sem validade").
- `POST /recipes` de sub-receita exige `shelf_lives` (1 a 10 linhas; ausente → `422 SHELF_LIFE_REQUIRED`); `PATCH` troca a lista inteira e, numa sub-receita sem validade, exige o campo em qualquer edição; ativar e inativar não exigem. Prato final recusa o campo.
- Recusas por linha: `CONSERVATION_MODE_NOT_FOUND`, `CONSERVATION_MODE_INACTIVE` (modo já presente na ficha pode continuar depois de inativado), `DUPLICATE_CONSERVATION_MODE`, `SHELF_LIFE_ABOVE_MAX` ("Acima do teto do modo (6 horas).").
- `RecipeOut.shelf_lives` (nome, faixa, `is_active` e teto atuais do modo) e `RecipeListOut.has_shelf_life` (`null` no prato final).
- `recipes/public.py`: `ProductionRecipe.shelf_lives` (`ProductionShelfLife`) e `conservation_mode_usage`, registrada no `inventory` pelo `main.py`: a lista de modos conta as fichas e o teto abaixo de uma ficha é recusado.
### Alterado
- Testes: `sauce_body` manda `shelf_lives` (modo `ingredients["mode"]`), `make_recipe` grava um prazo de 3 dias na sub-receita (`with_shelf_life=False` deixa sem), o teste de concorrência cria o modo na empresa com commit e `purge_company` apaga os modos.

## 2026-10-30 — Contrato público: fichas de uma categoria
**Módulos afetados:** recipes (backend)
### Adicionado
- `recipes/public.py:get_recipe_ids_in_category`, usado pelo filtro de categoria da lista de OPs.

## 2026-10-29 — Tech-spec 09 Contrato público das fichas para a produção
**Módulos afetados:** recipes (backend)
### Adicionado
- `recipes/public.py` com `ProductionRecipeType`, `ProductionRecipe`, `ProductionRecipeLine`, `TheoreticalCost`, `get_production_recipes` (ficha de qualquer tipo e status, rendimento e composição na base, em duas consultas) e `get_theoretical_costs` (custo dos insumos por lote e por unidade base, 8 casas, sem a mão de obra e as perdas da própria ficha; sub-receita da composição pelo consolidado dela).
- `repository.load_recipes_with_category`.


## 2026-10-26 — Ajustes do teste manual (Tech-spec 06 a 08)
**Módulos afetados:** recipes (frontend), components
### Alterado
- Painel: tabela no padrão da tabela do estoque, com o cartão abrindo pela barra de busca e filtros e "Exibindo N receitas" à direita (sem o título visível e sem o selo de receitas exibidas); menu da linha com "Ver detalhes".
- Formulário: cartões de tipo com a escolha em destaque (fundo claro da marca e borda `primary`); nome na largura toda; selos de estoque da composição nas cores da tela de estoque; rótulo "Preço no cardápio" sem dica; "Cada porção: …" abaixo das porções.
- A barra de margem virou a seção "Composição do Preço no Cardápio": o preço dividido em CMV, outros custos e lucro (% e R$), seguido da "Margem de lucro real" com a faixa e as faixas em texto.
- Sub-receita: o cartão "Custo total por …" sem o selo "Consolidado".
- Campos de custo (mão de obra, gastos adicionais, outras taxas, mão de obra do lote e perdas) com o "R$" à direita, como o preço no cardápio; "(opcional)" no rótulo dos nove campos que aceitam vazio.
### Testes
- Testes novos para cada ajuste. Suíte do frontend: 1179 testes verdes; `vue-tsc` e `lint` limpos.

## 2026-10-26 — Tech-spec 08 Cadastro e edição da Sub-receita
**Módulos afetados:** recipes (frontend)
### Adicionado
- Sub-receita no `RecipeFormView`: rótulos do insumo semi-preparado, unidade de controle (`SubRecipeDataFields`; texto só de leitura na edição), rendimento do lote com o sufixo da unidade, doses; card "Estoque do insumo semi-preparado" na inclusão (`SemiPreparedStockSection`, com a dica de custo zero); vínculo com o insumo na edição (`SemiPreparedLinkNotice`, "Ver insumo no estoque"); "Dados Financeiros do Insumo Semi-preparado" (`SubRecipeFinancials`, seis cartões, custo por unidade e por dose).
- `toSubRecipeBody`, `recipeEditSchema` (a edição não confere estoque nem unidade), perdas na prévia e no `PATCH`; pop-up "…e o insumo semi-preparado já está no estoque."; erros `ITEM_ALREADY_EXISTS` no nome e `THEORETICAL_COST_REQUIRED` no estoque inicial.
### Corrigido
- O foco depois de escolher um insumo vai para a bruta da linha nova (achado na verificação final).
### Testes
- Casos 01 a 11 da spec, mais o do foco. Suíte do frontend: 1165 testes verdes; `vue-tsc` e `lint` limpos.
### Verificado
- Verificação final da série (roteiro §4) no navegador, com a stack no Docker e contas fictícias (admin e cozinheira): V1 categorias sugeridas; V2 sub-receita Molho Pomodoro com saldo inicial de 2,5 kg a R$ 12,36/kg e insumo travado; V3 Pizza com insumos R$ 8,47, consolidado R$ 14,97, sugerido R$ 41,92, lucro R$ 27,03, margem 64,4% e CMV 20,2% (Lucrativo); V4 compra de tomate mais caro muda a Pizza para R$ 9,14 e deixa o custo médio do molho em R$ 12,36 (teórico R$ 15,72); V5 ciclo recusado com o caminho e 6º nível recusado; V6 cozinheira sem R$, CMV, lucro, margem e selo; V7 inativar o molho lista as cinco fichas afetadas e inativa o insumo; V8 busca por "cebola" acha a Pizza pelo molho e os quatro filtros vão para a URL, destacados.

## 2026-10-23 — Tech-spec 07 Cadastro e edição da ficha: estrutura comum e Prato Final
**Módulos afetados:** recipes (frontend)
### Adicionado
- Rotas `/fichas-tecnicas/nova` (admin e estoquista) e `/fichas-tecnicas/:recipeId` (todos; o cozinheiro só lê) com o `RecipeFormView`: cabeçalho com "Voltar para Fichas Técnicas" e o aviso de ficha inativa com "Reativar"; "Dados da Ficha" com o tipo em cartões (só na inclusão), nome, categoria (com "+ Nova categoria" para o admin), tipo de embalagem (texto livre com sugestões), rendimento com unidade, porções e descrição; "Ingredientes & Composição" com bruta, líquida e FC (dois de três), unidade da grandeza do insumo, selo do nível, avisos da linha e custo estimado; "Modo de Preparo" com passos, organizar por botões e tempo de preparo; "Dados Financeiros da Ficha" com os oito cartões, preço, lucro, margem e a barra de margem.
- Valores ao vivo pela prévia do backend (`POST /recipes/recipes/costing`, 300 ms depois da última mudança, a anterior cancelada); erros da API nos campos e nas linhas; pop-up "Ficha técnica cadastrada" com "Cadastrar outra"; descarte com confirmação; edição envia só o que mudou.
- `composition.ts` (divisão exata em texto decimal), `schemas/recipe.schema.ts`, `schemas/recipe-form.schema.ts`, composables `useRecipe`, `useRecipeForm`, `useSaveRecipe`, `useRecipeCosting`, `useItemSearch` e `useServingContainers`; story `Recipes/RecipeFormView`.
### Alterado
- `setRecipeStatus` valida a ficha devolvida pela API.
### Testes
- Casos 01 a 24 da spec, mais o da edição sem mudança (FC de 4 casas). Suíte do frontend: 1152 testes verdes; `vue-tsc` e `lint` limpos.
### Decisões
- Revisão 1 da spec: detalhe "Sub-receita" sem o código, um `useSaveRecipe`, linhas salvas a partir da líquida, divergências visuais justificadas (campos na altura padrão, "R$" à direita, contraste do custo consolidado).

## 2026-10-23 — Tech-spec 06 Painel de Fichas Técnicas
**Módulos afetados:** recipes (frontend)
### Adicionado
- `RecipesView` no lugar da tela provisória: cabeçalho com "Categorias" (admin) e "Ficha técnica" (admin e estoquista), cards "Total de receitas", "CMV médio do cardápio" e "Lucro médio operacional" (o cozinheiro vê só o primeiro), busca e selects de categoria, tipo, status e saúde financeira (escondido para o cozinheiro) na URL, tabela com selos Lucrativo, Equilibrado, Alerta CMV, Sub-receita e Inativa, aviso de ingrediente sem custo, contagem no cabeçalho do cartão e rodapé "Exibindo 1–N de T receitas" com a paginação.
- Menu da linha: "Ver/Editar" (ou "Ver ficha" para o cozinheiro), "Inativar" e "Reativar"; inativar sub-receita pede os usos e mostra as fichas afetadas (`RecipeDeactivateDialog`); cada mudança recarrega `['recipes']` e `['inventory']`.
- `schemas/recipe-list.schema.ts`, `schemas/filters.schema.ts`, `service` (`listRecipes`, `getSummary`, `getUsages`, `setRecipeStatus`, `toListParams`), composables `useRecipesFilters`, `useRecipes`, `useRecipesSummary`, `useRecipeStatusActions`; story `Recipes/RecipesView` (admin, estoquista e cozinheiro).
### Alterado
- `healthSchema` com os valores da API (`profitable`, `balanced`, `alert`).
### Testes
- Casos 01 a 16 da spec. Suíte do frontend: 1110 testes verdes; `vue-tsc` e `lint` limpos.
### Decisões
- Revisão 1 da spec: divergências do Figma justificadas (cabeçalho e cards no padrão do estoque, filtros em duas linhas, tokens de cor), links para as rotas da Tech-spec 07.

## 2026-10-23 — Tech-spec 05 Menu "Fichas Técnicas" e tela de Categorias de Ficha
**Módulos afetados:** recipes (frontend, feature nova), router
### Adicionado
- Feature `features/recipes/`: `route.ts` (mãe `fichas-tecnicas` no menu, ordem 25, ícone `FileText`; Visão Geral provisória; `categorias` só para o admin), `service.ts` com as sete rotas de categoria, schemas (`common`, `category`, `category-filters`), tipos, constantes (`recipeKeys` começando por `'recipes'`) e `utils.ts`.
- Tela Categorias de Ficha (`/fichas-tecnicas/categorias`): busca e status na URL, nova, renomear, inativar, reativar, excluir (com fichas: explicação e "Inativar") e categorias sugeridas; `RecipeCategoryFormDialog` autônomo para o cadastro da ficha.
- Story `Recipes/RecipeCategoriesView` (cheia, vazia e diálogo aberto), sem violações do axe.
### Alterado
- `router.ts` junta as rotas do `recipes` depois das do estoque; `router.test.ts` conta sete módulos.
### Testes
- Casos 01 a 12 em `route.test.ts`, `category-schemas.test.ts`, `components.test.ts`, `RecipeCategoryFormDialog.test.ts`, `useRecipeCategoryActions.test.ts` e `RecipeCategoriesView.test.ts`. Suíte do frontend: 1085 testes verdes; `vue-tsc` e `lint` limpos.
### Decisões
- Componentes e composables copiados dos de categoria do estoque (D2); unificar quando houver a terceira tela de categorias (pendência do `SUMMARY.md`).

## 2026-10-22 — Tech-spec 04 Lista de fichas, filtros, cards do painel e custo teórico por insumo
**Módulos afetados:** recipes (backend), inventory (pelo `public.py`: `search_item_ids`)
### Adicionado
- `GET /api/v1/recipes/recipes`: lista paginada, ativas primeiro e por nome, com a busca única (nome, categoria ou ingrediente em qualquer nível, pelo `search_item_ids` do estoque e o `where_used`) e os filtros categoria, tipo, status e saúde financeira. Sem `health`, só a página é custeada; com `health`, todas as fichas filtradas, e a página é cortada em Python (P5). Cozinheiro sem valores em R$, CMV e selo, e `403 FORBIDDEN_ROLE` com `health`.
- `GET /api/v1/recipes/recipes/summary`: total de fichas ativas, CMV médio e lucro médio dos Pratos Finais ativos (médias dos valores arredondados); sem parâmetros (`422`).
- `GET /api/v1/recipes/recipes/by-item/{item_id}`: a ficha de um insumo semi-preparado e o custo teórico por unidade de controle, para o detalhe do estoque.
- `services/listing.py`; repositório `list_recipes`, `count_active_recipes`, `active_final_dish_ids` e `get_recipe_by_item`.
### Testes
- Casos 01 a 27 em `test_recipes_list.py`, `test_recipes_summary.py`, `test_recipes_by_item.py` e `test_recipe_costing_volume.py` (300 fichas: lista com `health` e resumo em 0,45 s juntos).
- Suíte do backend (`TEST_DB=local`): 1116 testes verdes; `alembic check` limpo.

## 2026-10-22 — Tech-spec 03 Cadastro, edição e status da ficha; sub-receita como insumo
**Módulos afetados:** recipes (backend), inventory (pelo `public.py`), main.py
### Adicionado
- Rotas `/api/v1/recipes/recipes`: `POST` (Prato Final ou Sub-receita, corpo discriminado por `recipe_type`), `GET /{id}`, `PATCH /{id}`, `PATCH /{id}/status`, `POST /costing` (prévia dos custos, P1), `GET /{id}/usages` e `GET /serving-containers`. Escrita, prévia, usos e sugestões para admin e estoquista; leitura para todos, sem valores em R$ para o cozinheiro.
- `services/composition.py` (validação das linhas na ordem da §4.4: insumo da empresa, ativo, sem repetição, unidade da grandeza, líquida não zerada; FC derivado com 4 casas e quantidade bruta na base) e `services/recipes.py` (casos de uso).
- Código `REC-NNN` pelo contador da empresa; toda escrita trava as fichas da empresa até o `commit` (`pg_advisory_xact_lock`).
- Sub-receita cria o insumo semi-preparado pelo contrato do estoque, com o saldo inicial valorado pelo custo teórico; estoque inicial com custo teórico zero recusado (`THEORETICAL_COST_REQUIRED`, P2). Renomear, inativar e reativar a sub-receita sincroniza o insumo.
- Erros `RECIPE_NOT_FOUND`, `RECIPE_ALREADY_EXISTS`, `ITEM_ALREADY_EXISTS`, `CATEGORY_NOT_FOUND` (campo `category_id`), `COMPOSITION_ITEM_NOT_FOUND`, `COMPOSITION_ITEM_INACTIVE`, `DUPLICATE_ITEM`, `UNIT_NOT_ALLOWED`, `NET_QUANTITY_ZERO`, `THEORETICAL_COST_REQUIRED` e `FIELD_NOT_APPLICABLE`.
### Alterado
- `load_recipes`, `load_lines` e `get_recipe` leem com `populate_existing` (valores na escala das colunas também logo depois de uma escrita).
### Testes
- Casos 01 a 53 em `test_recipes_create.py`, `test_recipes_update.py`, `test_recipes_status.py`, `test_recipes_costing_preview.py` e `test_recipes_concurrency.py` (dois cadastros e duas edições simultâneas com `commit` real).
- Suíte do backend (`TEST_DB=local`): 1085 testes verdes.
### Decisões
- Caso 14 com FC 3,00 em vez de 2,00: 0,0005 arredonda meio para cima para 0,001 (revisão 2 da spec). Aprovado pelo usuário em 2026-10-23; FC derivado segue com 4 casas no banco e 2 na tela (decisão 12).

## 2026-10-22 — Tech-spec 02 Ficha, composição, regras da árvore e custeio na leitura
**Módulos afetados:** recipes (backend), alembic
### Adicionado
- Tabelas `recipes`, `recipe_items`, `recipe_steps` e `recipe_code_counters` (migração `10a128b0c920`), com os `CHECK` de cada tipo de ficha (`ck_recipes_type_fields_consistent`), tempo de preparo (`prep_time_minutes`, 0 a 5999) e FKs `RESTRICT` para `inventory_items` (o estoque responde `409 ITEM_IN_USE`).
- Repositório: `lock_company_recipes` (advisory lock por empresa), `next_code_number` (upsert do contador), `closure_down` e `where_used` (CTEs recursivas limitadas a 5 níveis), `where_used_longest`, `load_recipes`, `load_lines`, `recipes_by_item`, `count_recipes_by_category`.
- `costing.py` (contas puras: financeiro do Prato Final e da Sub-receita, selo de saúde, faixa da margem, código `REC-001`, FC e líquida) e `services/costing.py` (`compute_costs` e `cost_lines`, custo calculado na leitura em número fixo de consultas, sem gravar custo).
- `services/tree.py`: `check_cycles` (caminho na mensagem, "Referência circular: Base de Tomate → Molho Pomodoro → Base de Tomate.") e `check_depth` (limite de 5 níveis de sub-receitas).
- Erros `CATEGORY_IN_USE`, `CATEGORY_INACTIVE`, `CIRCULAR_REFERENCE` e `MAX_DEPTH_EXCEEDED`.
### Alterado
- `RecipeCategoryOut` com `recipe_count`; `DELETE /categories/{id}` de categoria com fichas responde `409 CATEGORY_IN_USE`.
### Decisões
- Níveis acima de uma sub-receita pela cadeia mais longa, não pela menor distância do `where_used` (revisão 2 da spec): um atalho na árvore não deixa passar um sexto nível. Aprovado pelo usuário em 2026-10-23, com o limite de 5 níveis mantido (decisão 4).
### Testes
- Casos 01 a 36 em `test_recipe_models.py`, `test_recipe_costing_math.py`, `test_recipe_costing.py`, `test_recipe_tree.py`, `test_recipe_costing_volume.py` e `test_recipe_categories.py`, mais o teste da cadeia mais longa.
- Suíte do backend (`TEST_DB=local`): 1022 testes verdes.
### Verificado
- Migração no banco local: `upgrade` → `downgrade -1` → `upgrade`; `alembic check` sem diferença.

## 2026-10-22 — Tech-spec 01 Módulo `recipes` e categorias de ficha
**Módulos afetados:** recipes (backend, módulo novo), main.py, alembic
### Adicionado
- Módulo `src/modules/recipes/` (`public.py` vazio, `constants.py`, `errors.py`, `database/`, `schemas/`, `services/`, `routers/`), que importa o `auth` e o `inventory` só pelos `public.py`.
- Tabela `recipe_categories` (migração `16af38b96385`), com `uq_recipe_categories_company_normalized_name` e `ck_recipe_categories_name_not_blank`.
- Rotas `/api/v1/recipes/categories`: lista paginada (busca e status), `options`, cadastro, sugeridas (Entradas, Pratos Principais, Massas, Sobremesas, Bebidas, "Bases, Molhos & Caldos"), renomear, ativar/inativar e excluir. Leitura para todos os papéis; escrita só para o admin. Mesmos códigos de erro das categorias de insumo; sem auditoria (decisão 33).
- `/api/v1/recipes` em `NO_STORE_PREFIXES` (`Cache-Control: no-store`).
### Testes
- Casos 01 a 24 em `tests/modules/recipes/test_recipe_categories.py` e `test_recipe_category_models.py`; `tests/modules/recipes/conftest.py` reaproveita as fixtures do estoque.
- Suíte do backend (`TEST_DB=local`): 972 testes verdes.
### Verificado
- Migração no banco local: `upgrade` → `downgrade -1` → `upgrade`; `alembic check` sem diferença.
