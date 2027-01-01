# `backend/src/modules/production/` — Ordens de produção da cozinha

> Abertura, acompanhamento e fechamento de ordens de produção, com lotes e validade.

## Propósito

Registra, etiqueta e estima: a ordem não reserva, não exige saldo e não baixa o bruto (acordo da contagem e da etiqueta, decisões 88 a 93). A conclusão cria o lote, com a validade do modo da ficha (156), e a Entrada pelo custo da ficha; com semi-preparado na ficha ela exige o check "etiqueta lida", uma declaração (157). O semi-preparado sai pela leitura comum da etiqueta, fora da ordem. Cancelar com perda grava o bruto da ficha no livro, até o saldo que existe (158). No app só admin e estoquista abrem, concluem e cancelam (159). Estoque e fichas são lidos só pelo `public.py` de cada um.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público, lido por `operational` (aparelho) e `stock_count` (estimativas) |
| `routers/` | Rotas de `orders` (prévia, abertura, lista, detalhe, conclusão e cancelamento) |
| `schemas/` | Corpos de entrada e saída das ordens |
| `services/` | Casos de uso: `opening` (prévia e abertura), `reading`, `closing` (conclusão com o check e cancelamento com perda no livro), `estimates` (o que a contagem lê), `nested_use` (valor dos preparos usados em outros preparos, para o Painel, Production 27), `lots` (o lote da ordem), `shelf_lives` e `item_replacement` (ordens pendentes na troca de unidade do insumo, Production 26) |
| `database/` | Models (ordens, itens, contador de código e validades) e o repository |
| `dependencies.py` | `ProductionWriterContext` (admin e estoquista): quem escreve pelo app |
| `quantities.py` | Quantidades de uma ordem (`required_base`) |
| `errors.py` | Fábricas dos erros do módulo |
| `constants.py` | Limites e `format_code` |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth`, `inventory` e `recipes`, sempre por `public.py`.
- Quem usa, por `public.py`: `operational` e `stock_count`.

## Testes

`backend/tests/modules/production/`. Rodar: `cd backend && uv run pytest tests/modules/production`.

## Docs e specs

- [`production/SUMMARY.md`](../../../../.agent/docs/production/SUMMARY.md): estado atual do módulo (ordens, lotes, revisão e aparelho)
- [`production/ACORDO-LOTES.md`](../../../../.agent/docs/production/ACORDO-LOTES.md): decisões da parte 3 (lotes, validade e etiquetas)
- [`specs/production/`](../../../../.agent/specs/production/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
