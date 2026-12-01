# `backend/src/modules/stock_count/` — Contagens de estoque

> Grupos, rotinas, execuções, medição, conferência e validação das contagens físicas de estoque.

## Propósito

O módulo planeja e registra as contagens físicas dos restaurantes e mostra a divergência contra o saldo registrado. Ele **só lê** o estoque, sempre pelo `public.py` do `inventory`, e **nunca escreve no livro-razão** (acordo, decisão 1): o saldo só muda pelo ajuste manual de Movimentações. Admin e estoquista entram; o cozinheiro fica de fora (decisão 13).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público (vazio: nenhum módulo consome o `stock_count`) |
| `routers/` | Routers do módulo (`/api/v1/stock-count`), um por recurso, sem cache: `groups`, `routines` (rotinas, agenda, Visão Geral e responsáveis), `executions` (execuções, ocorrências, resultado, validação, correção e trilha), `items` (itens, medição, etiquetas, envio, recontagem, rodadas e lotes) |
| `schemas/` | Corpos de entrada e saída: `common` (busca e referência), `groups`, `routines`, `schedule`, `executions`, `items`, `results` |
| `services/` | Casos de uso: `groups`, `routines`, `recurrence` (datas previstas, função pura), `schedule` (agenda virtual e indicadores), `composition` (composição congelada), `executions` (avulsa, ocorrência e ciclo de vida), `access` (quem pode agir), `events` (trilha só de inserção), `measurements` (medir, excluir e enviar), `markers` (marco do insumo), `count_labels` (etiquetas lidas), `movement_check` (marcador do livro-razão), `divergence` (fórmulas, funções puras), `review` (resultado, lotes, rodadas e trilha), `recount`, `validation` (validar e corrigir) |
| `database/` | Models (grupos, rotinas, execuções, itens, rodadas, medições, etiquetas, eventos e contador `CT`) e o repository |
| `dependencies.py` | Papéis do módulo (`member_dependency`: admin e estoquista) |
| `errors.py` | Fábricas dos erros do módulo |
| `constants.py` | Fuso padrão, limites e `format_code` (`CT-NNNN`) |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth` e `inventory`, sempre por `public.py`.
- Quem usa, por `public.py`: nenhum módulo.

## Testes

`backend/tests/modules/stock_count/`. Rodar: `cd backend && uv run pytest tests/modules/stock_count`.

## Docs e specs

- [`docs/stock-count/ACORDO.md`](../../../../.agent/docs/stock-count/ACORDO.md): decisões do módulo
- [`specs/stock-count/`](../../../../.agent/specs/stock-count/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
