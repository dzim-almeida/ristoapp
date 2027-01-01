# `backend/src/modules/recipes/` — Fichas técnicas

> Receitas, composição, árvore de sub-receitas e custeio teórico.

## Propósito

Módulo das fichas técnicas (`tech-spec`). O custo não é gravado: é calculado na leitura, por funções puras. A sub-receita cria e sincroniza um insumo semi-preparado no `inventory`. A árvore tem ciclo proibido e limite de 5 níveis.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público, lido por `production`, `sales`, `operational`, `stock_count` e `dashboard` |
| `routers/` | Rotas de `categories` e `recipes` |
| `schemas/` | Corpos de entrada e saída de categorias, fichas, histórico e importação |
| `services/` | Casos de uso: `recipes`, `categories`, `composition`, `tree` (ciclo e profundidade), `costing`, `imports`, `import_layout` (abas, colunas e limites da planilha: a mesma definição gera e lê), `import_template` (o Excel com as listas da empresa), `import_reader` (abas em linhas por chave), `import_values` (números, unidades, nomes e divisão: funções puras), `import_plan` (validação, dependências e corpos prontos), `single_dish` (prato gravado com mais de 1 porção vira ficha de 1 prato), `listing`, `shelf_lives`, `production_recipes`, `dish_financials` (custo, preço e CMV % dos pratos para outros módulos, Tech-spec 24), `item_use` (uso direto ou só em preparo), `history` (quem mudou o quê numa ficha, Tech-spec 32), `deletion` (excluir a ficha nunca usada, Tech-spec 33) e `item_replacement` (as fichas na troca de unidade do insumo, Tech-spec 23) |
| `database/` | Models (categorias, vínculos de categoria com os grupos fixos Pratos e Preparos, fichas, itens, passos, contador de código, validades e o histórico somente-inserção) e o repository |
| `costing.py` | Aritmética de custeio e margem: funções puras, sem banco e sem `float` |
| `dependencies.py` | `RecipeWriterContext`: quem cadastra e edita (admin e estoquista; o cozinheiro só lê) |
| `errors.py` | Fábricas dos erros do módulo (`circular_reference`, `max_depth_exceeded`...) |
| `constants.py` | Limites e valores fixos |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth` e `inventory`, sempre por `public.py`.
- Quem usa, por `public.py`: `production`, `sales`, `operational` e, a partir da Stock-Count 18, `stock_count`; e o `dashboard`.

## Testes

`backend/tests/modules/recipes/`. Rodar: `cd backend && uv run pytest tests/modules/recipes`.

## Docs e specs

- [`tech-spec/SUMMARY.md`](../../../../.agent/docs/tech-spec/SUMMARY.md): estado atual do que está pronto
- [`specs/tech-spec/`](../../../../.agent/specs/tech-spec/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
