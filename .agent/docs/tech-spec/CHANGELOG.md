# Tech-spec — Histórico de alterações

> Entradas anteriores a 2026-11-05: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-23 — Tech-spec 23: fichas na troca de unidade do insumo (backend)
**Módulos afetados:** tech-spec (backend, `recipes`). Sem migração.
### Adicionado
- Toda ficha que usa o insumo, ativa ou não, passa para o insumo novo com a quantidade convertida; FC mantido. A pessoa confere e corrige antes. Quantidade que zeraria precisa ser informada (`409 UNIT_CHANGE_ZERO_QUANTITY`).
### Alterado
- Criar, editar, mudar a situação e importar ficha esperam uma troca de unidade em curso.

## 2026-12-19 — Barra de ações flutuante (Tech-spec 22)
**Módulos afetados:** tech-spec (frontend, `recipes`)
### Alterado
- O formulário da ficha usa a `BaseActionBar` (via `RecipeFormFooter`); Importar fichas fica como estava.

## 2026-12-13 — Abas sem contagem, do tamanho do texto, e sem tag de módulo (frontend)
**Módulos afetados:** tech-spec (frontend, feature `recipes`)
### Alterado
- Abas Pratos e Produção (Visão Geral das fichas e Categorias de Ficha) mostram só o nome: sai o "38" e o "3 de 15". O limite de 15 continua valendo e é explicado no aviso da tela; a contagem segue lida para ele.
- As abas ocupam a largura do próprio texto, e não a linha inteira (`self-start`).
- "Módulo culinário" sai do cabeçalho das telas de fichas, categorias e modos de conservação.

## 2026-12-12 — Tech-spec 21: abas Pratos e Produção e categorias de ficha por grupo (frontend)
**Módulos afetados:** tech-spec (frontend, feature `recipes`)
### Adicionado
- Visão Geral com as abas Pratos e Produção (`BaseSegmentedControl` por `RecipeGroupSwitch`, contagem no rótulo, `?tipo=`, Pratos por padrão): cards, colunas, rodapé ("pratos"/"preparos") e vazio por aba; "Sem validade" na Produção; filtro de categoria só com as do grupo da aba; saúde financeira só em Pratos; "Ficha técnica" abre o formulário no tipo da aba.
- Formulário: categoria do grupo do tipo, aviso ao trocar o tipo ("A categoria foi removida: não pertence ao grupo de …"), categoria atual "(inativa)" ou "(fora do grupo)" mantida, "Nova categoria" no grupo do tipo.
- Categorias de Ficha com abas (`?grupo=`), "N de 15" e aviso do limite, "Vincular existente" (`RecipeLinkCategoryDialog`), "Tirar do grupo" com confirmação e a explicação do `409`, "Também em …" e aviso ao renomear categoria dos dois grupos; "Usar categorias sugeridas" só sem categoria em nenhum grupo.
- Stories (`RecipesView` por aba, `RecipeCategoriesView`, `RecipeGroupSwitch`) e testes.
### Alterado
- Importação de fichas: sem criar nem reativar categoria; erros da API e o link "Abrir Categorias de Ficha" (admin, nova aba); texto de apoio atualizado.
- O aparelho da cozinha não mudou (sem abas, select de tipo, categorias sem grupo).
### Removido
- O select "Todos os tipos" do aplicativo e `category_action`/`can_manage_category` da prévia da importação.

## 2026-12-12 — Tech-spec 20: categorias de ficha por grupo e categoria do produzido (backend)
**Módulos afetados:** tech-spec (backend, `recipes`), inventory (contrato do insumo produzido, D1)
### Adicionado
- Grupos fixos de categoria de ficha, `dish` (Pratos) e `production` (Produção), por `recipe_category_groups`, até 15 categorias por grupo. Migração `ea03d8e7e882` vincula cada categoria aos tipos de ficha que a usam.
- `group` em `GET /categories` e `GET /categories/options` (sem ele, como antes: o aparelho não muda); `POST /categories` com `group` obrigatório; sugeridas por grupo; `POST /categories/{id}/groups` e `DELETE /categories/{id}/groups/{group}`; `groups` em cada categoria.
- A ficha só aceita categoria ativa e vinculada ao grupo do seu tipo (`422 CATEGORY_NOT_IN_RECIPE_GROUP`), no cadastro, na edição e na importação (só Pratos).
- `GET /recipes/summary?recipe_type=`: `without_shelf_life` e `counts` (os dois tipos, ativas e inativas) para as abas.
- O insumo produzido nasce na categoria de estoque com o nome da categoria da sub-receita (criada ou reativada se preciso), vinculada ao grupo Produção, e a acompanha quando ela muda (`set_semi_prepared_category`). Revisão de dados `ca51f522588d` acerta os produzidos existentes.
### Removido
- Categoria de sistema "Semi-preparados" no código (`SEMI_PREPARED_CATEGORY_NAME`) e as ações de criar ou reativar categoria na prévia da importação de fichas.

## 2026-12-10 — Revisão de nomenclatura das fichas e prato sem porção ([ADR-002](../inventory/adr/ADR-002-NOMENCLATURA-DE-INSUMOS-E-FICHAS.md))
**Módulos afetados:** tech-spec (frontend, feature `recipes`)
### Alterado
- Tipos: "Prato Final" vira **"Prato"** e "Sub-receita" vira **"Produção"** (cadastro, filtro, selo, composição, avisos, "Salvar Produção"). "Insumo semi-preparado" vira "insumo produzido" nos textos.
- Lista de fichas: colunas "Código / ID" e "Prato / Receita" viram **"Código"** e **"Receita"**.
- Ingredientes e composição: "Insumo / Sub-receita" vira "Insumo / Produção".
### Alterado (backend)
- Mensagens de erro de `recipes`: "Prato rende sempre 1 prato." e "níveis de produções" (Inventory 45). Códigos não mudam.
### Removido
- Prato: o campo "Nº de porções" (a Produção mantém) e os cartões "Custo por porção" e "Outras taxas"; a grade financeira fica com 6 cartões. A API e os valores gravados não mudam; um prato novo grava 1 porção.

## 2026-12-11 — Primeira aba na importação Excel

- A prévia e o cadastro de fichas técnicas leem somente a primeira aba de arquivos Excel. Vários blocos nessa aba continuam aceitos.

## 2026-12-11 — Importação de fichas técnicas em CSV

- A importação aceita CSV com os mesmos blocos do modelo Excel e mantém a associação de colunas de ingredientes.

## 2026-12-11 — Nomes e categorias na importação

- Os nomes das fichas ficam com inicial maiúscula e o restante em minúsculas na prévia e no cadastro pela importação.
- A prévia exibe as categorias com inicial maiúscula e reconhece registros ativos em qualquer caixa.
- A associação de categorias e o uso do preço de venda ideal dispensam avisos. O cadastro de categorias fica na tela de categorias.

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

