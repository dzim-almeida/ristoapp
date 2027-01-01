# `backend/src/modules/stock_count/` — Contagens de estoque

> Execuções por cartão, medição, conferência e validação das contagens físicas de estoque (rotinas e grupos de contagem ficaram só como histórico).

## Propósito

O módulo registra as contagens físicas dos restaurantes e mostra a divergência contra o saldo registrado. Ele lê o estoque pelo `public.py` do `inventory` e, desde a Stock-Count 16, **só a validação e o estorno escrevem no livro-razão** (`post_stock_count` e `reverse_stock_count`, tudo ou nada): a diferença de cada insumo contado, com a data do corte, e o desfazer dela. Lê também as OPs pelo `public.py` do `production` (avisos e consumo estimado). Cada contagem tem nome e cada cartão (grupo congelado) tem responsável e envio (remodelagem, Stock-Count 49). Admin e estoquista entram em tudo; o cozinheiro entra só nas rotas de contagem (lista, detalhe, itens, etiquetas, envio e reabertura do cartão) e só vê e mede o cartão de que é responsável, sem valores (Stock-Count 50).

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `public.py` | Contrato público: `get_item_consumption` e `ItemConsumption` (Stock-Count 39), o consumo por insumo nos últimos ciclos validados, lido pelo `purchasing`; as contagens completas, o grupo gravado de cada insumo e os dias de vendas do ciclo (Stock-Count 73) e o CMV dos ciclos numa leitura só (Stock-Count 74), para o `dashboard`; `stock_count_replacement`, só para o `main.py` |
| `routers/` | Routers do módulo (`/api/v1/stock-count`), um por recurso, sem cache: `overview` (Visão Geral, responsáveis e CMV por ciclo fechado), `executions` (execuções, resultado, validação, correção, estorno, relatório e trilha), `items` (itens, medição, etiquetas, envio, dia de vendas, recontagem, rodadas e lotes) |
| `schemas/` | Corpos de entrada e saída: `common` (busca e referência), `overview`, `executions`, `items`, `results`, `report`, `cmv`, `drafts` |
| `services/` | Casos de uso: `overview` (indicadores da Visão Geral e responsáveis), `composition` (composição congelada pelos escopos `all`, `item_groups` e `items`, todos divididos em cartões pelos grupos de insumo), `executions/` (pasta: `reading`, `writing`, `ad_hoc` e `life_cycle`, reexportados pelo `__init__`), `access` (quem pode agir), `events` (trilha só de inserção), `measurements` (medir, excluir e enviar), `cards` (cartão do item e dos usuários, envio, reabertura pelo responsável ou pelo admin, reatribuição e limpeza do envio na recontagem), `markers` (marco do insumo), `count_labels` (etiquetas lidas), `movement_check` (marcador do livro-razão), `sales_day` (último dia de vendas do fechamento: dia operacional, sugestão, limites, gravação e leitura), `divergence` (fórmulas, funções puras), `review` (resultado, lotes, rodadas e trilha), `recount`, `write_off` (plano da baixa: referência, etiquetas, pendências e avisos, sem gravar), `validation` (pendências, validar e baixar, e corrigir), `review_draft` (rascunho das decisões da conferência, Stock-Count 64), `reversal` (estorno da contagem inteira), `closings` (fechamento de ciclo e contagem tardia), `report` (relatório da contagem e o ciclo que ela fecha, calculados na leitura), `consumption` (consumo por ciclo validado, base do relatório e do `public.py`), `cmv` (CMV por ciclo fechado, pelos insumos que o fechamento do fim exigiu: `build_cycles` puro, revisões e as duas leituras), `cycle_sales` (vendas ao lado do CMV: janela do ciclo, motivos, cobertura e o resumo do período, funções puras), `cycle_reads` (contagens completas e o que cada uma exigiu, sem o livro, para o `dashboard`), `cmv_reading` (insumos, caminho do CMV, vendas, previsto e estoque contado, com o cálculo do `cmv`, para o `dashboard`), `item_replacement` (grupos e contagens abertas na troca de unidade do insumo) e `lineage` (o insumo antigo e o novo somados como um só, funções puras; Stock-Count 44) |
| `database/` | `model/`: models por agregado (`enums`, `groups` e `routines` só como histórico, sem rota, `executions` com os itens dos fechamentos, `items` com rodadas, medições e etiquetas, `events` com o contador `CT`, `drafts` com o rascunho da conferência); o `__init__` reexporta tudo e registra as tabelas. `repository/`: consultas por agregado (`common`, `executions`, `items`, `review`, `validation`, `report`, `closings`, `item_replacement`, `drafts`), sem `commit`, reexportadas pelo `__init__` |
| `dependencies.py` | Papéis do módulo: `member_dependency` (admin e estoquista) e `card_dependency` (os dois mais o cozinheiro, só nas rotas de contagem). Finalizar (`submit`), cancelar e reatribuir cartão são só do admin (Stock-Count 51) |
| `errors.py` | Fábricas dos erros do módulo |
| `constants.py` | Fuso padrão, limites e `format_code` (`CT-NNNN`) |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → repository → model` ([regras do backend](../../../../.agent/rules/backend-architecture.md)).
- Usa `src/core` (envelopes, erros, sessão do banco, mixins de model).
- Depende de `auth`, `inventory`, `production`, `recipes` e `sales`, sempre por `public.py`.
- Quem usa, por `public.py`: `purchasing` (consumo por ciclo, Stock-Count 39) e `dashboard` (contagens completas e CMV dos ciclos, Stock-Count 73 e 74).

## Testes

`backend/tests/modules/stock_count/`. Rodar: `cd backend && uv run pytest tests/modules/stock_count`.

## Docs e specs

- [`docs/stock-count/ACORDO.md`](../../../../.agent/docs/stock-count/ACORDO.md): decisões do módulo
- [`specs/stock-count/`](../../../../.agent/specs/stock-count/README.md): índice e ordem das specs
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
