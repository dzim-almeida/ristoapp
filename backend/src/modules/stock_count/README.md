# `backend/src/modules/stock_count/` — Contagens de estoque

> Grupos, rotinas, execuções, medição, conferência e validação das contagens físicas de estoque.

## Propósito

O módulo planeja e registra as contagens físicas dos restaurantes e mostra a divergência contra o saldo registrado. Ele lê o estoque pelo `public.py` do `inventory` e, desde a Stock-Count 16, **só a validação e o estorno escrevem no livro-razão** (`post_stock_count` e `reverse_stock_count`, tudo ou nada): a diferença de cada insumo contado, com a data do corte, e o desfazer dela. Lê também as OPs pelo `public.py` do `production` (avisos e consumo estimado). Admin e estoquista entram; o cozinheiro fica de fora (decisão 13).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público, lido pelo `dashboard`: CMV por período, relatório, últimas contagens, pendências e regras de calendário (Stock-Count 29) |
| `routers/` | Routers do módulo (`/api/v1/stock-count`), um por recurso, sem cache: `groups`, `routines` (rotinas, agenda, Visão Geral, responsáveis e CMV por período), `executions` (execuções, ocorrências, resultado, validação, correção, estorno, relatório e trilha), `items` (itens, medição, etiquetas, envio, recontagem, rodadas e lotes), `declared_losses` (aba "Perdas declaradas" de Movimentações: lista com a situação e resumo) |
| `schemas/` | Corpos de entrada e saída: `common` (busca e referência), `groups`, `routines`, `schedule`, `executions`, `items`, `results`, `report`, `cmv`, `declared_losses` |
| `services/` | Casos de uso: `groups`, `routines`, `recurrence` (datas previstas, função pura), `schedule` (agenda virtual e indicadores), `composition` (composição congelada), `executions` (avulsa, ocorrência e ciclo de vida), `access` (quem pode agir), `events` (trilha só de inserção), `measurements` (medir, excluir e enviar), `markers` (marco do insumo), `count_labels` (etiquetas lidas), `movement_check` (marcador do livro-razão), `divergence` (fórmulas, funções puras), `review` (resultado, lotes, rodadas e trilha), `recount`, `write_off` (plano da baixa: referência, etiquetas, pendências e avisos, sem gravar), `validation` (pendências, validar e baixar, e corrigir), `reversal` (estorno da contagem inteira), `report` (relatório da contagem e CMV da semana, calculados na leitura), `cmv` (CMV por período: janelas entre cortes, rateio, estimativa e selo), `closing_day` (o dia que a contagem fecha: dia operacional, opções e cortes por dia, funções puras), `declared_losses` (situação de cada perda declarada na contagem e cartões da aba, pela mesma regra do relatório), `contract` (leituras do `public.py`: últimas contagens e pendências) |
| `database/` | Models (grupos, rotinas, execuções, itens, rodadas, medições, etiquetas, eventos e contador `CT`) e o repository |
| `dependencies.py` | Papéis do módulo (`member_dependency`: admin e estoquista) |
| `errors.py` | Fábricas dos erros do módulo |
| `constants.py` | Fuso padrão, limites e `format_code` (`CT-NNNN`) |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth` e `inventory`, sempre por `public.py`.
- Quem usa, por `public.py`: `dashboard`.

## Testes

`backend/tests/modules/stock_count/`. Rodar: `cd backend && uv run pytest tests/modules/stock_count`.

## Docs e specs

- [`docs/stock-count/ACORDO.md`](../../../../.agent/docs/stock-count/ACORDO.md): decisões do módulo
- [`specs/stock-count/`](../../../../.agent/specs/stock-count/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
