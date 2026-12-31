# `backend/src/modules/sales/` — Vendas (só análise)

> Lançamentos de vendas (arquivo do caixa ou registro manual), pareamento de produtos e consumo esperado dos insumos pelas fichas técnicas.

## Propósito

O administrador lança as vendas de um período e o módulo guarda o consumo esperado pelas fichas do dia da confirmação. O `sales` **não grava no estoque** (decisão 118 da Contagem; Sales 20): a Contagem lê o esperado e o faturamento pelo `public.py`. Fichas e insumos são lidos só pelo `public.py` de `recipes` e `inventory`. Todas as rotas são do admin, menos a leitura do estado das vendas.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público: o que as vendas dizem sobre várias janelas de dias (motivos, faturamento, cobertura e esperado por insumo), quanto cada prato vendeu e os dias lançados (Sales 44, para o `dashboard`); `sales_replacement`, só para o `main.py` |
| `router.py` | Router do admin (`/api/v1/sales`), sem cache, e o `status_router` (admin e estoquista, só `GET /status`) |
| `schemas/` | Corpos de entrada e saída |
| `services/` | Casos de uso: `importing` (leitura do arquivo do caixa, com `readers`, `codes` e `numbers`), `pairing` e `links` (pareamento e vínculos, com `similarity`), `options` e `periods` (registro manual e período), `planning`, `review` e `confirming` (plano, conferência e confirmação), `missing_values` (produtos sem valor) e `value_confirmation` (confirmar o faturamento depois), `expected` (a leitura única para a Contagem), `history` e `reversing` (histórico, resultado e cancelamento), `clock` (o único relógio do módulo e o dia operacional), `closed_days` (dias sem vendas), `coverage_days` (dias faltantes e até onde o atraso está coberto, Sales 40), `overlaps` (lançamentos com dias em comum declarados diferentes), `status` (estado das vendas e ritmo) e `item_replacement` (recusa a troca de unidade do insumo ligado ao caixa, Sales 22) |
| `database/` | Models (lançamentos, produtos, linhas por insumo, vínculos, dias sem vendas, pares declarados diferentes, perfil de colunas e contador `VD`) e o repository |
| `errors.py` | Fábricas dos erros do módulo |
| `constants.py` | Limites e `format_code` |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth`, `inventory` e `recipes`, sempre por `public.py`.
- Quem usa, por `public.py`: o `stock_count` (a partir da Stock-Count 18) e o `dashboard` (Sales 44).

## Testes

`backend/tests/modules/sales/`. Rodar: `cd backend && uv run pytest tests/modules/sales`.

## Docs e specs

- [`docs/sales/ACORDO.md`](../../../../.agent/docs/sales/ACORDO.md): decisões do módulo
- [`specs/sales/`](../../../../.agent/specs/sales/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
