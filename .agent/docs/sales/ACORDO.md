# Acordo — `sales` (vendas e baixa de estoque)

_Atualizado em 2026-11-19 · Status: **fechado**. Aprovados pelo usuário: ADR-001 e ADR-002, os itens "(a confirmar)", as revisões da §6.4 e os textos e estados de tela. Implementação autorizada sem os frames que faltavam._

> **Revisão (2026-11-30), aprovada pelo usuário:** vendas passam a ser só análise e não gravam mais no livro-razão; saem a baixa, a cobertura por saldo, as divergências e a resolução (ver [ADR-002 da Contagem](../stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) e [acordo da contagem](../stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisão 118, que mantém as 59 a 62 do acordo da baixa, arquivado e removido da pasta de docs de `stock-count`, no histórico do git). O código segue este texto até a Sales 20.

O admin lança as vendas por arquivo CSV/Excel do caixa ou por registro manual; o sistema baixa os insumos pelas fichas técnicas. As specs citam as decisões pelo número.

**Origem:** `[V]` documento de visão · `[L1]`–`[L3]` lotes fechados pelo usuário em 2026-11-18 (L1: escopo, rascunho, ficha inativa, revenda, ritmo; L2: estado entre passos, `is_resale`, quem vê o aviso, reenvio, sugestão de ficha; L3: arredondamento, limite, período, menu, resolução de divergências) · `[L4]` resposta do usuário à revisão, 2026-11-18 · `[A]` proposta do agente, "(a confirmar)". Metas "a validar" do documento de visão não são decisões (§6.2).

---

## 1. Contexto

**Material lido:** [documento de visão](./anexos/DOCUMENTO-DE-VISAO.md) (cópia do Claude Docs de 2026-11-17); amostra "Curva ABC de Vendas" do caixa, 17/11/2026 (CSV e XLSX, removidos da pasta de docs, no histórico do git; achados em §1.3); SUMMARY de [estoque](../inventory/SUMMARY.md), [movimentações](../transactions/SUMMARY.md), [fichas técnicas](../tech-spec/SUMMARY.md), [produção](../production/SUMMARY.md) e [operacional](../operational/SUMMARY.md); [acordo da produção](../production/ACORDO.md) e [parte 3](../production/ACORDO-LOTES.md), modelo de contrato entre módulos (decisões 5, 6, 13, 24 e 25); `rules/backend-architecture.md` e `rules/api-contract.md`. Código citado nos fatos.

### 1.2. Fatos do sistema

| # | Fato | Fonte |
|---|------|-------|
| F1 | `MovementType` tem 7 valores e `StockOrigin` só `production`. Os `CHECK` do livro (`movement_type_valid`, `origin_valid`) saem desses enums, que também geram o `origin_valid` de `stock_reservations` e `stock_lots` | `inventory/database/model.py:171-218, 276, 363` |
| F2 | Toda linha entra por `ledger.append`, com o insumo travado. `CHECK balance_after >= 0`: o livro nunca fica negativo | `services/ledger.py`; `model.py:201` |
| F3 | `reverse_movement` recusa linha com `origin` (`is_reversible` falso), com a mensagem de OP `PRODUCTION_MOVEMENT_NOT_REVERSIBLE`. Estorno por linha, só admin, com senha | `services/movements.py:341, 409`; `errors.py:203` |
| F4 | `replay_average(lines, skip=)` refaz o custo médio sem **um** id; o índice `uq_stock_movements_reversal_of_id` garante um estorno por linha | `valuation.py:50`; `model.py:203` |
| F5 | Saída (`AllocationOrder.OUTGOING`): "Sem lote", depois lotes válidos por vencimento, só o guardado, nunca o vencido. `_outgoing_parts` **levanta erro** se não cobre. A conta do que cabe (saldo − separado − vencido guardado) está em `create_movement`. Só a Saída manual desconta reservas | `services/lots.py:121-168`; `movements.py:208-242` |
| F6 | O estoque aceita g e ml **inteiros** e `un` com até 3 casas | `units.py:44` |
| F7 | A produção grava uma Saída por reserva, com `origin`, `reference_id` e `reference_code` | `production_ledger.py:152-190` |
| F8 | `get_production_recipes` devolve `gross_base` de qualquer tipo e status; recusar é de quem chama. O prato final tem rendimento fixo de 1 un; fichas antigas podem ter outro | `recipes/services/production_recipes.py`; `recipes/constants.py:31` |
| F9 | Concluir OP sem saldo físico responde `409 INSUFFICIENT_STOCK` | `production/services/closing.py:198` |
| F10 | Não há fuso horário por empresa ([acordo da produção](../production/ACORDO.md), F13) | — |
| F11 | `python-multipart` já está no `uv.lock` (via `fastapi[standard]`). Não há biblioteca de Excel. O backend não limita o corpo | `backend/uv.lock:386`; `pyproject.toml` |
| F12 | O cliente HTTP do frontend fixa `Content-Type: application/json` | `shared/api/client.ts:20` |
| F13 | O schema das Movimentações aceita só `origin: 'production'`; origem nova quebra a lista | `movement.schema.ts:51`; `utils.ts:189` |
| F14 | A rota aceita `meta.roles`; o backend tem `AdminContext` | `features/movements/route.ts:11`; `auth/dependencies.py:75` |
| F15 | O código da OP vem de contador por empresa e ano (upsert com `RETURNING`); `reference_code` tem até 30 caracteres | `production/database/repository.py:22`; `inventory/constants.py:49` |
| F16 | Excluir insumo com chave estrangeira devolve `ITEM_IN_USE`, cujo texto fala só de fichas | `inventory/errors.py:238`; `services/items.py:769` |
| F17 | `test_architecture` confere a lista do `public.py` de cada módulo | `tests/test_architecture.py` |

### 1.3. O que as amostras mostram

| # | Achado | Efeito |
|---|--------|--------|
| A1 | CSV e Excel: mesmos dados, 169 linhas, **0 células diferentes** | Uma regra de leitura para os dois |
| A2 | `.xlsx` (Office 2007+), uma aba, cabeçalho na linha 1, sem fórmulas, códigos como texto | `.xls` não é necessário |
| A3 | Cabeçalho `codigo,nome,valor,quantidade,total,ordem,percentual,classe,acumuladoTotal,acumuladoPercentual`; CSV com vírgula, ponto decimal, CRLF, ASCII, sem BOM | Colunas detectáveis pelo cabeçalho (19) |
| A4 | Códigos: 25 com zero à esquerda (`001577`), 144 sem (`768`, `1107`), um com letra (`394O`) | Chave normalizada (20) |
| A5 | 17 linhas sem `valor` (15 também sem `total`); 5 com R$ 0,01; 3 nomes entre parênteses; 17 linhas "1/2 ..." (10,4% da receita); quantidades quebradas (`6.5`, `0.5`, `10.5`) | Confirma o documento de visão |
| A6 | Sem código nem nome repetido | Código repetido sinaliza relatório errado (20) |
| A7 | Nome do arquivo e da aba trazem data, mas o relatório pode ser de período | Período vem da tela (22) |

---

## 2. Decisões

### A. Arquitetura e escopo

1. **Módulo `sales`** `[V]`: `backend/src/modules/sales/`, `frontend/src/features/sales/`, docs e specs em `sales`. Menu "Vendas".
2. **Só admin opera** `[V]`: `AdminContext` em todas as rotas, exceto a leitura do estado (31). `meta.roles: ['admin']`.
3. **`sales` nunca grava no livro-razão** `[V]`: usa o contrato do `inventory/public.py`, como a `production`. `inventory` nunca importa `sales`. Dependências: `auth`, `inventory`, `recipes`. `operational` não é tocado `[L1 item 5]`.
4. **Escopo** `[L1 item 1A]`: série completa, cada mudança na spec do módulo dono (Transactions 16 a 18, Inventory 23 a 26, UI-14). Specs do aviso de saldo ficam no fim do roteiro, para adiar sem travar o núcleo.
5. **Tipo e origem novos** `[V]`: `sale_consumption` ("Consumo por venda") e origem `sales`. Referência = lançamento `VD-AAAA-NNN` (contador por empresa e ano, como a OP; único; nunca reaproveitado). Os `CHECK` do livro aceitam `sales`; **reservas e lotes continuam só com `production`**, por lista própria no model, para o enum compartilhado não afrouxar as duas tabelas (a confirmar `[A]`).
6. **Baixa parcial** `[V]`: a função do `inventory` baixa o que o guardado válido cobre e devolve o resto; o livro nunca fica negativo (F2). O resto vira divergência no `sales` (o texto cita a decisão 16; a divergência é a 17, a confirmar).
7. **Uma linha do livro por insumo por lançamento**, na confirmação `[V]`. Resolução de divergência soma linhas com a mesma referência. `sale_posting_lines` guarda o detalhe por produto.
8. **Estorno só do lançamento inteiro** `[V]`: `reverse_sale_posting` no `inventory` (`services/sales_ledger.py`), com uma linha `reversal` por linha original (inclusive as da resolução), nos mesmos lotes; custo médio refeito como se o conjunto não existisse (`replay_average` aceita conjunto). **Com senha do admin** `[L4]` (o documento de visão dizia "sem senha"): pede a senha do próprio admin e a justificativa (mínimo de 10 caracteres, como no estorno de movimentação, a confirmar `[A]`) e mostra antes o resumo do que será desfeito. O `sales` confere a senha com `auth.public.verify_user_password`, antes de travar os insumos (o Argon2 é lento), e recusa com `422 INVALID_PASSWORD`, o mesmo código do estorno de movimentação. A linha de estorno leva a mesma origem e referência (a confirmar `[A]`). Linha solta: `409 SALE_MOVEMENT_NOT_REVERSIBLE`. [ADR-001](./adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md).
9. **Sem rascunho, sem estado no servidor entre passos** `[L1 item 2B]`: o arquivo não é guardado, só nome, tamanho e SHA-256. O envio devolve linhas, hash, nome e hora; a tela os repassa sem selo assinado `[L2 item 1C]`. Recarregar a página é reenviar o arquivo; vínculos e perfil de colunas continuam salvos. Primeira rota multipart do projeto; entra na `api-contract` ([ADR-002](./adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md)).
10. **Confirmação em rota única** `[L2 item 1C]`: `POST /sales/postings` recebe linhas, período e origem (`file`, com hash, nome e hora do envio; ou `manual`). Registro manual e importação usam a mesma conferência e confirmação.

### B. Regras de baixa

11. **Fórmula** `[V]`: para cada linha da ficha, `quantidade vendida × gross_base ÷ yield_base`, na unidade base, com a quantidade **bruta**. Sub-receita entra como insumo semi-preparado, sem descer aos ingredientes (decisão 6 da produção).
12. **Ficha** `[V][L1 item 3A]`: lê a ficha atual na confirmação. Ficha inativa **continua baixando**, com aviso na conferência. Só prato final com ficha ativa pode ser ligado a produto novo.
13. **Ordem de lote** `[V]`: a da Saída manual (F5); só o guardado, nunca o vencido; **ignora reservas** de OP. Só lote vencido → divergência `ONLY_EXPIRED`. Efeito conhecido: a venda pode consumir saldo reservado, e a OP só conclui após Entrada ou Ajuste (`409 INSUFFICIENT_STOCK`, F9).
14. **Custo e validade** `[V]`: custo médio do momento da confirmação; validade na data do lançamento. Medir pela data da venda fica para depois (a função já recebe `now`).
15. **Conferência é previsão** `[V]`: mesma conta da confirmação, sem gravar. A confirmação recalcula com os insumos travados (um por vez, em ordem de id) e grava o que saiu. Falta de saldo nunca impede o lançamento.
16. **Arredondamento** `[L3 item 1A]`: soma por insumo no lançamento inteiro e arredonda **uma vez** (half up) para g ou ml inteiros, ou 3 casas em `un`. Prévia e baixa mostram o mesmo número; a diferença de gramas que isso causa é a mesma que o documento já aceita como "custo aproximado". Quantidade vendida > 0, até 3 casas, aceita quebrada (6,5 pratos).
17. **Divergência** `[V][L3 item 5A]`: por insumo e lançamento (`requested`, `posted`, `shortfall`; motivo `NO_STOCK` ou `ONLY_EXPIRED`). "Resolver divergência" é **por insumo**, em lista de pendências: baixa do lançamento mais antigo para o mais novo, até onde o saldo cobrir, ao custo médio do dia. Pode ser parcial. Sem resolução automática.

### C. Importação e pareamento

18. **Formatos** `[V][A]`: CSV (vírgula, ou `;` como em §6.4; decimal com ponto ou vírgula, sem separador de milhar; UTF-8 com ou sem BOM; Windows-1252 como alternativa, a confirmar) e `.xlsx` (primeira aba, cabeçalho na linha 1). PDF e `.xls` são recusados com `IMPORT_FILE_UNSUPPORTED`. `.xlsx` lido com `openpyxl` em modo só leitura `[L4]`, dependência confirmada pelo usuário em 2026-11-18.
19. **Colunas** `[V][A]`: obrigatórias código, nome e quantidade; opcionais valor e total (sem total, cobertura só por unidades). Detecção pelo cabeçalho, sem acento e sem caixa. O admin confirma na primeira vez; a escolha fica salva por empresa. Sem código e quantidade, o arquivo é recusado com "gere o relatório agrupado por Produto/Serviço" (§6.3).
20. **Código do produto** `[A]` (a confirmar): texto. A chave é o código sem espaços e **sem zeros à esquerda** (A4); o original aparece na tela; código com letra é aceito. Código repetido após normalizar recusa o arquivo (`IMPORT_DUPLICATED_CODES`).
21. **Limites** `[L3 item 2B]`: 5 MB e 5.000 linhas. O corpo é lido com teto antes de qualquer leitura; no `.xlsx`, também com teto de tamanho descompactado.
22. **Período** `[V][L3 item 3B]`: informado na tela, só datas. Início ≤ fim; fim no máximo amanhã (folga de fuso, F10); no máximo 92 dias. Sugestão: dia seguinte ao fim do último lançamento confirmado e não estornado, até ontem (o backend devolve `posted_until`; o navegador calcula "ontem").
23. **Mesmo arquivo** `[V][L2 item 4C]`: pelo SHA-256. Bloqueia com `409 FILE_ALREADY_POSTED` se há lançamento confirmado e não estornado com o mesmo hash. Se foi estornado, libera com o aviso "Este arquivo já foi lançado em 15/11 e estornado em 16/11".
24. **Sobreposição de período** `[V]`: só avisa, mostrando os lançamentos que já cobrem o período. Não bloqueia nem substitui.
25. **Vínculos** `[V]`: por empresa, com chave no código do caixa (20). Destinos: **ficha** (prato final ativo), **insumo de revenda** (28) ou **Ignorar**. Salvos na hora, mesmo sem confirmar. Produto sem vínculo impede a confirmação. Mais vendidos primeiro; cobertura por receita e unidades. Linhas sem valor e sem total ficam no topo, com o aviso "sem valor de venda, pode ser brinde ou item de combo". "Ignorar" é sugerido só para marcadores (R$ 0,01 e nome entre parênteses).
26. **Sugestão de ficha pelo nome** `[L2 item 5A]`: calculada no `sales` sobre `recipes.public.list_recipes`, sem tocar `recipes`. Nome idêntico (normalizado) ou similaridade ≥ 0,8 entram em "aceitar todas"; de 0,4 a 0,8, "revisar", confirmar uma a uma. A equivalência com o `pg_trgm` do estoque não é exata (conferir na spec).
27. **Casos decididos no documento** `[V]`: "Pizza grande" e "Pizza grande 2 sabores" (contadores) ficam em Ignorar; o combo do rodízio fica em Ignorar, e cada prato listado sem preço liga à própria ficha; "1/2 ..." exige ficha própria ou Ignorar; bebida e revenda ligam direto a insumo (1 vendido = 1 baixado).

### D. Insumo de revenda

28. **Flag `is_resale`** `[L1 item 4B][L2 item 2B]`: coluna no insumo `raw` (com `CHECK` e migração no `inventory`; nunca no semi-preparado), padrão `false`, editável no cadastro e no detalhe (admin e estoquista), com filtro na lista. O pareamento oferece "Marcar como item de revenda e ligar" por função de escrita no `public.py` do `inventory`, com auditoria. Desmarcar é livre; vínculos existentes continuam. Só vale com base `un` (§6.4).
29. **Registro manual** `[V][L4, corrigido em 2026-11-18]`: o admin **pesquisa e adiciona**; a lista só mostra o adicionado, com a quantidade ao lado, e cada linha pode ser removida (a lista pré-preenchida foi descartada). Busca de campo único, até 20 resultados por grupo: pratos finais ativos, insumos `is_resale` ativos e, à parte, insumos brutos ativos ainda não marcados ("Marcar como revenda e adicionar", decisão 28). Item já adicionado mostra "Já adicionado". Enter adiciona e leva o cursor à quantidade. Segue para a mesma conferência e confirmação.

### E. Estado e instrumentação

30. **Estado e ritmo** `[V][L1 item 5A]`: `GET /sales/status` devolve `posted_until`, `last_confirmed_at` e o ritmo da empresa (`daily`, `weekly`, `monthly`; padrão `weekly`; tabela `sales_settings`; ajuste na tela de Vendas). Atrasado = mais que o ritmo (1, 7 ou 30 dias) mais a tolerância (1, 2 ou 5 dias), constantes do código.
31. **Quem vê** `[L2 item 3C]`: admin e estoquista leem o estado; cozinheiro recebe `403`. O aviso "vendas lançadas até 10/11, há 7 dias" aparece ao lado do saldo, na Visão Geral e no detalhe, para os dois papéis. O lembrete "Última venda lançada há 9 dias" aparece só para admin. O aparelho da cozinha não mostra aviso `[L1 item 5]`. Componente novo em `shared/components`.
32. **Instrumentação** `[V]`: cada lançamento grava `uploaded_at` (hora do envio, do servidor), `confirmed_at`, cobertura por receita e unidades e divergências. Mede as hipóteses da §6.2; nenhuma meta vira critério de aceite.

### F. Telas e contrato

33. **Menu e rotas** `[L3 item 4A]`: "Vendas", ordem 35 (entre Movimentações e Contagem), só admin. `/vendas` (histórico), `/vendas/novo` (envio ou manual), `/vendas/novo/pareamento`, `/vendas/novo/conferencia`, `/vendas/:postingId` (resultado e estorno), `/vendas/divergencias`.
34. **Conferência, resultado e histórico** `[V]`: a conferência mostra primeiro o resumo (período e sobreposição, cobertura, consumo e custo, quantos insumos com divergência ou abaixo do mínimo). "Ver tudo" abre a tabela por insumo, problemas primeiro, com filtro "só com problema"; semi-preparado mostra de qual lote sai. O resultado lista insumos abaixo do mínimo (com atalho para o estoque), consumo e custo. O histórico mostra período, quem lançou, cobertura, situação e estorno.
35. **Movimentações** `[A]`: o schema zod passa a aceitar a origem `sales`, rótulo "Consumo por venda", filtro de origem e nota de que a linha só se desfaz pelo lançamento. Sai **antes** de qualquer confirmação em ambiente real (F13).
36. **Upload no frontend** `[A]`: `FormData` por `axios`, sem dependência nova, com o `Content-Type` do JSON removido na chamada (F12; conferir com teste descartável).

---

## 3. Endpoints e códigos de erro

### 3.1. `sales` (prefixo `/api/v1/sales`, `Cache-Control: no-store`)

Todas com `AdminContext`, exceto `GET /status`.

| Método e rota | O que faz |
|---------------|-----------|
| `POST /imports` | Multipart. Devolve colunas, linhas, hash, nome, hora e avisos (arquivo já lançado). Guarda o perfil de colunas |
| `POST /links/resolve` | Devolve vínculos existentes, sugestões, cobertura e ordem do pareamento |
| `POST /links`, `DELETE /links/{link_id}` | Cria ou troca o vínculo de um produto; remove |
| `POST /links/accept-suggestions` | Aplica as sugestões de alta confiança |
| `POST /links/ignore`, `POST /links/undo` | Ignora ou desfaz vários vínculos, tudo ou nada, devolvendo o pareamento (acrescentados em 2026-11-20 e 2026-11-22: Sales 16 e 18) |
| `GET /options/products?search=` | Busca do manual e do pareamento: pratos ativos, insumos de revenda e, à parte, brutos não marcados (até 20 por grupo). Lê `recipes.public.list_recipes` e `inventory.public.list_items` |
| `POST /postings/preview` | Conferência, sem gravar |
| `POST /postings` | Confirma e baixa (`201`) |
| `GET /postings`, `GET /postings/{posting_id}` | Histórico e resultado |
| `POST /postings/{posting_id}/reversal` | Estorna o lançamento inteiro (corpo: senha do admin e justificativa) |
| `GET /shortfalls`, `POST /shortfalls/resolve` | Pendências por insumo e resolução |
| `GET /status` | `posted_until`, `last_confirmed_at`, ritmo. Admin e estoquista |
| `GET /settings`, `PATCH /settings` | Ritmo de lançamento |

### 3.2. `inventory` e `transactions`

- `sale_consumption` e origem `sales` no livro; `MovementOut` e filtro de origem → Transactions 16.
- `PATCH /items/{id}` e `POST /items` aceitam `is_resale`; `ItemOut`, lista e filtro → Inventory 24.
- Contrato Python: `preview_sale_consumption`, `post_sale_consumption`, `reverse_sale_posting`, `mark_resale` → Inventory 23, Transactions 18, Inventory 24.

### 3.3. Códigos de erro previstos

| Código | Status | Quando |
|--------|--------|--------|
| `IMPORT_FILE_UNSUPPORTED` | 422 | PDF, `.xls` ou outro formato |
| `IMPORT_FILE_TOO_LARGE` | 422 | Acima de 5 MB |
| `IMPORT_TOO_MANY_ROWS` | 422 | Acima de 5.000 linhas |
| `IMPORT_COLUMNS_NOT_FOUND` | 422 | Sem colunas de código e quantidade |
| `IMPORT_DUPLICATED_CODES` | 422 | Código repetido no arquivo |
| `PERIOD_INVALID` | 422 | Início depois do fim, ou fim depois de amanhã (com `field`) |
| `PERIOD_TOO_LONG` | 422 | Mais de 92 dias |
| `FILE_ALREADY_POSTED` | 409 | Mesmo hash de lançamento confirmado e não estornado |
| `PRODUCT_NOT_LINKED` | 409 | Produto sem vínculo na confirmação |
| `LINK_TARGET_INVALID` | 422 | Ficha inativa ou de outro tipo, ou insumo que não é de revenda |
| `POSTING_NOT_FOUND` | 404 | Inexistente ou de outra empresa |
| `POSTING_ALREADY_REVERSED` | 409 | Estorno repetido |
| `INVALID_PASSWORD` | 422 | Senha incorreta no estorno (nunca `401`: o frontend lê `401` como sessão expirada) |
| `SALE_MOVEMENT_NOT_REVERSIBLE` | 409 | Estorno de linha solta no livro |
| `NOTHING_TO_POST` | 422 | Todos os produtos em "Ignorar" |

Os códigos acrescentados em §6.4 completam esta lista.

---

## 5. Mapeamento das specs

Numeração provisória, a fixar ao escrever cada spec. Detalhes e ordem no [roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO.md).

| Ordem | Spec | Camada | Decisões |
|-------|------|--------|----------|
| 1 | Transactions 16 | Backend | 5, 8 |
| 2 | Transactions 17 | Frontend | 35 |
| 3 | Inventory 23 | Backend | 6, 7, 13 a 16 |
| 4 | Transactions 18 | Backend | 8 |
| 5 | Inventory 24 | Backend | 28 |
| 6 | Inventory 25 | Frontend | 28 |
| 7 | Sales 01 | Backend | 1 a 3, 5 |
| 8 | Sales 02 | Backend | 9, 18 a 21, 23 |
| 9 | Sales 03 | Backend | 12, 20, 25 a 27 |
| 10 | Sales 04 | Backend | 22, 24, 29 |
| 11 | Sales 05 | Backend | 11 a 16, 34 |
| 12 | Sales 06 | Backend | 7, 10, 15, 32 |
| 13 | Sales 07 | Backend | 17 |
| 14 | Sales 08 | Backend | 8, 34 |
| 15 | Sales 09 | Backend | 30, 31 |
| 16 | Sales 10 | Frontend | 33 |
| 17 | Sales 11 | Frontend | 9, 21, 22, 36 |
| 18 | Sales 12 | Frontend | 25 a 28 |
| 19 | Sales 13 | Frontend | 29 |
| 20 | Sales 14 | Frontend | 34 |
| 21 | Sales 15 | Frontend | 8, 17 |
| 22 | UI-14 | Frontend | 31 |
| 23 | Inventory 26 | Frontend | 31 |
| 24 | Sales 16 | Backend | 25 (ignorar em lote) |
| 25 | Sales 17 | Frontend | 25 a 27 |
| 26 | Sales 18 | Backend | 25 (desfazer em lote) |
| 27 | UI 16 | Frontend | — (linha expansível no `BaseTable`) |
| 28 | Sales 19 | Frontend | 25 a 27 (pareamento v2) |

Sales 16 a 19 e UI 16 vieram da revisão do usuário ("Correções para Vendas" e o pareamento com o relatório real).

---

## 6. Pendências

### 6.1. Para o usuário decidir

1. ~~**Leitura do `.xlsx`**~~ **Fechado em 2026-11-18: `openpyxl`** (opção A, confirmada pelo usuário). Descartadas: `zipfile` com `xml.etree` (frágil com arquivos do Excel real e exige defesa própria contra zip bomb e XML malicioso) e `python-calamine` (lê `.xls`, que não é necessário, e é código nativo). **Instalada em 2026-11-19** (openpyxl 3.1.5), após teste descartável: 169 linhas iguais às do CSV; o expat 2.8.1 recusa expansão de entidades, então `defusedxml` não foi necessário.
2. **Revisar os "(a confirmar)"**: decisões 5 (lista própria nos `CHECK`), 8 (10 caracteres; origem na linha de estorno), 18 (Windows-1252), 20 (código repetido recusa) e 36.
3. **Telas** `[L4]`: decisão de 2026-11-18, o agente desenha no Figma (não em HTML), seguindo o padrão existente; o usuário valida antes de cada spec de frontend. Rodadas aprovadas: Histórico, Novo lançamento, Pareamento, Registro manual, Conferência, Resultado, estorno, Divergências, Resolver divergência, Visão Geral com aviso, UI-14 e Ritmo de lançamento (board do arquivo RistoApp, listados em `docs/sales/figma/LINKS.md`). As specs de frontend deixaram de estar bloqueadas pelo desenho.

### 6.2. Hipóteses do documento de visão (a validar, não são decisões)

| Hipótese | Origem | Tratamento |
|----------|--------|------------|
| Lançamento de rotina em até 5 minutos | "Rapidez" | Medido por `uploaded_at` e `confirmed_at` (32). Sem critério de aceite |
| Mais de 90% da receita e das unidades geram baixa depois do primeiro mês | "Cobertura" | Medido pela cobertura gravada (32) |
| Menos insumos com divergência a cada lançamento | "Divergências em queda" | Medido pelas divergências gravadas |
| Intervalo entre lançamentos dentro do ritmo escolhido | "Uso regular" | Medido pelo histórico e pelo ritmo (30) |
| Diferença entre saldo e contagem diminui | "Estoque mais confiável" | Só na fase 2 (contagem física) |
| "92% da receita", "há 7 dias", "há 9 dias" | Exemplos de texto de tela | Não são limites; o atraso vem da decisão 30 |

### 6.3. Para as specs

- **Relatório agrupado por categoria:** só há a amostra por produto. Critério provisório: faltar código ou quantidade, ou código repetido (19, 20). Uma amostra do relatório agrupado, se o usuário tiver, permite um detector mais preciso.
- **Excel (Sales 02):** teste descartável para `float` (ex.: `3180.3199999999997`), teto de tamanho descompactado e arquivo salvo pelo Excel real.
- **Multipart (Sales 11):** `Content-Type` do `axios` com `FormData` (F12).
- **Tolerâncias do atraso** (1, 2 e 5 dias) são constantes do código; ajustar é mudar uma linha.
- **Atualizações após as ADRs:** `rules/api-contract.md` (upload multipart), `rules/backend-architecture.md` §4 (contratos de `inventory` e `sales`), `AGENT.md` §1, `CODEMAP.md` e `tests/test_architecture.py`.

### 6.4. Revisões feitas ao escrever as specs (2026-11-18)

Nenhuma muda decisão numerada; todas detalham.

| Tema | O que ficou decidido | Spec |
|------|----------------------|------|
| 18 | CSV aceita também `;` (Excel em português), escolhido pelo cabeçalho | Sales 02 D5 |
| §3.3 | Códigos novos: `IMPORT_EMPTY`, `LINK_NOT_FOUND`, `ITEM_NOT_FOUND`, `ITEM_NOT_MARKABLE`, `DUPLICATED_LINE`, `SHORTFALL_NOT_FOUND`, `SHORTFALL_NOT_COVERED` | Sales 02 a 08 |
| 28 | Item de revenda só com base `un` ("1 vendido = 1 baixado" não tem conversão em g ou ml) | Sales 03, 04, 05; Inventory 24 rev. 2 |
| 22, 24 | `GET /sales/periods/check` valida o período e lista sobreposições antes da conferência (o frame de envio mostra o aviso) | Sales 04 rev. 2 |
| 17 | `GET /sales/shortfalls/summary` e os filtros `search` e `reason` da lista | Sales 07 rev. 1 |
| 8 | Lançamento sem nenhuma linha no livro é estornado sem chamar o `inventory` (implementado em 2026-11-19) | Sales 08 D3 |
| 8 | Justificativa do estorno tem no máximo **400** caracteres (o motivo do livro cabe em 500 com o prefixo); o frame `654:419` mostra "/ 500" e precisa de ajuste | Sales 08, 15 |
| 36 | Sem ajuste, `axios` envia `FormData` como JSON; `Content-Type: undefined` resolve (axios 1.20.0; navegador a conferir na skill `verify`) | Sales 11 |
| 21 | `request.form(max_part_size=)` do Starlette não limita o arquivo; o teto é por soma de blocos com `MultiPartParser` próprio (testado) | Sales 02 D1 |
| Resultado | Lote do semi-preparado não é guardado: o resultado mostra "Semi-preparado"; a conferência mostra o lote | Sales 06 rev. 1, 14 |
| Estoque | `StockItemInfo` ganha `is_resale` e `min_stock`; `ListItemsQuery` ganha `base_unit` | Inventory 24 rev. 1 a 3 |

---

## 7. Fora do escopo

- Integração automática com o caixa ou com delivery; relatório em PDF.
- Combos (o rodízio fica em Ignorar); meia porção como fração da ficha inteira (cada "1/2 ..." precisa de ficha própria ou Ignorar).
- Contagem física do estoque: fase 2.
- Custo e validade pela data da venda; substituição automática de lançamento sobreposto.
- Planilha-modelo do RistoApp: reavaliar se algum restaurante aparecer sem relatório utilizável.
- Aviso de saldo desatualizado no aparelho da cozinha (`[L1 item 5]`); estorno de linha solta de venda em Movimentações.
- Relatório de CMV, que consome os dados gravados por este módulo.
- **Spec separada em `tech-spec`:** "Duplicar ficha" e "Duplicar a metade", com o nome editável nos dois casos (decisão do documento de visão).
