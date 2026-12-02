# `backend/src/modules/recipes/` — Fichas técnicas

> Receitas, composição, árvore de sub-receitas e custeio teórico.

## Propósito

Módulo das fichas técnicas (`tech-spec`). O custo não é gravado: é calculado na leitura, por funções puras. A sub-receita cria e sincroniza um insumo semi-preparado no `inventory`. A árvore tem ciclo proibido e limite de 5 níveis.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público, lido por `production` e `operational` |
| `routers/` | Rotas de `categories` e `recipes` |
| `schemas/` | Corpos de entrada e saída de categorias e fichas |
| `services/` | Casos de uso: `recipes`, `categories`, `composition`, `tree` (ciclo e profundidade), `costing` (com as faixas de saúde da empresa), `listing`, `shelf_lives`, `production_recipes` e `defaults` (markup padrão de uma ficha nova) |
| `database/` | Models (categorias, fichas, itens, passos, contador de código e validades) e o repository |
| `costing.py` | Aritmética de custeio e margem: funções puras, sem banco e sem `float` |
| `dependencies.py` | `RecipeWriterContext`: quem cadastra e edita (admin e estoquista; o cozinheiro só lê) |
| `errors.py` | Fábricas dos erros do módulo (`circular_reference`, `max_depth_exceeded`...) |
| `constants.py` | Limites e valores fixos |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth`, `inventory` e `settings` (parâmetros operacionais), sempre por `public.py`.
- Quem usa, por `public.py`: `production` e `operational`.

## Testes

`backend/tests/modules/recipes/`. Rodar: `cd backend && uv run pytest tests/modules/recipes`.

## Docs e specs

- [`tech-spec/SUMMARY.md`](../../../../.agent/docs/tech-spec/SUMMARY.md): estado atual do que está pronto
- [`specs/tech-spec/`](../../../../.agent/specs/tech-spec/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
