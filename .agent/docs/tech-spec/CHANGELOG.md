# Tech-spec — Histórico de alterações

> Entradas anteriores a 2026-12-30: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-31 — Tech-spec 39: CMV % e selo do prato para o Painel (backend)
**Módulos afetados:** tech-spec (backend, módulo `recipes`). Sem rota, sem migração.
### Adicionado
- `dish_cmv` no `public.py`: o CMV % e o selo de qualquer custo e preço, com o arredondamento e os limites da ficha.

## 2026-12-31 — Textos do prato com mais de 1 porção e custo incompleto no contrato (união com a `feat/dashboard`)
**Módulos afetados:** tech-spec (backend e frontend, `recipes`)
### Alterado
- O aviso da ficha antiga diz que custo, CMV e consumo esperado das vendas dividem a ficha pelas porções. O rendimento antigo fica só como registro (Tech-spec 37 §6.7).
- `get_dish_financials` devolve CMV % e selo nulos quando falta o custo de algum insumo, como a lista de fichas (Tech-spec 24, Revisão 2).

## 2026-12-30 — Importação e revisão das fichas juntas
**Módulos afetados:** tech-spec (backend e frontend, `recipes`). Sem migração além das duas da revisão. Detalhes no [relatório](./RELATORIO-INTEGRACAO.md).
### Adicionado
- Histórico: a ficha importada nasce com "Ficha cadastrada"; dividir um prato antigo, ou dizer que ele já é de 1, também fica registrado ("Dividida para 1 prato" ou "Corrigida para 1 prato").
- O aviso de prato com mais de 1 porção aparece no detalhe da ficha, com o mesmo diálogo do formulário.
- O diálogo marca o custo de 1 prato quando falta o custo de algum insumo.
### Alterado
- "Cada venda conta a ficha inteira", no lugar de "a receita inteira".
### Corrigido
- A composição volta a rolar pelo teclado no celular, agora também no detalhe.
### Pendente
- Textos da Tech-spec 37 §6.7: esperam a Sales 24, da `feat/dashboard`.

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

## 2026-12-30 — Nomes novos na importação
**Módulos afetados:** tech-spec (backend e frontend, `recipes`), só a importação. Sem migração e sem mudança de rota.
### Alterado
- A tela, a planilha e as mensagens dizem **preparo**, **insumo** e **preço de venda** ([ADR-005](../inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md) do `inventory`).
- Com todas as fichas do arquivo já cadastradas, a barra diz isso, em vez de pedir para corrigir erros.
### Removido
- A planilha da versão 1 não é mais aceita: a mensagem oferece o modelo novo.
### Decisões
- Entra na `develop` só junto com a `feat/recipes-review`: até lá, o Estoque e as outras telas de Fichas ainda dizem "Produção".

## 2026-12-30 — Ajustes da verificação da importação, lote B
**Módulos afetados:** tech-spec (backend e frontend, `recipes`) e inventory (frontend). Achados 3, 4, 7 a 10, 13 a 15, 17 e 18 do [relatório](./VERIFICACAO-IMPORTACAO.md), aprovados pelo usuário. Sem migração e sem mudança de rota.
### Alterado
- Prévia: embaixo da situação não há mais o motivo do erro nem a contagem de avisos; os detalhes mostram. Abaixo de 1280 px, a situação e o botão de detalhes vêm logo depois do nome.
- Prévia: o aviso de fichas desmarcadas junto fica preso acima da barra e diz "dependem de".
- Resultado: três ou mais produções sem limites viram uma linha, com link para a lista do Estoque.
- Markup vazio não é mais aviso. Produções que se usam uma à outra mostram o erro uma vez cada, sem o bloqueio repetido.
- Modelo: a coluna Conferência aceita o prato com o nome do próprio insumo, e as quantidades usam o formato "Geral".
### Adicionado
- Pergunta antes de sair, cancelar ou recarregar a conferência com fichas desmarcadas.
- "Cadastrar insumo" abre o cadastro com o nome que faltava.

## 2026-12-27 — Tech-spec 24: custo, preço e CMV % dos pratos no contrato público (backend)
**Módulos afetados:** tech-spec (backend, `recipes`). Sem rota nem migração.
### Adicionado
- `get_dish_financials` no `recipes/public.py`: custo de uma porção, preço do cardápio, CMV % e selo de cada prato, com os mesmos números da tela da ficha. Por ids (ativos ou não) ou de todos os pratos ativos.
