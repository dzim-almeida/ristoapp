# `backend/src/modules/sales/` — Vendas e baixa de estoque

> Lançamentos de vendas (arquivo do caixa ou registro manual), pareamento de produtos e baixa dos insumos pelas fichas técnicas.

## Propósito

O administrador lança as vendas de um período e o módulo baixa os insumos no livro-razão do `inventory`, sempre pelo `public.py` dele (o `sales` nunca grava no livro). Fichas e insumos são lidos só pelo `public.py` de `recipes` e `inventory`. Todas as rotas são do admin, menos a leitura do estado das vendas.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público (vazio: nenhum módulo consome o `sales`) |
| `router.py` | Router do admin (`/api/v1/sales`), sem cache, e o `status_router` (admin e estoquista, só `GET /status`) |
| `schemas/` | Corpos de entrada e saída |
| `services/` | Casos de uso: `importing` (leitura do arquivo do caixa, com `readers` e `codes`), `pairing` e `links` (pareamento e vínculos, com `similarity`), `options` e `periods` (registro manual e período), `planning`, `review` e `confirming` (plano, conferência e confirmação), `shortfalls` (divergências), `history` e `reversing` (histórico, resultado e estorno), `status` (estado das vendas e ritmo) |
| `database/` | Models (lançamentos, produtos, linhas por insumo, resoluções de divergência, vínculos, perfil de colunas e contador `VD`) e o repository |
| `errors.py` | Fábricas dos erros do módulo |
| `constants.py` | Limites e `format_code` |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth`, `inventory` e `recipes`, sempre por `public.py`.
- Quem usa, por `public.py`: nenhum módulo.

## Testes

`backend/tests/modules/sales/`. Rodar: `cd backend && uv run pytest tests/modules/sales`.

## Docs e specs

- [`docs/sales/ACORDO.md`](../../../../.agent/docs/sales/ACORDO.md): decisões do módulo
- [`specs/sales/`](../../../../.agent/specs/sales/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
