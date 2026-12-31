# Acordo — `sales` (vendas e baixa de estoque)

_Última atualização: 2026-11-19 · Status: **fechado**. Em 2026-11-19 o usuário aprovou as ADR-001 e ADR-002, os itens "(a confirmar)", as revisões da §6.4 (inclusive estorno com insumo inativo e o texto do `ITEM_IN_USE`), os textos e estados de tela propostos nas specs e autorizou implementar sem os frames que faltam._

> **Revisão (2026-11-30), aprovada pelo usuário:** as vendas passam a ser só análise e deixam de gravar no livro-razão; saem a baixa, a cobertura por saldo, as divergências e a resolução ([ADR-002 da Contagem](../stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md), [acordo da contagem e da etiqueta](../stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisão 118, que mantém as 59 a 62 do acordo da baixa). O código segue o texto abaixo até a Sales 20.

> **Revisão (2026-12-30), aprovada pelo usuário:** a decisão 24 (sobreposição de período só avisa) e a 29 (registro manual sem valor) mudaram com a série do [acordo das vendas e do CMV](./ACORDO-VENDAS-E-CMV.md), em vigor desde 2026-12-31 (decisões 216, 217 e 219).

> **Revisão (2026-12-31), aprovada pelo usuário, ainda não implementada:** o [acordo da remodelagem](./ACORDO-REMODELAGEM-VENDAS.md) (decisões 229 a 270) muda a leitura dos números e a coluna "Valor" (**18** e **19**), o limite e a sugestão do período (**22**), a sugestão de ligação (**26**), o estado das vendas (**30**), as rotas (**33**) e as telas (**34**). Valem como estão até cada spec ser concluída.

O administrador lança as vendas do restaurante por arquivo CSV/Excel do caixa, por produto ou por registro manual, e o sistema baixa os insumos pelas fichas técnicas. As specs citam as decisões pelo número.

**Origem das decisões.** `[V]` documento de visão · `[L1]`, `[L2]`, `[L3]` lotes de discussão, todos fechados pelo usuário em 2026-11-18 (L1: escopo fora do `sales`, rascunho, ficha inativa, item de revenda, ritmo de lançamento; L2: estado entre os passos, regra do `is_resale`, quem vê o aviso, reenvio de arquivo estornado, sugestão de ficha; L3: arredondamento, limite do arquivo, regras do período, menu, onde resolver divergências) · `[L4]` resposta do usuário à revisão do acordo, 2026-11-18 · `[A]` proposta do agente a partir dos fatos da §1.2, "(a confirmar)" na revisão.

**Hipóteses não são decisões.** As metas "a validar" e os exemplos de texto do documento de visão ficam na §6.2; nenhuma spec as usa como critério de aceite.

---

## 1. Contexto

### 1.1. Material lido

- [Documento de visão](./anexos/DOCUMENTO-DE-VISAO.md) (cópia do Claude Docs de 2026-11-17): problema, visão, regras de negócio, escopo, fases, metas "a validar", premissas e riscos, pontos resolvidos e pontos técnicos para este acordo.
- `amostra-curva-abc-2026-11-17.csv` e `.xlsx` (removidos do repositório em 2026-12-21; os testes do backend geram uma amostra equivalente): relatório "Curva ABC de Vendas" do caixa, de 17/11/2026, por produto. Achados na §1.3.
- `SUMMARY.md` do [estoque](../inventory/SUMMARY.md), das [movimentações](../transactions/SUMMARY.md), das [fichas técnicas](../tech-spec/SUMMARY.md), da [produção](../production/SUMMARY.md) e do [operacional](../operational/SUMMARY.md): o que existe e os contratos públicos. [Acordo da produção](../production/ACORDO.md) e [da parte 3](../production/ACORDO-LOTES.md): modelo de acordo, contrato entre módulos e decisões 5, 6, 13, 24 e 25. `rules/backend-architecture.md` e `rules/api-contract.md`: camadas, `public.py`, isolamento por `company_id`, formato da API.
- Código: `inventory/database/model.py`, `services/{ledger,movements,lots,production_ledger,reservations}.py`, `valuation.py`, `units.py`; `recipes/services/production_recipes.py`, `database/model.py`; `operational/routers/reading.py`; `production/database/repository.py`, `services/closing.py`; `main.py`; `backend/pyproject.toml` e `uv.lock`; `frontend/src/router.ts`, `shared/api/client.ts`, `features/movements/`.

### 1.2. Fatos do sistema que moldam as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | `MovementType` tem 7 valores e `StockOrigin` só `production`. Os `CHECK` do livro (`movement_type_valid`, `origin_valid`) saem desses enums; `StockOrigin` também gera o `origin_valid` de `stock_reservations` e de `stock_lots` | `inventory/database/model.py:171-218`, `276`, `363` |
| F2 | Toda linha do livro entra por `ledger.append`, com o insumo travado. `CHECK balance_after >= 0`: o livro nunca fica negativo | `services/ledger.py`; `model.py:201` |
| F3 | `reverse_movement` recusa linha com `origin` preenchida e `is_reversible` fica falso, com a mensagem de OP (`PRODUCTION_MOVEMENT_NOT_REVERSIBLE`). Estorno por linha, só admin, com senha | `services/movements.py:341`, `409`; `errors.py:203` |
| F4 | `replay_average(lines, skip=)` refaz o custo médio sem **um** id; o índice único `uq_stock_movements_reversal_of_id` garante um estorno por linha | `valuation.py:50`; `model.py:203` |
| F5 | A Saída (`AllocationOrder.OUTGOING`) toma "Sem lote" e depois os lotes válidos por vencimento, só o guardado, nunca o vencido. `_outgoing_parts` **levanta erro** se não cobre. A conta do que cabe (saldo − separado − vencido guardado) está em `create_movement`. Só a Saída manual desconta reservas | `services/lots.py:121-168`; `services/movements.py:208-242` |
| F6 | O estoque aceita g e ml **inteiros** e `un` com até 3 casas | `units.py:44` |
| F7 | A produção grava uma linha de Saída por reserva, com `origin`, `reference_id` e `reference_code` do documento | `services/production_ledger.py:152-190` |
| F8 | `get_production_recipes` devolve `gross_base` (bruta), de qualquer tipo e status; recusar é regra de quem chama. O prato final tem rendimento fixo de 1 un, mas fichas antigas podem ter outro | `recipes/services/production_recipes.py`; `recipes/constants.py:31` |
| F9 | Concluir uma OP sem saldo físico responde `409 INSUFFICIENT_STOCK` | `production/services/closing.py:198` |
| F10 | Não há fuso horário por empresa | [acordo da produção](../production/ACORDO.md), F13 |
| F11 | `python-multipart` já está no `uv.lock` (via `fastapi[standard]`). Não há biblioteca de Excel. O backend não limita o tamanho do corpo | `backend/uv.lock:386`; `pyproject.toml` |
| F12 | O cliente HTTP do frontend fixa `Content-Type: application/json` | `frontend/src/shared/api/client.ts:20` |
| F13 | O schema das Movimentações aceita só `origin: 'production'`; uma origem nova quebra a lista inteira | `features/movements/schemas/movement.schema.ts:51`; `utils.ts:189` |
| F14 | A rota aceita `meta.roles`; o backend tem `AdminContext` | `features/movements/route.ts:11`; `auth/dependencies.py:75` |
| F15 | O código da OP vem de um contador por empresa e ano (upsert com `RETURNING`); `reference_code` tem até 30 caracteres | `production/database/repository.py:22`; `inventory/constants.py:49` |
| F16 | Excluir insumo com chave estrangeira devolve `ITEM_IN_USE`, cujo texto fala só de fichas | `inventory/errors.py:238`; `services/items.py:769` |
| F17 | O `test_architecture` confere a lista do `public.py` de cada módulo | `tests/test_architecture.py` |

### 1.3. O que as amostras mostram

| # | Achado | Efeito |
|---|--------|--------|
| A1 | CSV e Excel têm os mesmos dados: 169 linhas, **0 células diferentes** | Uma só regra de leitura vale para os dois |
| A2 | O Excel é `.xlsx` (Office 2007+), uma aba, cabeçalho na linha 1, sem fórmulas. Códigos como texto | `.xls` não é necessário |
| A3 | Cabeçalho: `codigo,nome,valor,quantidade,total,ordem,percentual,classe,acumuladoTotal,acumuladoPercentual`. CSV com vírgula, ponto decimal, CRLF, ASCII, sem BOM | Colunas detectáveis pelo cabeçalho (decisão 19) |
| A4 | Códigos: 25 com zero à esquerda (`001577`), 144 sem (`768`, `1107`), um com letra (`394O`) | Chave de vínculo normalizada (decisão 20) |
| A5 | 17 linhas sem `valor`, 15 delas também sem `total`; 5 com valor R$ 0,01; 3 nomes entre parênteses; 17 linhas "1/2 ..." (10,4% da receita); quantidades quebradas (`6.5`, `0.5`, `10.5`) | Confirma as regras do documento de visão |
| A6 | Sem código repetido nem nome repetido | Código repetido sinaliza relatório errado (decisão 20) |
| A7 | O nome do arquivo e o da aba trazem uma data, mas o relatório pode ser de período | A data do arquivo não é usada; o período vem da tela (decisão 22) |

---

## 2. Decisões

### A. Arquitetura e escopo

1. **Módulo `sales`** `[V]`: backend `backend/src/modules/sales/`, frontend `frontend/src/features/sales/`, docs e specs em `sales`. Menu "Vendas".
2. **Só o admin opera** `[V]`: `AdminContext` em todas as rotas do módulo, exceto a leitura do estado das vendas (decisão 31). A rota tem `meta.roles: ['admin']`.
3. **O `sales` nunca grava no livro-razão** `[V]`: usa o contrato do `inventory/public.py`, como o `production`. O `inventory` nunca importa o `sales`. Dependências do `sales`: `auth`, `inventory`, `recipes`. O `operational` não é tocado `[L1 item 5]`.
4. **Escopo fora do módulo autorizado** `[L1 item 1A]`: série completa, com cada mudança em spec do módulo dono (Transactions 16 a 18, Inventory 23 a 26, UI-14). As specs do aviso de saldo ficam no fim do roteiro, para poder adiar sem travar o núcleo.
5. **Tipo e origem novos no livro** `[V]`: tipo `sale_consumption` ("Consumo por venda") e origem `sales`. A referência da linha é o lançamento, com código `VD-AAAA-NNN` (contador por empresa e ano, como a OP; único; nunca reaproveitado). Os `CHECK` do livro passam a aceitar `sales`; **reservas e lotes continuam só com `production`**, por lista própria no model, para o enum compartilhado não afrouxar as duas tabelas (a confirmar `[A]`).
6. **Baixa parcial** `[V]`: a função do `inventory` baixa o que o guardado válido cobre e devolve o resto. O livro nunca fica negativo (F2). O resto vira divergência no `sales` (decisão 16).
7. **Uma linha do livro por insumo por lançamento**, na confirmação `[V]`. A resolução de divergência soma linhas com a mesma referência. A tabela `sale_posting_lines` do `sales` guarda o detalhe por produto.
8. **Estorno só do lançamento inteiro** `[V]`: função `reverse_sale_posting` no `inventory`, com uma linha `reversal` por linha original (inclusive as da resolução de divergência), nos mesmos lotes, e o custo médio refeito como se o conjunto não existisse (`replay_average` aceita um conjunto de ids). **Com a senha do admin** `[L4]` (muda o documento de visão, que dizia "sem senha"): pede a senha do próprio admin e a justificativa (mínimo de 10 caracteres, como o estorno de movimentação, a confirmar `[A]`) e mostra antes um resumo do que será desfeito. O `sales` confere a senha com `auth.public.verify_user_password`, antes de travar os insumos (o Argon2 é lento), e recusa com `422 INVALID_PASSWORD`, o mesmo código do estorno de movimentação; os dois estornos passam a ter a mesma exigência. A linha de estorno leva a mesma origem e a mesma referência (a confirmar `[A]`). Linha solta: `409 SALE_MOVEMENT_NOT_REVERSIBLE`. [ADR-001](./adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md).
9. **Sem rascunho, sem estado no servidor entre os passos** `[L1 item 2B]`. O arquivo **não é guardado**: só nome, tamanho e SHA-256. O envio devolve as linhas lidas, o hash, o nome e a hora do envio; a tela os repassa como vieram, sem selo assinado `[L2 item 1C]`. Recarregar a página significa reenviar o arquivo; os vínculos e o perfil de colunas continuam salvos. [ADR-002](./adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md).
10. **Confirmação em rota única** `[L2 item 1C]`: `POST /sales/postings` recebe linhas, período e origem (`file` ou `manual`, com hash, nome e hora do envio quando for arquivo). O registro manual e a importação usam a mesma conferência e a mesma confirmação.

### B. Regras de baixa

11. **Fórmula** `[V]`: para cada linha da ficha, baixa `quantidade vendida × gross_base ÷ yield_base`, na unidade base, com a quantidade **bruta**. Sub-receita na composição entra como insumo semi-preparado, sem descer aos ingredientes (decisão 6 da produção). **(corrigido em 2026-12-27)** Uma venda é uma porção: a divisão passa a ser por `portions`, como no custo da ficha, e não por `yield_base` ([Sales 24](../../specs/sales/completed/SPEC-24-ONE-SALE-ONE-PORTION-SALES.md)).
12. **Ficha** `[V][L1 item 3A]`: lê a ficha atual no momento da confirmação. Ficha inativa **continua baixando**, com aviso na conferência. Só prato final com ficha ativa pode ser ligado a um produto novo.
13. **Ordem de lote** `[V]`: a da Saída manual (F5): "Sem lote", depois o lote válido que vence antes; só o guardado; nunca o vencido; **ignora reservas** de OP. Se só havia lote vencido, a quantidade vira divergência com o motivo `ONLY_EXPIRED`. Efeito conhecido: a venda pode consumir saldo reservado, e a OP só conclui depois de uma Entrada ou Ajuste (`409 INSUFFICIENT_STOCK`, F9).
14. **Custo e validade** `[V]`: custo médio do momento da confirmação; validade avaliada na data do lançamento. Medir pela data da venda fica para depois (a função de alocação já recebe `now`).
15. **Conferência é previsão** `[V]`: a prévia usa a mesma conta da confirmação, sem gravar. A confirmação recalcula com os insumos travados (um por vez, em ordem de id, como a produção) e grava o que realmente saiu. Falta de saldo nunca impede o lançamento.
16. **Arredondamento** `[L3 item 1A]`: soma por insumo no lançamento inteiro e arredonda **uma vez** (half up) para g ou ml inteiros, ou 3 casas em `un`. A prévia mostra o mesmo número que a baixa grava. Quantidade vendida: maior que zero, até 3 casas, aceita quebrada (6,5 pratos).
17. **Divergência** `[V][L3 item 5A]`: guardada por insumo e por lançamento (`requested`, `posted`, `shortfall`, motivo `NO_STOCK` ou `ONLY_EXPIRED`). "Resolver divergência" é **por insumo**, numa lista de pendências: baixa do lançamento mais antigo para o mais novo, até onde o saldo cobrir, ao custo médio do dia da resolução. Pode ser parcial. Não há resolução automática.

### C. Importação e pareamento

18. **Formatos** `[V][A]`: CSV (separador vírgula; decimal com ponto ou vírgula, sem separador de milhar; UTF-8 com ou sem BOM, com Windows-1252 como alternativa, a confirmar) e `.xlsx` (primeira aba, cabeçalho na linha 1). PDF e `.xls` são recusados com orientação (`IMPORT_FILE_UNSUPPORTED`). **O `.xlsx` é lido com `openpyxl`, em modo só leitura** `[L4]`: dependência confirmada pelo usuário em 2026-11-18, instalada na Sales 02 depois do teste descartável no scratchpad.
19. **Colunas** `[V][A]`: obrigatórias código, nome e quantidade; opcionais valor e total (sem total, a cobertura é só por unidades). Detecção pelo cabeçalho, sem acento e sem caixa (`codigo`, `nome`, `quantidade`, `valor`, `total`). Na primeira vez o admin confirma o que foi detectado, e a escolha fica salva por empresa. Arquivo sem colunas de código e quantidade é recusado com "gere o relatório agrupado por Produto/Serviço" (o detector do relatório por categoria depende de uma amostra: §6.2).
20. **Código do produto** `[A]` (a confirmar): texto. A chave do vínculo é o código sem espaços e **sem zeros à esquerda** (A4); o original aparece na tela. Código com letra é aceito. Código repetido no arquivo, depois de normalizar, recusa o arquivo (`IMPORT_DUPLICATED_CODES`): o relatório não está agrupado por produto.
21. **Limites** `[L3 item 2B]`: 5 MB e 5.000 linhas. O corpo é lido com teto antes de qualquer leitura; no `.xlsx`, também com teto de tamanho descompactado.
22. **Período** `[V][L3 item 3B]`: informado na tela, só com datas. Início ≤ fim, fim no máximo amanhã (folga de fuso, F10) e no máximo 92 dias. A sugestão é o dia seguinte ao fim do último lançamento confirmado e não estornado, até ontem; o backend devolve a data (`posted_until`) e o navegador calcula o "ontem".
23. **Mesmo arquivo** `[V][L2 item 4C]`: pelo SHA-256. Bloqueia se existe lançamento **confirmado e não estornado** com o mesmo hash (`409 FILE_ALREADY_POSTED`). Se foi estornado, libera com o aviso "Este arquivo já foi lançado em 15/11 e estornado em 16/11".
24. **Sobreposição de período** `[V]`: só avisa, mostrando os lançamentos que já cobrem o período. Não bloqueia nem substitui. **(Revisão 2026-12-31: o lançamento continua permitido, mas o ciclo fica sem CMV % até o admin cancelar um ou confirmar que são vendas diferentes; 216 e 217.)**
25. **Vínculos** `[V]`: por empresa, com chave no código do caixa (decisão 20). Destinos: **ficha** (prato final ativo), **insumo de revenda** (decisão 28) ou **Ignorar**. Salvos na hora, mesmo sem confirmar o lançamento. Produto sem vínculo impede a confirmação. Os mais vendidos aparecem primeiro. A cobertura é mostrada por receita e por unidades. Linhas sem valor e sem total ficam agrupadas no topo, com o aviso "sem valor de venda, pode ser brinde ou item de combo". A sugestão de "Ignorar" vale só para marcadores (valor R$ 0,01 e nome entre parênteses).
26. **Sugestão de ficha pelo nome** `[L2 item 5A]`: calculada no `sales` sobre os nomes lidos de `recipes.public.list_recipes`, sem tocar `recipes`. Nome idêntico (normalizado) e similaridade ≥ 0,8 entram no "aceitar todas as sugestões"; de 0,4 a 0,8 aparece como sugestão marcada "revisar", a confirmar uma a uma. A equivalência com o `pg_trgm` do estoque não é exata (a conferir na spec).
27. **Casos já decididos no documento** `[V]`: "Pizza grande" e "Pizza grande 2 sabores" (contadores) ficam como Ignorar; o combo do rodízio fica como Ignorar e cada prato listado sem preço liga à própria ficha; "1/2 ..." exige ficha própria ou Ignorar; bebida e revenda ligam direto a um insumo (1 vendido = 1 baixado).

### D. Insumo de revenda

28. **Flag `is_resale`** `[L1 item 4B][L2 item 2B]`: coluna no insumo `raw` (nunca no semi-preparado, por `CHECK`), padrão `false`, editável no cadastro e no detalhe do estoque (admin e estoquista), com filtro na lista. O pareamento oferece "Marcar como item de revenda e ligar" para um insumo ainda não marcado, por função de escrita no `public.py` do `inventory`, com auditoria. Desmarcar é livre; os vínculos existentes continuam, porque a flag só filtra o que é oferecido.
29. **Registro manual** `[V]` **(corrigido em 2026-11-18, `[L4]`)**: o admin **pesquisa e adiciona** os itens vendidos; a lista só mostra o que foi adicionado, com a quantidade ao lado, e cada linha pode ser removida (a versão anterior, uma lista pré-preenchida com todos os pratos e itens de revenda, foi descartada). A busca é um campo só, com até 20 resultados por grupo: pratos finais ativos, insumos `is_resale` ativos e, num grupo à parte, insumos brutos ativos ainda não marcados, que entram com "Marcar como revenda e adicionar" (a função da decisão 28). Item já adicionado aparece como "Já adicionado". Enter adiciona e leva o cursor para a quantidade. Segue para a mesma conferência e confirmação. **Revisão (2026-12-30, [Sales 25](../../specs/sales/completed/SPEC-25-MANUAL-REVENUE-SALES.md)):** o registro manual aceita, opcionalmente, o total vendido no período (decisão 219 do [acordo das vendas e do CMV](./ACORDO-VENDAS-E-CMV.md)). **(Revisão 2026-12-31: aceita o faturamento do período, opcional; sem ele o ciclo fica sem CMV %; 219.)**

### E. Estado das vendas e instrumentação

30. **Estado e ritmo** `[V][L1 item 5A]`: `GET /sales/status` devolve `posted_until` (fim do último período confirmado e não estornado), `last_confirmed_at` e o ritmo da empresa (`daily`, `weekly`, `monthly`; padrão `weekly`; tabela `sales_settings`; ajuste na tela de Vendas). Atrasado = mais que o ritmo (1, 7 e 30 dias) mais a tolerância (1, 2 e 5 dias), constantes do código.
31. **Quem vê** `[L2 item 3C]`: a leitura do estado vale para admin e estoquista; o cozinheiro recebe `403`. O aviso "vendas lançadas até 10/11, há 7 dias" aparece ao lado do saldo, na Visão Geral e no detalhe do insumo, para os dois papéis. O lembrete "Última venda lançada há 9 dias" aparece só para o admin. O aparelho da cozinha não mostra aviso `[L1 item 5]`.
32. **Instrumentação** `[V]`: cada lançamento grava `uploaded_at` (hora do envio, devolvida pelo servidor), `confirmed_at`, a cobertura por receita e por unidades e as divergências. Isso permite medir as hipóteses da §6.2 depois; nenhuma meta vira critério de aceite.

### F. Telas e contrato com outras features

33. **Menu e rotas** `[L3 item 4A]`: "Vendas", ordem 35 (entre Movimentações e Contagem), só admin. Rotas: `/vendas` (histórico), `/vendas/novo` (envio ou registro manual), `/vendas/novo/pareamento`, `/vendas/novo/conferencia`, `/vendas/:postingId` (resultado e estorno) e `/vendas/divergencias`.
34. **Conferência, resultado e histórico** `[V]`: a conferência mostra primeiro o resumo (período e aviso de sobreposição, cobertura por receita e por unidades, consumo e custo, quantos insumos terão divergência ou ficarão abaixo do mínimo). "Ver tudo" abre a tabela por insumo, com os problemas primeiro e o filtro "só com problema"; cada semi-preparado mostra de qual lote vai sair. O resultado lista os insumos abaixo do mínimo (com atalho para o estoque), o consumo e o custo. O histórico mostra período, quem lançou, cobertura e situação, com o estorno.
35. **Movimentações** `[A]`: o frontend passa a aceitar a origem `sales`, com o rótulo "Consumo por venda", o filtro de origem e a nota de que a linha só se desfaz pelo lançamento. Essa spec sai **antes** de qualquer confirmação em ambiente real (F13).
36. **Upload no frontend** `[A]`: `FormData` por `axios`, sem dependência nova, com o `Content-Type` do JSON removido na chamada (F12; conferir com teste descartável na spec).

---

## 3. Consequências

- **5, 6, 8** → `inventory`: enum, `CHECK` e migração; `services/sales_ledger.py` (prévia, baixa parcial, estorno do conjunto); `valuation.replay_average` aceita conjunto; erro `SALE_MOVEMENT_NOT_REVERSIBLE`; `public.py` e `test_architecture`.
- **28** → `inventory`: coluna `is_resale`, `CHECK`, migração, cadastro, detalhe, lista e filtro, função de marcar no `public.py`.
- **31** → `inventory` (frontend): aviso na Visão Geral e no detalhe, com componente novo em `shared/components`. **35** → `movements` (frontend): zod, rótulo, filtro e nota.
- **2, 33** → `router.ts` e menu: uma rota-mãe nova, `roles: ['admin']`. **9, 21** → primeira rota multipart do projeto, que entra na `api-contract` (ADR-002). **18** → dependência nova no backend para ler `.xlsx` (§6.1).
- **3** → `operational` não muda; o mapa de dependências ganha só `sales → auth, inventory, recipes`. **16** → a diferença de gramas na prévia e na baixa é a mesma que o documento já aceita como "custo aproximado".

## 4. Endpoints e códigos de erro

### 4.1. `sales` (prefixo `/api/v1/sales`, `Cache-Control: no-store`)

Todas com `AdminContext`, exceto `GET /status`.

| Método e rota | O que faz |
|---------------|-----------|
| `POST /imports` | Multipart. Lê o arquivo e devolve colunas, linhas, hash, nome, hora do envio e avisos (arquivo já lançado). Guarda o perfil de colunas |
| `POST /links/resolve` | Corpo com as linhas. Devolve vínculos existentes, sugestões, cobertura e a ordem do pareamento |
| `POST /links` e `DELETE /links/{link_id}` | Cria ou troca o vínculo de um produto; remove |
| `POST /links/accept-suggestions` | Aplica as sugestões de alta confiança |
| `POST /links/ignore` e `POST /links/undo` | Ignora vários produtos ou desfaz vários vínculos, tudo ou nada, devolvendo o pareamento (acrescentadas depois da série: Sales 16 e 18, 2026-11-20 e 2026-11-22) |
| `GET /options/products?search=` | Busca do registro manual e do pareamento: pratos finais ativos, insumos de revenda e, em grupo à parte, insumos brutos ainda não marcados (até 20 por grupo). Lê `recipes.public.list_recipes` e `inventory.public.list_items` |
| `POST /postings/preview` | Conferência, sem gravar |
| `POST /postings` | Confirma e baixa (`201`) |
| `GET /postings`, `GET /postings/{posting_id}` | Histórico e resultado |
| `POST /postings/{posting_id}/reversal` | Estorna o lançamento inteiro (corpo: senha do admin e justificativa) |
| `GET /shortfalls` e `POST /shortfalls/resolve` | Pendências por insumo e resolução |
| `GET /status` | `posted_until`, `last_confirmed_at`, ritmo. Admin e estoquista |
| `GET /settings` e `PATCH /settings` | Ritmo de lançamento |

### 4.2. `inventory` e `transactions`

- `sale_consumption` e origem `sales` no livro; `MovementOut` e filtro de origem → Transactions 16.
- `PATCH /items/{id}` e `POST /items` aceitam `is_resale`; `ItemOut` e a lista trazem `is_resale`; filtro `is_resale` → Inventory 24.
- Contrato Python: `preview_sale_consumption`, `post_sale_consumption`, `reverse_sale_posting`, `mark_resale` → Inventory 23, Transactions 18, Inventory 24.

### 4.3. Códigos de erro previstos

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
| `POSTING_NOT_FOUND` | 404 | Lançamento inexistente ou de outra empresa |
| `POSTING_ALREADY_REVERSED` | 409 | Estorno repetido |
| `INVALID_PASSWORD` | 422 | Senha do admin incorreta no estorno (nunca `401`: o frontend lê `401` como sessão expirada) |
| `SALE_MOVEMENT_NOT_REVERSIBLE` | 409 | Estorno de uma linha solta no livro |
| `NOTHING_TO_POST` | 422 | Todos os produtos em "Ignorar" |

## 5. Mapeamento das specs

Numeração provisória, a fixar ao escrever cada spec. Detalhes e ordem de implementação: [roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO.md). As ordens 24 a 28 foram acrescentadas depois da série, a partir da revisão do usuário ("Correções para Vendas" e o pareamento com o relatório real).

| Ordem | Spec | Camada | Conteúdo | Decisões |
|-------|------|--------|----------|----------|
| 1 | Transactions 16 | Backend | Tipo e origem no livro, migração, estorno de linha recusado com mensagem própria | 5, 8 |
| 2 | Transactions 17 | Frontend | Movimentações com "Consumo por venda", origem `sales`, filtro e nota | 35 |
| 3 | Inventory 23 | Backend | Prévia e baixa parcial por venda | 6, 7, 13 a 16 |
| 4 | Transactions 18 | Backend | Estorno do lançamento inteiro; `replay_average` com conjunto | 8 |
| 5 | Inventory 24 | Backend | `is_resale` e função de marcar | 28 |
| 6 | Inventory 25 | Frontend | `is_resale` no cadastro, no detalhe e no filtro | 28 |
| 7 | Sales 01 | Backend | Fundação: models, migração, contador `VD`, `public.py`, rotas admin | 1 a 3, 5 |
| 8 | Sales 02 | Backend | Importação de CSV e `.xlsx`, perfil de colunas, hash, limites | 9, 18 a 21, 23 |
| 9 | Sales 03 | Backend | Pareamento, sugestões e cobertura | 12, 20, 25 a 27 |
| 10 | Sales 04 | Backend | Registro manual e regras do período | 22, 24, 29 |
| 11 | Sales 05 | Backend | Conferência | 11 a 16, 34 |
| 12 | Sales 06 | Backend | Confirmação | 7, 10, 15, 32 |
| 13 | Sales 07 | Backend | Divergências e resolução | 17 |
| 14 | Sales 08 | Backend | Estorno do lançamento e histórico | 8, 34 |
| 15 | Sales 09 | Backend | Estado das vendas e ritmo | 30, 31 |
| 16 | Sales 10 | Frontend | Menu, rotas, histórico e ritmo | 33 |
| 17 | Sales 11 | Frontend | Envio e período | 9, 21, 22, 36 |
| 18 | Sales 12 | Frontend | Pareamento | 25 a 28 |
| 19 | Sales 13 | Frontend | Registro manual | 29 |
| 20 | Sales 14 | Frontend | Conferência e resultado | 34 |
| 21 | Sales 15 | Frontend | Divergências e estorno | 8, 17 |
| 22 | UI-14 | Frontend | Aviso de saldo desatualizado em `shared/components` | 31 |
| 23 | Inventory 26 | Frontend | Aviso na Visão Geral e no detalhe do insumo | 31 |
| 24 | Sales 16 | Backend | Ignorar vários produtos de uma vez | 25 |
| 25 | Sales 17 | Frontend | Pareamento: ignorar em lote, sugestões no topo, linhas resolvidas | 25 a 27 |
| 26 | Sales 18 | Backend | Desfazer vários vínculos de uma vez | 25 |
| 27 | UI 16 | Frontend | Linha expansível no `BaseTable` | — |
| 28 | Sales 19 | Frontend | Pareamento v2: ações com hierarquia, sugestão explicada, desfazer em lote | 25 a 27 |

## 6. Pontos pendentes

### 6.1. Para o usuário decidir

1. ~~**Dependência para ler `.xlsx`**~~ **Fechado em 2026-11-18: opção A, `openpyxl`, em modo só leitura** (confirmação explícita do usuário, `AGENT.md` §6.2): padrão do ecossistema, lê o que o Excel real grava (texto compartilhado, datas, estilos). Opções descartadas: B, `zipfile` e `xml.etree` da biblioteca padrão (funcionou nas amostras em cerca de 30 linhas, mas é frágil com arquivos salvos pelo Excel e exige defesa própria contra zip bomb e XML malicioso); C, `python-calamine` (lê `.xls`, que não é necessário, e é código nativo). **Instalada em 2026-11-19** (Sales 02): `openpyxl` 3.1.5, depois do teste descartável no scratchpad (169 linhas iguais às do CSV; o expat 2.8.1 recusa a expansão de entidades e não resolve entidade externa, então `defusedxml` não foi necessário).
2. **Revisar os itens "(a confirmar)"**: decisões 5 (lista própria nos `CHECK` de reservas e lotes), 8 (10 caracteres; origem na linha de estorno), 18 (alternativa Windows-1252), 20 (código repetido recusa) e 36.
3. **Telas sem design** `[L4]`. Não havia frames do Figma para as telas de Vendas. Decisão do usuário em 2026-11-18: **o agente desenha as telas no Figma, não em HTML**, seguindo **estritamente** o padrão das telas existentes (lidas pelo Figma MCP ou pelo sandbox do Docker), e o usuário valida o desenho antes de cada spec de frontend; isso bloqueava as specs Sales 10 a 15 e Inventory 26 até o desenho ser aprovado. **Andamento (2026-11-18):** as três rodadas foram aprovadas (Histórico, Novo lançamento, Pareamento, Registro manual, Conferência, Resultado, diálogo de estorno, Divergências, Resolver divergência, Visão Geral do estoque com o aviso, folha do componente UI-14 e Ritmo de lançamento), estão no board principal do arquivo RistoApp e listadas em `docs/sales/figma/LINKS.md`. As specs de frontend deixam de estar bloqueadas pelo desenho.

### 6.2. Hipóteses do documento de visão (a validar, não são decisões)

| Hipótese | Origem | Tratamento |
|----------|--------|------------|
| Lançamento de rotina em até 5 minutos | Meta "Rapidez" | Medida por `uploaded_at` e `confirmed_at` (decisão 32). Sem critério de aceite |
| Mais de 90% da receita e das unidades geram baixa depois do primeiro mês | Meta "Cobertura" | Medida pela cobertura gravada por lançamento |
| Menos insumos com divergência a cada lançamento | Meta "Divergências em queda" | Medida pelas divergências gravadas |
| Intervalo entre lançamentos dentro do ritmo escolhido | Meta "Uso regular" | Medida pelo histórico e pelo ritmo (decisão 30) |
| Diferença entre saldo e contagem diminui | Meta "Estoque mais confiável" | Só existe na fase 2 (contagem física) |
| "92% da receita", "há 7 dias", "há 9 dias" | Exemplos de texto de tela | Não são limites; o atraso vem da decisão 30 |

### 6.3. Para as specs

- **Detector do relatório agrupado por categoria:** só há a amostra por produto. O critério provisório é faltarem as colunas de código e quantidade, ou haver código repetido (decisões 19 e 20). Uma amostra do relatório agrupado, se o usuário tiver, permite um detector mais preciso.
- **Excel:** na Sales 02, conferir com teste descartável a leitura de números como `float` (por exemplo `3180.3199999999997`), o teto de tamanho descompactado e o comportamento em arquivo salvo pelo Excel real.
- **Multipart:** conferir na Sales 11 o `Content-Type` do `axios` com `FormData` (F12).
- **Tolerâncias do atraso (1, 2 e 5 dias)** são constantes do código; ajustar é mudar uma linha.
- **Atualizações propostas após a aprovação das ADRs:** `rules/api-contract.md` (upload multipart), `rules/backend-architecture.md` §4 (contratos novos do `inventory` e do `sales`), `AGENT.md` §1 e `CODEMAP.md` (módulo `sales` implementado) e `tests/test_architecture.py`.

### 6.4. Revisões feitas ao escrever as specs (2026-11-18)

Registradas aqui para o usuário rever; nenhuma muda uma decisão numerada, todas a detalham.

| Tema | O que ficou decidido | Spec |
|------|----------------------|------|
| Decisão 18 | O CSV aceita também o separador `;` (o Excel em português o usa), escolhido pelo cabeçalho | Sales 02 D5 |
| §4.3 | Códigos novos: `IMPORT_EMPTY`, `LINK_NOT_FOUND`, `ITEM_NOT_FOUND`, `ITEM_NOT_MARKABLE`, `DUPLICATED_LINE`, `SHORTFALL_NOT_FOUND`, `SHORTFALL_NOT_COVERED` | Sales 02 a 08 |
| Decisão 28 | O item de revenda só vale com base `un` ("1 vendido = 1 baixado" não tem conversão em g ou ml) | Sales 03, 04 e 05; Inventory 24 rev. 2 |
| Decisões 22 e 24 | `GET /sales/periods/check` valida o período e lista as sobreposições antes da conferência (o frame de envio mostra o aviso) | Sales 04 rev. 2 |
| Decisão 17 | `GET /sales/shortfalls/summary` e os filtros `search` e `reason` da lista (cartões e filtros do frame) | Sales 07 rev. 1 |
| Decisão 8 | Lançamento sem nenhuma linha no livro (todo insumo sem cobertura) é estornado sem chamar o `inventory` (implementado em 2026-11-19) | Sales 08 D3 |
| Decisão 8 | A justificativa do estorno tem no máximo **400** caracteres (o motivo do livro cabe em 500 com o prefixo); o frame `654:419` mostra "/ 500" e precisa de ajuste | Sales 08, Sales 15 |
| Decisão 36 | Teste descartável: sem ajuste, o `axios` envia o `FormData` como JSON com o cabeçalho padrão; `Content-Type: undefined` resolve (axios 1.20.0, Node; navegador a conferir na skill `verify`) | Sales 11 |
| Decisão 21 | O `request.form(max_part_size=)` do Starlette não limita o arquivo; o teto é por soma de blocos com `MultiPartParser` próprio (testado) | Sales 02 D1 |
| Resultado | O lote do semi-preparado não é guardado no lançamento: o resultado mostra só "Semi-preparado"; a conferência mostra o lote | Sales 06 rev. 1, Sales 14 |
| Estoque | `StockItemInfo` ganha `is_resale` e `min_stock`; `ListItemsQuery` ganha `base_unit` | Inventory 24 rev. 1 a 3 |

## 7. Fora do escopo (registrado)

- Integração automática com o caixa ou com aplicativos de delivery; relatório em PDF.
- Combos, como o rodízio (ficam em "Ignorar"); meia porção como fração da ficha inteira (cada "1/2 ..." precisa de ficha própria ou "Ignorar").
- Contagem física do estoque: fase 2.
- Custo da baixa e validade pela data da venda; substituição automática de lançamento sobreposto.
- Planilha-modelo do RistoApp: reavaliar se algum restaurante aparecer sem relatório utilizável.
- Aviso de saldo desatualizado no aparelho da cozinha (`[L1 item 5]`); estorno de linha solta de venda em Movimentações.
- Relatório de CMV, que consome os dados gravados por este módulo.
- **Sugestão de spec separada, fora deste módulo** (`tech-spec`): "Duplicar ficha" e "Duplicar a metade", com o nome editável nos dois casos (decisão do documento de visão).
