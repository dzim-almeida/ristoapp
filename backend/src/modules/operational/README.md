# `backend/src/modules/operational/` — Dispositivo compartilhado da cozinha e PIN

> Pareamento de aparelhos, PIN dos operadores e as ações da cozinha sem login de usuário.

## Propósito

O aparelho é pareado por um código de uso único e passa a falar com a API por um cookie próprio. Cada operador confirma a ação com o PIN, com bloqueio progressivo. As leituras e gravações da cozinha reaproveitam `inventory`, `recipes` e `production` pelo `public.py`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público do módulo |
| `routers/` | Rotas: `devices` (admin), `reading` (leituras do aparelho), `declared` (gravações sem PIN, com cozinheiro declarado) e `protected` (ações com cozinheiro e PIN, inclusive o lote de etiquetas, a perda declarada pelo insumo e a perda pelo lote) |
| `schemas.py` | Corpos de entrada e saída do módulo |
| `services/` | Casos de uso: `devices`, `pins`, `operators`, `actions` (gravações do aparelho, com o cozinheiro por trás), `labels` (lote de etiquetas, tudo ou nada) e `events` (histórico só-inserção dos aparelhos) |
| `database/` | Models (aparelhos, códigos e tentativas de pareamento, eventos, PINs, bloqueios e seleções de operador) e o repository |
| `dependencies.py` | `get_operational_device`, `get_device_read_context` e `get_counter_session` |
| `security.py` | Código de pareamento, token do aparelho e cookie do aparelho (hash e HMAC) |
| `errors.py` | Fábricas dos erros do módulo (`invalid_pin`, `pairing_blocked`...) |
| `constants.py` | Limites do modo operacional |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth`, `inventory`, `production` e `recipes`, sempre por `public.py`.
- Ninguém importa o `operational`.

## Testes

`backend/tests/modules/operational/`. Rodar: `cd backend && uv run pytest tests/modules/operational`.

## Docs e specs

- [`operational/SUMMARY.md`](../../../../.agent/docs/operational/SUMMARY.md): estado atual do que está pronto
- [`specs/operational/`](../../../../.agent/specs/operational/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
