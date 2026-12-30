# Tech-spec — Histórico de alterações

> Entradas anteriores a 2026-12-11: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-30 — Tech-spec 38 (em parte): página de detalhe, exclusão, duplicação e histórico (frontend)
**Módulos afetados:** tech-spec (frontend, `recipes`)
### Adicionado
- `/fichas-tecnicas/{id}` abre uma página de leitura: cartões de valores, composição, modo de preparo, validade, custos e preço, descrição e histórico de alterações. É a mesma para o cozinheiro (sem valores) e para o aparelho.
- Menu da ficha, na lista e no detalhe: Editar, Duplicar, Inativar ou Reativar e Excluir (só admin). Ficha já usada não é excluída: a tela diz o motivo e oferece "Inativar".
### Alterado
- A edição fica em `/fichas-tecnicas/{id}/editar` (admin e estoquista). Salvar volta à ficha com "Alterações salvas."; o diálogo da ficha nova oferece "Ver ficha".
- O formulário perde o modo de leitura.
### Pendente
- Aviso de prato com mais de 1 porção no detalhe: depende da importação ([relatório](./RELATORIO-AJUSTES-IMPORTACAO.md)).
- Ajustar `HISTORY_STARTED_ON` (`constants.ts`) para a data da publicação.

## 2026-12-30 — Tech-spec 37 (em parte): formulário com custos que fecham, saída protegida e cópia (frontend)
**Módulos afetados:** tech-spec (frontend, `recipes`)
### Adicionado
- Alerta "Falta o custo de…" com os insumos sem custo; preço sugerido, lucro e margem ficam em "—".
- Cartão "Outros valores" nas fichas antigas que têm esse custo, até ser zerado.
- CMV ao lado da margem, com uma frase quando os dois discordam.
- Linha "Custo dos insumos" na composição, com o valor da API; o nome do insumo abre a ficha ou o estoque em nova aba.
- `/fichas-tecnicas/nova?copiar={id}`: cadastro preenchido com outra ficha.
### Alterado
- Preparo: parcelas numa linha e resultados na outra; "Custo por porção" é o custo total dividido pelas porções.
- Unidades com uma grafia só (kg, g, L, ml, un); sai o selo de nível de estoque da composição.
- Qualquer saída com alterações pergunta antes: voltar, menu, link, botão do navegador e fechar a aba.
### Corrigido
- O erro de uma linha aparecia no insumo errado depois de remover outra.
- Abrir uma ficha já lida dava erro no console e não zerava a prévia de custos.
### Pendente
- §6.7 (textos da Tech-spec 30): depende da integração com a importação.

## 2026-12-30 — Tech-spec 36: lista de fichas com custo, rendimento e validade (frontend)
**Módulos afetados:** tech-spec (frontend, `recipes`)
### Adicionado
- Preparos: custo total, rendimento, custo por kg, L ou un e validade (o modo padrão e quantos outros). Pratos: Saúde e Situação em colunas separadas.
- "Custo incompleto" na lista, no filtro (`?saude=custo-incompleto`) e na legenda dos cards; ícone de alerta nos custos parciais.
- Cartões no celular (abaixo de 640 px) e colunas próprias no aparelho, com o tipo da ficha.
### Alterado
- Cards "CMV médio dos pratos" e "Lucro médio por prato"; Equilibrado em cinza; código embaixo do nome; botão "Nova ficha técnica".
- Rodapé e erro no padrão das outras tabelas ("Exibindo 1 a 20 de 38 pratos"; erro dentro da tabela, com "Tentar novamente").
### Corrigido
- O filtro "Todas as situações" aparecia cortado em Fichas, Categorias, Modos de conservação, Insumos e Produções (efeito da Tech-spec 35).

## 2026-12-30 — Tech-spec 35: nomes de cozinha em todas as telas (frontend, em parte)
**Módulos afetados:** tech-spec, inventory, production, stock-count, purchasing, team e operational (frontend). Só texto: nenhum comportamento muda.
### Alterado
- Fichas: "Produção" → "Preparo", "Receita" → "Ficha técnica", "Ingrediente" → "Insumo", "Preço no cardápio" → "Preço de venda", "dose" → "porção", "Tipo de embalagem" → "Recipiente de serviço" (ADR-005 §2.1).
- "Status" → "Situação" em títulos de coluna e filtros. As URLs não mudam.
### Pendente
- Telas de importação (§6.3), que chegam com a `feat/recipes-import-remodel`.

## 2026-12-30 — Tech-spec 33: excluir ficha nunca usada (backend)
**Módulos afetados:** tech-spec (backend, `recipes`). Sem migração.
### Adicionado
- `DELETE /recipes/recipes/{id}` (só admin): apaga a ficha e, no preparo, o insumo produzido com o saldo inicial. O nome fica livre; o código não volta.
- Recusas `409`: `RECIPE_USED_IN_COMPOSITION`, `RECIPE_IN_USE` (ordem de produção, venda ou produto do caixa) e `RECIPE_ITEM_IN_USE` (movimentação, lote ou contagem).

## 2026-12-30 — Tech-spec 32: histórico de alterações da ficha (backend, em parte)
**Módulos afetados:** tech-spec (backend, `recipes`). Migração `6b805a432c9b`.
### Adicionado
- `GET /recipes/recipes/{id}/history` (admin e estoquista): quem mudou o quê, com valores antes e depois; tabela somente-inserção.
- Cadastro, edição, ativar e inativar e troca de unidade do insumo gravam uma entrada por ficha.
### Pendente
- Registro na importação nova (`write_recipe`) e na divisão do prato antigo (`single_dish.py`), que chegam com a `feat/recipes-import-remodel`.

## 2026-12-30 — Tech-spec 31: custo incompleto e dados da lista de fichas (backend)
**Módulos afetados:** tech-spec (backend, `recipes`). Sem migração.
### Adicionado
- Lista: custo total, rendimento, custo por kg/L/un (preparo) e prazos de validade por modo; filtro `health=incomplete`; `incomplete_cost` no resumo.
### Alterado
- Prato com insumo sem custo não é mais avaliado: preço sugerido, lucro, margem, faixa, CMV % e saúde vêm `null` (lista, detalhe, prévia e aparelho) e ele sai das médias. Custo médio R$ 0,00 continua valendo como custo.

## 2026-12-25 — Busca de insumo sem categoria na composição
**Módulos afetados:** tech-spec (frontend, `recipes`)
### Corrigido
- A busca de insumos da ficha dizia "Nenhum insumo encontrado." quando a resposta trazia um insumo sem categoria (opcional desde a Inventory 47). Agora ele aparece com "Sem categoria".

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

