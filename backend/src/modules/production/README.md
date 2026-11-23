# `backend/src/modules/production/` — Ordens de produção da cozinha

> Abertura, acompanhamento e fechamento de ordens de produção, com lotes e validade.

## Propósito

Abre a ordem reservando estoque e fecha lançando consumo e produção no livro-razão do `inventory`, sempre pelo `public.py` dele. Estoque e fichas são lidos e reservados só pelo `public.py` de cada um.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público, lido por `operational` |
| `routers/` | Rotas de `orders` |
| `schemas/` | Corpos de entrada e saída das ordens |
| `services/` | Casos de uso: `opening` (prévia e abertura), `reading`, `closing` (conclusão e cancelamento), `lots` (o lote da ordem) e `shelf_lives` |
| `database/` | Models (ordens, itens, contador de código e validades) e o repository |
| `quantities.py` | Quantidades de uma ordem e situação de estoque de cada requisito (`required_base`, `stock_status`) |
| `errors.py` | Fábricas dos erros do módulo |
| `constants.py` | Limites e `format_code` |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth`, `inventory` e `recipes`, sempre por `public.py`.
- Quem usa, por `public.py`: `operational`.

## Testes

`backend/tests/modules/production/`. Rodar: `cd backend && uv run pytest tests/modules/production`.

## Docs e specs

- [`production/SUMMARY.md`](../../../../.agent/docs/production/SUMMARY.md): estado atual do módulo (ordens, lotes, revisão e aparelho)
- [`production/ACORDO-LOTES.md`](../../../../.agent/docs/production/ACORDO-LOTES.md): decisões da parte 3 (lotes, validade e etiquetas)
- [`specs/production/`](../../../../.agent/specs/production/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
