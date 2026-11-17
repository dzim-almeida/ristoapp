# Acordo — `transactions` (motor transacional de movimentações)

_Última atualização: 2026-10-14 · Status: **fechado** (2026-10-13); **reaberto para a embalagem na Entrada em 2026-10-14** (decisão 41, Lote 6). Antes: As 11 specs da §5 foram escritas em 2026-10-13, de uma vez, a pedido do usuário, e aguardam aprovação; documento do módulo em [`README.md`](./README.md); ordem no [roteiro](../../specs/transactions/ROTEIRO-IMPLEMENTACAO.md). **Revisão pós-análise das specs (2026-10-13, decisão do usuário):** decisões 13, 22, 23, 29, 30, 34 e 36 revisadas (marcadas **(revisado)**)._

Registra o planejamento do motor transacional: entradas, saídas, perdas, ajustes e estornos sobre o livro-razão criado na fase 1 do `inventory`. As specs citarão as decisões pelo número.

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| Requisitos do usuário (conversa de 2026-10-12) | Motor transacional (modal rápido, saída manual, categorias obrigatórias, livro-razão imutável, histórico e cards) e estornos (perfil autorizador, reautenticação, reversão compensatória, justificativa ≥ 10 caracteres) |
| [`../inventory/README.md`](../inventory/README.md) §6 e §7 | Plano do time: tipos de lançamento previstos, motor transacional "na próxima fase", desempenho por `SUM` |
| [`../inventory/ACORDO.md`](../inventory/ACORDO.md) | Decisões 1, 3, 4, 10, 12, 15, 16, 17 e 20 do `inventory`, que este módulo herda |
| [`../inventory/SUMMARY.md`](../inventory/SUMMARY.md) | O que está pronto e o contrato interno (`get_stock_snapshots`, `lock_item`, `valuation.py`, `units.py`) |
| Figma ([`figma/LINKS.md`](./figma/LINKS.md)) | `Movimentações (Light)` (`317-1186`), `Entrada de Estoque` (`317-585`) e `Saída de Estoque` (`317-2`). Lidos pelos SVGs versionados: o proxy do ambiente recusou o download da imagem do Figma MCP |
| Código | `inventory/database/model.py`, `repository.py` (`get_stock_snapshots`), `valuation.py`, migração `405ad29d39af`, `auth/public.py`, `auth/dependencies.py`, `auth/security/password.py`, `auth/router.py` (`get_device_info`), `features/movements/`, `shared/components/` |

### 1.2. O que já existe e serve ao motor

| # | Fato | Fonte |
|---|------|-------|
| F1 | A tabela `stock_movements` já existe, com os tipos `initial_balance`, `reversal`, `purchase`, `production_use`, `waste` e `stock_adjustment` aceitos pelo `CHECK` | `inventory/database/model.py` (`MovementType`) |
| F2 | Imutabilidade por trigger: `UPDATE` e `TRUNCATE` sempre barrados; `DELETE` só pelo cascade da exclusão de insumo recém-criado | Migração `405ad29d39af`; acordo `inventory` decisão 3 |
| F3 | Cada linha guarda quantidade digitada, unidade **ou** embalagem, fator aplicado, quantidade na base (com sinal), valor total, custo unitário, `average_cost_after`, `reversal_of_id`, `entry_number` (ordem do livro), `created_by`, `created_at`; `lot_id` e `device_id` existem e estão sempre vazios | `StockMovement` |
| F4 | Saldo = `SUM(quantity)` por insumo, com índice `(item_id, entry_number)`. Custo médio = `average_cost_after` da última linha; última compra = última entrada com custo não estornada. Três consultas em lote por página | `repository.get_stock_snapshots` |
| F5 | O custo médio móvel é calculado na escrita, com o insumo travado (`FOR UPDATE`, `lock_item`). Saídas não mudam o custo, só o saldo | `valuation.moving_average_after`; acordo `inventory` decisões 4 e 20 |
| F6 | Conversão de unidades e embalagens prontas: kg/g/L/ml/un e embalagem com fator, gravadas na base | `inventory/units.py`; decisão 9 |
| F7 | Insumo inativo não recebe lançamentos (`ITEM_INACTIVE`); com qualquer lançamento além de saldo inicial e estorno, o insumo deixa de ser "recém-criado" (não pode mais ser excluído nem trocar a unidade base) | Plano `inventory` §7; decisão 12 |
| F8 | Valores em R$ ficam `null` para o cozinheiro em toda a API do estoque | Acordo `inventory` decisão 16 |
| F9 | Frontend: a rota `/movimentacoes` existe com a tela provisória `ModuleUnderConstruction` (feature `movements`). Componentes prontos para o modal: `BaseDrawer`, `BaseOptionCardGroup`, `BaseDecimalInput`, `BaseSegmentedControl`, `BaseTextarea`, `BaseStatCard`, `BaseTable`, `BasePagination`, `BasePasswordInput`, `BaseConfirmDialog` | `features/movements/route.ts`; `shared/components/` |

### 1.3. Lacunas e conflitos com o sistema atual

| # | Lacuna | Fonte |
|---|--------|-------|
| L1 | **Não existe papel "Gerente".** Os papéis são `admin`, `stockist` e `cook` | `auth/database/model.py` (`CompanyRole`); ADR-001 |
| L2 | **Reautenticação não existe no contrato público do `auth`.** `verify_password` é interno e o `SecurityContext` vem só do JWT, sem consulta ao banco. O `auth` também não limita tentativas de senha (nem no login) | `auth/public.py`; `auth/security/password.py`; Spec 08 §4 |
| L3 | **Não existe lote.** `lot_id` é uma coluna solta, sem tabela, sem validade e sem saldo por lote; lotes estão fora da fase 1 | `StockMovement.lot_id`; plano `inventory` §1 |
| L4 | **O livro-razão não guarda motivo, observação, justificativa de estorno nem o nome de quem lançou** (só o `created_by`, um UUID). A auditoria do `inventory` resolveu o nome com `actor_name` | `StockMovement`; acordo `inventory` decisão 19 |
| L5 | **Não existe identificador de dispositivo.** O mais próximo é o `device_info` (User-Agent) dos refresh tokens | `auth/router.py` (`get_device_info`); acordo `inventory` decisão 15 |
| L6 | **O estorno só foi pensado para o saldo inicial** (troca de unidade base). Estornar uma compra depois de haver saídas mexe no custo médio já gravado nas linhas seguintes | `valuation.moving_average_after`; decisão 12 |
| L7 | **O `inventory` não tem `public.py`.** Nenhum módulo o importa hoje; um módulo `transactions` separado precisaria de contrato público novo (spec do `inventory`) | `inventory/SUMMARY.md` "Como usar" |
| L8 | **Nenhuma rota lê o livro-razão** (decisão 17 do `inventory`); não há índice por empresa e data para o histórico filtrável e os cards | `StockMovement.__table_args__` |
| L9 | **Saídas não gravam custo.** O plano diz "usa o custo vigente", mas sem snapshot o histórico não consegue mostrar preço unitário e valor total da saída como eram no dia | Plano `inventory` §6; `StockMovement.total_value` |
| L10 | **Nada impede saldo negativo.** Hoje só o saldo inicial entra, sempre positivo | `inventory/services/items.py` |

### 1.4. Divergências entre requisitos, Figma e o sistema

| # | Requisito | Figma | Sistema atual | Onde decidir |
|---|-----------|-------|---------------|--------------|
| V1 | Estorno por "Administrador ou Gerente" | — | Só existe `admin` (L1) | Lote 2 |
| V2 | "Senha gerencial" na reautenticação | — | Sem reautenticação (L2) | Lote 2 |
| V3 | Seleção vinculada do lote de origem | Texto "PVPS (Primeiro que Vence, Primeiro que Sai)" e "Lote L-8821" nas observações | Sem lotes (L3) | Lote 1 |
| V4 | Três categorias de saída: Produção/Uso, Perda/Desperdício, Ajuste de Inventário | Quatro tipos no modal: Entrada, Saída, Perda, Ajuste | Os quatro tipos já existem no `CHECK` (F1) | Lote 3 |
| V5 | "Motivo obrigatório" e "categoria obrigatória" | "Motivo / finalidade da saída" em texto livre; "Observações adicionais" separado | Sem colunas (L4) | Lote 3 |
| V6 | Cards de Entradas e Saídas em R$ **e quantidade** | Total de entradas, Saídas do dia, Perdas, Estornos (contagem), com "vs. ontem" | — | Lote 4 |
| V7 | Histórico com Preço Unitário, Valor Total e Dispositivo | Colunas ID/Data, Item/Categoria, Tipo, Quantidade, Usuário, Motivo (sem R$ nem dispositivo) | R$ escondido do cozinheiro (F8) | Lote 4 |
| V8 | Filtros por data, tipo e "classificação" | Busca (item, código, usuário), "Todos os tipos", "Filtros Avançados" | — | Lote 4 |
| V9 | Saída manual inclui "transferência de praças" | — | Sem conceito de praça ou local de estoque | Lote 3 |
| V10 | Fluxo de estorno com botão, senha e justificativa | Sem frame de estorno; só o card "Como realizar um estorno?" e o selo "Estorno" na tabela | — | Lote 4 |
| V11 | Entrada como "Recebimento / Compra" | Custo unitário de aquisição + valor total calculado | Custo por valor total **ou** preço unitário (decisão 10 do `inventory`); o menu já tem "Compras" (`features/purchasing`) | Lotes 3 e 5 |
| V12 | Módulo novo chamado `transactions` | — | A tabela, o custo e as conversões são do `inventory`; a feature do frontend se chama `movements` (L7) | Lote 1 |

---

## 2. Decisões

### A. Cortes de escopo (respostas à etapa 1, fechado em 2026-10-12)

| # | Decisão |
|---|---------|
| 1 | **Cards = os quatro do Figma** (V6): Total de entradas, Saídas do dia, Perdas / Desperdício e Estornos realizados. Sem cards de quantidade somada entre insumos (mistura kg e un). Período, comparação "vs. ontem" e reação aos filtros ficam para o Lote 4. |
| 2 | **Ajuste representa entrada ou saída** (V4): um tipo `stock_adjustment` com sinal escolhido pelo usuário. Detalhes (motivo, custo da entrada por ajuste) no Lote 3. |
| 3 | **Sem transferência de praça** (V9): não há locais de estoque; o termo sai dos requisitos. |
| 4 | **Sem lote e sem PVPS nesta fase** (V3, L3): `lot_id` continua vazio, o modal não tem seleção de lote e o texto de PVPS do Figma sai. |

### B. Arquitetura e modelo de dados (Lote 1, fechado em 2026-10-12)

| # | Decisão |
|---|---------|
| 5 | **O motor vive dentro do `inventory`** (V12, L7). Backend em arquivos próprios do `inventory` (`routers/movements.py`, `services/movements.py`, `schemas/movements.py`), rotas em `/api/v1/inventory/movements`; reaproveita `lock_item`, `units.py`, `valuation.py` e o repositório, numa só transação, sem `public.py` novo. Docs e specs ficam em `transactions`; no frontend, a feature `movements` (rota `/movimentacoes`, já existente). Descartados: módulo separado com contrato público no `inventory` (módulo fino, trava e transação atravessando a fronteira) e mover o livro-razão para outro módulo (dependência circular). Se o motor crescer (compras, contagem), a área pode ser promovida a módulo por ADR. |
| 6 | **Colunas explícitas no livro-razão** (L4, L9): `reason` (até 500, motivo e justificativa de estorno; **(corrigido)** de 200 para 500 pela decisão 14), `notes` (texto livre), `actor_name` (nome da época, padrão da decisão 19 do `inventory`) e `balance_after` (decisão 7). Saídas passam a gravar `unit_cost` e `total_value` (com sinal) com o custo vigente no lançamento. Índice único parcial em `reversal_of_id` impede estornar o mesmo lançamento duas vezes, inclusive em concorrência. Índice por empresa e data para o histórico e os cards. Descartados: tabela 1:1 de detalhes (JOIN em toda leitura) e JSONB livre (sem validação, ruim de filtrar). |
| 7 | **Saldo corrente em cada lançamento (`balance_after`)** (F4, L8). Calculado na escrita, com o insumo travado (`FOR UPDATE`, decisão 20 do `inventory`); o saldo atual passa a ser o `balance_after` da última linha por `entry_number`, como já é o custo médio. Vale para `get_stock_snapshots`, `list_items` (nível em SQL) e `get_summary`, que hoje somam o livro inteiro da empresa. Nenhum campo de saldo editável: o livro continua imutável e única fonte. Teste de consistência (soma = último `balance_after`) e teste de concorrência real entre dois lançamentos do mesmo insumo. Descartados: só índice de cobertura (adia o problema), tabela de saldos com `UPDATE` (campo editável, risco de divergência) e fechamento periódico (desproporcional). |
| 7.1 | **Migração das linhas existentes.** Numa só transação do Alembic: desliga só o trigger `stock_movements_no_update` (pelo nome; `DELETE` e `TRUNCATE` seguem barrados), preenche `actor_name` e `balance_after` das linhas antigas sem tocar em quantidade, valor e custo, religa o trigger e confere, por insumo, soma = último `balance_after` (aborta se divergir). A aplicação nunca desliga trigger: um teste falha se `DISABLE TRIGGER` aparecer em `backend/src/`. Limitação já aceita (decisão 3 do `inventory`): o papel do banco é o dono das tabelas. Descartados: colunas vazias nas linhas antigas (duas formas de ler o saldo) e trigger que aceita `UPDATE` de vazio para preenchido (enfraquece o bloqueio para sempre). |

### C. Segurança: quem estorna (Lote 2A, fechado em 2026-10-12)

| # | Decisão |
|---|---------|
| 8 | **Só o admin estorna** (V1). "Gerente" é sobra de design: não existe nem será criado nesta fase. O botão de estorno aparece só para o admin e a API exige `admin` (`require_roles`). Confirma a Spec 08 §7 do `auth`. |
| 9 | **Reautenticação com a senha do próprio admin, no pedido de estorno** (V2, L2). O corpo do estorno leva `password` e a justificativa; o `inventory` confere a senha por uma função nova do `public.py` do `auth` (spec do `auth`, antes da spec do estorno), na mesma transação: senha errada não grava nada. A senha nunca aparece em log, mensagem de erro ou resposta. Descartada: liberação temporária por rota do `auth` (mais peças e uma janela em que vários estornos passam sem senha). |
| 10 | **Sem limite de tentativas na reautenticação** (sobra de requisito, decisão do usuário). Risco aceito: com uma sessão de admin aberta, a senha pode ser testada repetidamente pela tela de estorno. |

### D. Regras do estorno (Lote 2B, fechado em 2026-10-12)

| # | Decisão |
|---|---------|
| 11 | **O que pode ser estornado.** `purchase`, `production_use`, `waste` e `stock_adjustment`: uma única vez (índice único da decisão 6) e sempre por inteiro; correção parcial = estornar e lançar o valor certo. `reversal` não é estornável (relança-se o movimento). `initial_balance` não é estornável por este fluxo: recém-criado usa exclusão ou troca de unidade base; depois, ajuste. O original nunca muda; "Estornado" é derivado do vínculo `reversal_of_id`. |
| 12 | **Prazo, insumo inativo e saldo.** Sem prazo (não há fechamento de período). Insumo inativo bloqueia (`409 ITEM_INACTIVE`). O estorno nunca deixa o saldo negativo (`409`, código fechado no Lote 3 junto com a regra das saídas); a tela orienta a fazer um ajuste. |
| 13 | **Custo médio após o estorno = como se o lançamento estornado nunca tivesse existido** (L6). Com o insumo travado, o serviço refaz o custo médio móvel desde o lançamento estornado, pulando-o (e os pares já estornados), e grava o resultado em `average_cost_after` da linha de estorno. A linha de estorno copia o original com sinal oposto (`quantity`, `total_value`) e o mesmo `unit_cost`: a saída estornada volta pelo custo com que saiu. Linhas intermediárias ficam como gravadas (livro imutável). "Última compra" já ignora entradas estornadas. Descartadas: conta inversa (distorce quando houve saída depois; exemplo: R$ 33,39/kg em vez de R$ 89,90) e não mexer no custo (o erro de preço fica para sempre). **(revisado)** Consequência aceita pelo usuário: quando há baixas entre o lançamento estornado e o estorno, **a soma dos valores do livro deixa de bater com o valor do estoque** (saldo × custo médio). A diferença é Σ (quantidade de cada baixa intermediária × (custo gravado − custo recalculado)); no exemplo do erro de digitação, 10 kg × (R$ 290,50 − R$ 89,90) = R$ 2.006,03 (livro R$ 1.185,42, estoque R$ 3.191,45). O CMV pelo estoque (inicial + compras − final) dá o valor certo; o CMV pela soma das baixas e o card de Saídas ficam com o custo da época. Nada se perde: a diferença é sempre calculável pelo livro (Σ `total_value` − saldo × custo médio) e fica como pendência do futuro relatório de CMV (§7). Descartada: gravar a diferença na linha de estorno (coluna nova e regra nova nos cards, sem uso até existir o relatório). |
| 14 | **Justificativa do estorno** de 10 a 500 caracteres, contados após remover espaços das pontas, validada no backend e na tela; gravada em `reason` da linha de estorno, com `created_at`, `created_by` e `actor_name`. Corrige a decisão 6 (`reason` de 200 para 500). |

### E. Dispositivo (Lote 2C, fechado em 2026-10-12)

| # | Decisão |
|---|---------|
| 15 | ~~**Identificador do dispositivo cortado nesta fase** (L5, decisão do usuário). `device_id` continua vazio no livro-razão e na auditoria (como na decisão 15 do `inventory`); o histórico não mostra dispositivo.~~ **Revogada em 2026-11-13** pela decisão 30 do acordo do `operational` (Transactions 15): `ledger.append` e `audit.record` gravam o id do dispositivo operacional que fez a gravação, como texto e sem chave estrangeira. As gravações do app continuam com o campo vazio, e o histórico ainda não mostra o dispositivo. |

### F. Tipos, motivo e papéis (Lote 3A, fechado em 2026-10-12)

| # | Decisão |
|---|---------|
| 16 | **O tipo é a categoria** (V4). Cartões do modal → tipos já aceitos pelo `CHECK`: Entrada → `purchase` (+); Saída → `production_use` (−); Perda → `waste` (−); Ajuste → `stock_adjustment` (+ ou −, decisão 2). Sem tipo não há lançamento. Motivo em texto livre, sem lista fixa. Descartadas: lista fixa de motivos de perda (relatórios ainda não existem) e motivos configuráveis por empresa. |
| 17 | **Motivo e observações** (V5). `reason` obrigatório em Saída, Perda e Ajuste (inclusive positivo), de 3 a 200 caracteres após remover espaços das pontas; opcional na Entrada (até 200). `notes` opcional em todos, até 1.000. Estorno: justificativa da decisão 14 (10 a 500). |
| 18 | **Lançam admin e estoquista; o cozinheiro não lança** (matriz do `inventory`, decisão 16 de lá). Descartados: cozinheiro lançando Saída e Perda (exigiria modal sem R$) e todos lançando tudo. |

### G. Quantidade, saldo e custo (Lote 3B, fechado em 2026-10-13)

| # | Decisão |
|---|---------|
| 19 | **Saldo nunca negativo** (L10). Saída, Perda, Ajuste negativo e Estorno que deixariam o saldo abaixo de zero são recusados com `409 INSUFFICIENT_STOCK`, com o saldo disponível na mensagem; o atalho "Tudo" zera exatamente. Fecha o código pendente da decisão 12. Descartados: permitir com aviso e permitir só para o admin (distorcem custo médio, valor e nível). |
| 20 | **Custo da Entrada** (V11): reaproveita a decisão 10 do `inventory` (valor total **ou** preço por unidade, alternador começando em "Preço por {unidade}"), obrigatório e maior que zero (bonificação segue fora). Atualiza o custo médio por `moving_average_after`. |
| 21 | **Ajuste positivo com custo informado, pré-preenchido com o custo atual do insumo** **(corrigido)** pelo usuário (a recomendação era entrar sempre pelo custo atual, sem campo). O campo é preço por unidade, maior que zero, com o valor total derivado; vem vazio e obrigatório se o insumo nunca teve custo. É entrada com custo: entra no custo médio (`moving_average_after`) e no recálculo do estorno (decisão 13). O Ajuste negativo segue a regra das baixas (decisão 23). |
| 22 | **Lançamento só na unidade, sem embalagem** **(corrigido)** pelo usuário (a recomendação incluía embalagem ativa). Quantidade digitada em kg/g, L/ml ou un, na grandeza do insumo, convertida para a base por `units.py` (`input_unit` preenchido, `package_id` vazio). **(revisado)** Casas decimais: até 3 em kg, L e un; **só inteiros em g e ml**. Assim todo lançamento do motor deixa o saldo em gramas ou mililitros inteiros, que a unidade de exibição (kg ou L com 3 casas) representa exatamente, e o atalho "Tudo" (decisão 19) zera sem resíduo. Resíduo de fração de grama vindo do cadastro (saldo inicial digitado em g com casas, embalagem com fator fracionado) fica fora: §6.1. Quantidade sempre positiva na entrada da API: o sinal vem do tipo; o Ajuste tem a direção "Acrescentar" ou "Retirar". **(revisado em 2026-10-14)** A Entrada passa a aceitar embalagem: decisão 41. Saída, Perda e Ajuste continuam só na unidade. |
| 23 | **Custo médio móvel é o único critério; "Última compra" é só informação** ([ADR-001 do `inventory`](../inventory/adr/ADR-001-CUSTO-MEDIO-UNICO.md), decisão do usuário após a análise do smell). Saída, Perda e Ajuste negativo gravam em `unit_cost` e `total_value` (com sinal) o custo médio do momento e não alteram a média; Entrada e Ajuste positivo atualizam a média. O valor do estoque é sempre saldo × custo médio, e entradas − saídas fecham com ele **(revisado)** enquanto não houver estorno de entrada com baixas no meio (decisão 13). "Última compra" = custo por unidade base do último `initial_balance` ou `purchase` não estornado (ajuste não conta), exibida como métrica gerencial (por exemplo, como referência no modal de Entrada), `null` sem compras e para o cozinheiro. Descartadas: baixas pela regra do insumo (CMV com critérios misturados), manter as duas regras e remover a última compra por completo. |
| 24 | **A remoção da regra entra nesta série, antes do motor**: Inventory 09 (backend: migração que remove `valuation_method`, sai a rota de troca, `ItemOut` com `average_cost` e `last_purchase_cost`, lista e resumo pelo custo médio, ordem de publicação com o frontend) e Inventory 10 (frontend: saem os cartões de regra e a troca no detalhe, entra a última compra como informação). A revisão do plano do time (`inventory/README.md` §3, §5, §9 e `OBJECTIVE.md` objetivo 4) está proposta na ADR §6; o time decide. |

### H. Contrato da API (Lote 4A, fechado em 2026-10-13)

| # | Decisão |
|---|---------|
| 25 | **Rotas** em `/api/v1/inventory/movements`: `POST /movements` (admin e estoquista) para os quatro tipos, com corpo discriminado por `movement_type` (Entrada com custo por valor total ou preço; Ajuste com `direction` `increase`/`decrease` e preço se `increase`; Saída e Perda só quantidade e motivo); `GET /movements` (paginado) e `GET /movements/summary`, **só admin e estoquista** (**(corrigido)** pela decisão 32; antes: todos); `POST /movements/{movement_id}/reversal` (admin, corpo com `password` e `reason`). O modal busca insumos por `GET /items?search=` (ativos), sem rota nova. Descartado: uma rota por tipo. |
| 26 | **Filtros do histórico**: `search` (nome e SKU do insumo, nome de quem lançou e código do lançamento, decisão 29), `movement_type` (inclui `reversal`), `category_id` (a "classificação" do requisito), `item_id`, `created_from` e `created_to` como data e hora **com fuso**; o frontend calcula o dia local (00:00 a 23:59 do navegador). Ordem fixa: `entry_number` decrescente. Descartado: fuso cadastrado por empresa (mexe no `auth`; sem restaurantes em fusos diferentes). |
| 27 | **Cards** (detalha a decisão 1) seguem só o período do filtro (padrão: hoje) e ignoram os outros filtros. Entradas, Saídas e Perdas em R$, **líquidos de estorno** (o estorno conta, com sinal, no tipo do original e na data do estorno); Estornos é a contagem de estornos no período. Ajustes ficam fora dos cards (aparecem pelo filtro do histórico). Sem "vs. ontem" (como a decisão 25 do `inventory`). |
| 28 | **Erros**: `404 ITEM_NOT_FOUND`, `MOVEMENT_NOT_FOUND` (inclui outra empresa); `409 ITEM_INACTIVE`, `INSUFFICIENT_STOCK`, `MOVEMENT_NOT_REVERSIBLE`, `MOVEMENT_ALREADY_REVERSED`; `422 UNIT_NOT_ALLOWED`, `VALIDATION_ERROR`, `INVALID_PASSWORD` (campo `password`; nunca `401`, que o frontend trata como sessão expirada); `403 FORBIDDEN_ROLE`. Cada lançamento devolve código, data e hora, insumo (nome, categoria, unidade de exibição), tipo, quantidade com sinal na unidade de exibição, custo unitário e valor total (`null` para o cozinheiro), `actor_name`, motivo, observações, saldo depois, id do estorno (se estornado) e id do original (se for estorno). Clique duplo: botão desabilitado durante o envio; chave de idempotência fica fora. |
| 29 | **Código do lançamento**: `MV-` + os 8 primeiros caracteres hexadecimais do id, em maiúsculas (`MV-3F2A9C1B`), derivado na leitura, sem coluna nova, **exibido inteiro na tabela** e onde o lançamento é aberto (proposta do usuário, 2026-10-13). A busca aceita o código **por prefixo, a partir de 4 caracteres** (até 8), com ou sem `MV-`, sem diferenciar maiúsculas, sempre dentro da empresa (como toda consulta), somada por `OR` aos outros campos do `search`. Limitação aceita só na busca: um prefixo de 4 caracteres repete dentro da empresa (cerca de 50% de chance a partir de 300 lançamentos) e pode trazer mais de uma linha; data e insumo desempatam, e digitar mais caracteres estreita. ~~Índice de expressão por empresa e prefixo do id, para a busca não varrer o livro.~~ **(revisado)** **Sem índice para a busca.** O código entra num `OR` com buscas "contém" (`ILIKE '%…%'`) no nome e no SKU do insumo (outra tabela) e no nome de quem lançou; o Postgres só usa índice num `OR` se todos os ramos usarem, então o índice de prefixo nunca seria lido e só custaria em cada gravação. Separar a busca ("parece código → só código") não serve: `cafe`, `beef` e `bead` são hexadecimais válidos, e "cafe" deixaria de achar "Café". A busca lê os lançamentos da empresa (filtrados pelo índice por empresa e data), o que leva milissegundos no volume de um restaurante (dezenas de milhares de linhas por ano). **Melhoria futura**, se a busca ficar lenta: índice de trigramas (`pg_trgm`, GIN), que atende buscas "contém" e serviria a nome, SKU, usuário e código de uma vez (§7). O código depende de ids aleatórios (`uuid4`, `UUIDPrimaryKeyMixin`): com `uuid7`, os 8 primeiros caracteres são o relógio e repetiriam a cada minuto. Descartados: número sequencial global (vaza volume entre empresas), só 4 caracteres na tabela (repete já na primeira semana) e numeração por empresa (contador e trava extra). |

### I. Página de Movimentações (Lote 4B, fechado em 2026-10-13)

| # | Decisão |
|---|---------|
| 30 | **Tabela no padrão da Equipe e da Visão Geral** (decisão 26 do `inventory`). Colunas: Código / Data (`MV-3F2A9C1B`, "24/05/2024 14:32", **(revisado)** formato do `formatDateTime` do estoque) · Insumo / Categoria · Tipo (selo Entrada, Saída, Perda, Ajuste ou Estorno; selo extra "Estornado" no original) · Quantidade (com sinal e cor, na unidade de exibição) · Valor (total em cima, "R$ 89,90 / kg" embaixo) · Usuário (nome da época) · Motivo (cortado, completo no tooltip) · menu ⋮ ("Ver detalhes"; "Estornar" só para o admin e só em lançamento estornável). **Painel lateral "Detalhes do lançamento"** (`BaseDrawer`) com todos os campos, observações, saldo depois, vínculo original ↔ estorno e o botão "Estornar". Descartado: linha expansível. |
| 31 | **Filtros visíveis e período** (V8): busca, Tipo, Categoria e Período ("Hoje" padrão, "Últimos 7 dias", "Este mês", "Personalizado"), na URL. "Personalizado" usa um **componente próprio de período com calendário** **(corrigido)** pelo usuário (a recomendação era o tipo `date` nativo no `BaseInput`), numa spec da série UI (`@/specs/components/`), não na spec da tela. Base técnica, dependência e textos fechados no Lote 4C. |
| 32 | **O cozinheiro não acessa Movimentações** **(corrigido)** pelo usuário (a recomendação era ver o histórico sem valores). Rota `/movimentacoes` com `meta.roles` admin e estoquista (o item some do menu do cozinheiro); `GET /movements` e `GET /movements/summary` exigem admin ou estoquista (`403 FORBIDDEN_ROLE`), corrigindo a decisão 25. Sem variante de tela sem R$. |
| 33 | **Sobras do Figma da página.** Saem: "vs. ontem" (decisão 27), "Filtros avançados" (vira a barra da decisão 31), card "Motivos de perda" (promete relatórios que não existem, decisão 16). Textos: título da tabela "Histórico de movimentações" (não confundir com o "Histórico de alterações" do insumo); subtítulo "Acompanhe as entradas, saídas, perdas e ajustes do estoque." (sem "em tempo real"); cards "Total de entradas", "Saídas", "Perdas / Desperdício", "Estornos realizados" com "N estornos". O card "Como realizar um estorno?" fica, com o texto: "Lançou algo errado? Um administrador pode estornar o lançamento pelo menu da linha. O original continua no histórico e um lançamento contrário corrige o saldo." Sino e rodapé são do layout geral, fora desta tela. **(revisado em 2026-10-14, documento de remodelação do usuário)** Saem também o título "Histórico de movimentações" do cartão e o card "Como realizar um estorno?"; os cards seguem o Figma (Entrada verde, Saídas e Estornos cinza, Perdas vermelho), quatro numa linha (Transactions 10). |

### J. Modal e estorno (Lote 4C, fechado em 2026-10-13)

| # | Decisão |
|---|---------|
| 34 | **Modal "Nova Movimentação"** (`BaseDrawer`), aberto só pelo botão da página (abrir pelo detalhe do insumo fica como evolução). Blocos: tipo (4 cartões: Entrada "Recebimento / Compra", Saída "Consumo / Requisição", Perda "Validade / Descarte", Ajuste "Balanço de inventário"); insumo por busca com sugestões (só ativos, "Nome · SKU", `GET /items?search=`); quadro com saldo atual, custo médio e última compra ("Sem compras"); direção "Acrescentar" / "Retirar" só no Ajuste; unidade da mesma grandeza, começando na de exibição; quantidade com sufixo e prévia ("Entrada: +15 kg · Novo saldo: 60,5 kg"; "Saldo insuficiente: disponível 45,5 kg" desabilita o confirmar; **(revisado)** quantidades sem zeros à direita, como o `format_quantity` e o resto do app); custo (Entrada: alternador "Preço por {unidade}" / "Valor total" e quadro do total; Ajuste para acrescentar: preço pré-preenchido com o custo médio; baixas: quadro só de leitura "Valor da saída: 10 kg × R$ 89,90 = R$ 899,00"); motivo (obrigatório nas baixas e no Ajuste; "Origem / motivo (opcional)" na Entrada); observações; responsável (usuário logado, só leitura); aviso "Ao confirmar, o saldo é atualizado na hora e o lançamento fica no histórico com data, hora e usuário. Lançamentos não são editados: um erro é corrigido por estorno."; botões "Confirmar {tipo}" e "Cancelar". Atalho só "Tudo" nas baixas (saldo inteiro exato). Sucesso: fecha, aviso "Entrada de 15 kg de Filé mignon registrada.", recarrega histórico, cards e as consultas do estoque (`inventoryKeys.all`). **(revisado em 2026-10-14)** Atalhos que somam à quantidade: "+1/+5/+10/+25/Zerar" nas entradas e "-1/-5/-10/Tudo/Zerar" nas baixas; quadros, prévia e aviso amarelo do Figma; "Responsável" antes de "Observações" (Transactions 10). |
| 35 | **Aviso de preço fora do normal**, sem bloquear: na Entrada e no Ajuste para acrescentar, quando o preço por unidade difere mais de 50% da última compra: "Preço {N}% acima/abaixo da última compra (R$ X / {unidade}). Confira antes de confirmar." Só no frontend; sem última compra, sem aviso. |
| 36 | **Diálogo "Estornar lançamento"** (só admin), pelo menu da linha ou pelo painel de detalhes: resumo do original (código, data, insumo, tipo, quantidade, valor); efeito no saldo atual ("O saldo de Filé mignon passa de 60,5 kg para 45,5 kg.", **(revisado)** sem zeros à direita); justificativa com contador ("0/500 · mínimo 10"); "Sua senha" (`BasePasswordInput`); aviso "O lançamento original não é apagado. Será registrado um estorno com sinal contrário, com sua justificativa, data, hora e nome."; "Confirmar estorno" (perigo) e "Cancelar". Erros: `INVALID_PASSWORD` → "Senha incorreta." no campo; `INSUFFICIENT_STOCK` → mensagem com o disponível e "Corrija com um ajuste"; `MOVEMENT_ALREADY_REVERSED`/`MOVEMENT_NOT_FOUND` → fecha, recarrega e avisa; `ITEM_INACTIVE` → "Reative o insumo antes de estornar.". Depois: selo "Estornado" no original e "Estorno de MV-…" na linha nova. |
| 37 | **Componentes novos na spec UI-06**: `BaseDateRangePicker` (período "Personalizado", calendário pt-BR, início e fim) e `BaseCombobox` (busca com sugestões e carregamento assíncrono), ambos sobre o `reka-ui` já instalado. Se o uso direto exigir, `@internationalized/date` é declarado no `package.json` (instalação confirmada pelo usuário nesta decisão, `AGENT.md` §6.2); a UI-06 confere a biblioteca com teste descartável antes da entrega. Descartado: calendário feito do zero. |

### K. Fechamento (Lote 5, fechado em 2026-10-13)

| # | Decisão |
|---|---------|
| 38 | **Onze specs, na ordem da §5**, uma série na branch `feat/transactions`: um commit por spec concluída e um PR para a `develop` no fim (`AGENT.md` §7). Mudanças em `auth`, `inventory` e `components` são specs desses módulos. Descartado: juntar T02 + T03 ou T06 + T07 (specs grandes demais para revisar). |
| 39 | **Verificação final ponta a ponta** com os 11 fluxos do [roteiro](../../specs/transactions/ROTEIRO-IMPLEMENTACAO.md) §4 (skill `verify`). |
| 40 | **Documento do módulo** em [`README.md`](./README.md), escrito pelo agente a pedido do usuário (etapa 3) a partir deste acordo, em linguagem de negócio; daqui em diante segue o contrato de `@/docs/README.md` (o time mantém, o agente propõe). Junto: índice e roteiro em `@/specs/transactions/`, linha do módulo no `AGENT.md` §1 e em `@/specs/README.md`, pasta `learn/`. |

### L. Embalagem na Entrada (Lote 6, fechado em 2026-10-14)

Pedido do usuário depois da análise das telas contra o Figma (o frame `Entrada de Estoque` tem o bloco "Tipo de embalagem / unidade" com o quadro de equivalência). Fatos que moldaram a decisão: o livro-razão já guarda `package_id` e `applied_factor` (F3, `CHECK unit_or_package`); o cadastro do insumo já gerencia embalagens com fator na unidade base e situação ativa/inativa (Inventory 04); toda mudança de embalagem trava o insumo (`services/packages.py`); o histórico e o estorno já leem e copiam linhas por embalagem (`build_movement_outs`, `reverse_movement`).

| # | Decisão |
|---|---------|
| 41 | **Entrada por embalagem** (revisa a decisão 22). Só a Entrada (`purchase`) aceita `package_id` no lugar de `unit`, **exatamente um dos dois**; Saída, Perda e Ajuste seguem só na unidade (o frame de Saída não tem o bloco). A embalagem tem de ser **do insumo, da empresa e ativa** (`404 PACKAGE_NOT_FOUND`, `409 PACKAGE_INACTIVE`); o modal oferece só as ativas e **não cria embalagem** (o cadastro continua no detalhe do insumo). **Quantidade de embalagens só inteira**, e a quantidade na base tem de ficar exata (gramas e mililitros inteiros, unidade com até 3 casas), senão `422 PACKAGE_QUANTITY_NOT_EXACT`: preserva a regra da decisão 22 que faz o "Tudo" zerar sem resíduo, mesmo com fator fracionado. **Preço por embalagem** ("R$ por Caixa", como na nota fiscal; o `unit_price` vale por embalagem e o `total_value` não muda), com o equivalente por unidade de exibição mostrado na tela. A linha grava `package_id` e `applied_factor` (cópia do fator do momento), `input_unit` vazio; histórico e detalhe mostram o nome da embalagem e o custo por embalagem. Backend na Transactions 08, tela na Transactions 09. Descartados: embalagem também nas baixas (sem frame; Saída por caixa raramente é exata), quantidade fracionada de embalagens (abriria resíduo de grama) e preço sempre por kg (obriga a fazer a conta da nota fiscal à mão). |

## 3. Consequências

### 3.1. O que muda em relação ao sistema atual

| Antes | Depois | Decisões |
|-------|--------|----------|
| Livro-razão só com saldo inicial e estorno da troca de unidade | Entradas, saídas, perdas, ajustes e estornos, lançados pela tela | 16, 25 |
| Saldo = `SUM` de todo o livro da empresa a cada lista e resumo | Saldo = `balance_after` da última linha de cada insumo | 7 |
| Linha sem motivo, observação nem nome de quem lançou | `reason`, `notes`, `actor_name` | 6, 17 |
| Estorno só do saldo inicial, sem efeito pensado no custo | Estorno de qualquer movimento (menos saldo inicial e estorno), com senha, justificativa e custo médio recalculado | 9, 11, 13, 14 |
| Valoração por insumo: custo médio ou última compra | Só custo médio móvel; última compra é informação | 23, ADR-001 do `inventory` |
| `/movimentacoes` provisória, visível a todos | Página do motor, só admin e estoquista | 30, 32 |

### 3.2. Efeitos fora do módulo

- **`auth`:** função pública nova para conferir a senha do usuário (Auth 16). Nada muda no login, nos papéis nem no JWT.
- **`inventory`:** ADR-001 (Inventory 09 e 10); o motor vive dentro do módulo (decisão 5), reaproveitando `lock_item`, `units.py`, `valuation.py` e o repositório; leituras de saldo passam a usar `balance_after` (Transactions 01).
- **`components`:** UI-06 com `BaseDateRangePicker` e `BaseCombobox`.
- **`nav`:** a rota `movimentacoes` ganha `meta.roles` (admin, estoquista) e troca a tela provisória.
- **Harness:** módulo `transactions` no `AGENT.md` §1 e em `@/specs/README.md`.

## 4. Endpoints e códigos de erro

Prefixo `/api/v1/inventory`, com `Cache-Control: no-store` como o resto do módulo.

| Método | Rota | Papéis | Spec |
|--------|------|--------|------|
| `POST` | `/movements` | admin, estoquista | Transactions 02 |
| `GET` | `/movements` | admin, estoquista | Transactions 03 |
| `GET` | `/movements/summary` | admin, estoquista | Transactions 03 |
| `POST` | `/movements/{movement_id}/reversal` | admin | Transactions 04 |

Mudanças no contrato existente (Inventory 09): sai `PATCH /items/{item_id}/valuation-method`; `ItemOut` troca `valuation_method` e `current_cost` por `average_cost` e `last_purchase_cost`.

| Status | Códigos |
|--------|---------|
| `404` | `ITEM_NOT_FOUND`, `MOVEMENT_NOT_FOUND` (inclui outra empresa), `PACKAGE_NOT_FOUND` (embalagem de outro insumo ou empresa; decisão 41) |
| `409` | `ITEM_INACTIVE`, `INSUFFICIENT_STOCK`, `MOVEMENT_NOT_REVERSIBLE`, `MOVEMENT_ALREADY_REVERSED`, `PACKAGE_INACTIVE` (decisão 41) |
| `422` | `UNIT_NOT_ALLOWED`, `INVALID_PASSWORD` (campo `password`), `PACKAGE_QUANTITY_NOT_EXACT` (campo `quantity`; decisão 41), `VALIDATION_ERROR` |
| `403` | `FORBIDDEN_ROLE` |

## 5. Mapeamento das specs

Uma série, branch `feat/transactions` (decisão 38). Specs escritas de uma vez a pedido do usuário (2026-10-13); implementação nesta ordem.

| Ordem | Arquivo | Camada | Conteúdo | Decisões | Depende de |
|-------|---------|--------|----------|----------|------------|
| 1 | `auth/SPEC-16-PASSWORD-CHECK-AUTH.md` | Backend | Função pública que confere a senha do usuário, sem commit | 9 | Auth 08 |
| 2 | `inventory/SPEC-09-SINGLE-VALUATION-INVENTORY.md` | Backend | Remove `valuation_method` (migração, rota, schemas); `average_cost` e `last_purchase_cost`; lista e resumo pelo custo médio; ordem de publicação | 23, 24 | Inventory 04 |
| 3 | `inventory/SPEC-10-FRONT-SINGLE-VALUATION-INVENTORY.md` | Frontend | Sem cartões de regra nem troca no detalhe; última compra como informação | 23, 24 | Inventory 09 |
| 4 | `transactions/SPEC-01-LEDGER-BALANCE-TRANSACTIONS.md` | Backend | Migração (`reason`, `notes`, `actor_name`, `balance_after`, preenchimento, índices); saldo pelo `balance_after`; escritas atuais preenchem as colunas novas; teste contra `DISABLE TRIGGER` | 6, 7, 7.1, 29 | Inventory 09 |
| 5 | `transactions/SPEC-02-CREATE-MOVEMENT-TRANSACTIONS.md` | Backend | `POST /movements` (quatro tipos, custo, saldo insuficiente, concorrência) | 2, 16 a 23, 25, 28 | 01 |
| 6 | `transactions/SPEC-03-HISTORY-SUMMARY-TRANSACTIONS.md` | Backend | `GET /movements` (filtros, código) e `GET /movements/summary` | 26, 27, 29, 32 | 02 |
| 7 | `transactions/SPEC-04-REVERSAL-TRANSACTIONS.md` | Backend | `POST /movements/{id}/reversal` (senha, regras, recálculo do custo médio, concorrência) | 8 a 14, 19 | 02, Auth 16 |
| 8 | `components/SPEC-06-DATE-RANGE-COMBOBOX-UI.md` | Frontend | `BaseDateRangePicker` e `BaseCombobox` | 31, 37 | UI-05 |
| 9 | `transactions/SPEC-05-FRONT-MOVEMENTS-PAGE-TRANSACTIONS.md` | Frontend | `/movimentacoes`: tabela, filtros, cards, detalhes, acesso por papel | 30 a 33 | 03, UI-06 |
| 10 | `transactions/SPEC-06-FRONT-MOVEMENT-DRAWER-TRANSACTIONS.md` | Frontend | Modal "Nova Movimentação" | 34, 35 | 02, 05, Inventory 10, UI-06 |
| 11 | `transactions/SPEC-07-FRONT-REVERSAL-TRANSACTIONS.md` | Frontend | Diálogo de estorno | 36 | 04, 05 |
| 12 | `transactions/SPEC-08-PACKAGE-ENTRY-TRANSACTIONS.md` | Backend | Entrada por embalagem no `POST /movements` | 41 | 02 |
| 13 | `transactions/SPEC-09-FRONT-PACKAGE-ENTRY-TRANSACTIONS.md` | Frontend | Bloco "Tipo de embalagem / unidade" e equivalência no modal | 41 | 08, 06 |

As specs 12 e 13 entram na mesma branch e no mesmo PR (decisão 38), escritas uma por vez (skill `spec` §0), depois da série original.

Testes descartáveis no scratchpad antes de entregar a spec correspondente: preenchimento do `balance_after` com trigger desligado numa transação (Transactions 01); índice único parcial em `reversal_of_id` sob concorrência (Transactions 04); calendário e combobox do `reka-ui` e a dependência `@internationalized/date` (UI-06).

## 6. Pontos pendentes

### 6.1. Confirmações menores (fechadas na própria spec, se não houver objeção)

- Nomes finais de schemas, funções e mensagens de erro (a §4 é a base).
- Ordem de publicação entre backend e frontend na remoção de `valuation_method` (Inventory 09).
- Quantos insumos usam "Última compra" em produção, conferido pelo usuário antes do deploy da Inventory 09 (ADR-001 §4.2).
- Proposta de revisão do plano do time do `inventory` (ADR-001 §6). O time decide.
- **Resíduo de fração de grama ou mililitro vindo do cadastro** (decisão 22, revisada): o saldo inicial aceita 3 casas em g/ml e a embalagem aceita fator fracionado, então um insumo pode ter, por exemplo, 45.500,5 g. Nesse caso o "Tudo" (em kg, 3 casas) não zera e o meio grama não pode ser retirado (g só inteiro). Caso raro e sem efeito no valor. Se incomodar, a correção é levar a mesma regra de inteiros em g/ml ao cadastro (spec do `inventory`); o usuário decide quando aparecer.

### 6.2. Histórico da pauta

| Lote | Tema | Situação |
|------|------|----------|
| ~~1~~ | ~~Arquitetura e modelo de dados~~ | Fechado em 2026-10-12: decisões 5 a 7.1 |
| ~~2A~~ | ~~Segurança: quem estorna~~ | Fechado em 2026-10-12: decisões 8 a 10 |
| ~~2B~~ | ~~Regras do estorno~~ | Fechado em 2026-10-12: decisões 11 a 14 |
| ~~2C~~ | ~~Dispositivo~~ | Fechado em 2026-10-12: decisão 15 (cortado) |
| ~~3A~~ | ~~Tipos, motivo e papéis~~ | Fechado em 2026-10-12: decisões 16 a 18 |
| ~~3B~~ | ~~Quantidade, saldo e custo~~ | Fechado em 2026-10-13: decisões 19 a 24 |
| ~~4A~~ | ~~Contrato da API~~ | Fechado em 2026-10-13: decisões 25 a 29 |
| ~~4B~~ | ~~Tela de Movimentações~~ | Fechado em 2026-10-13: decisões 30 a 33 |
| ~~4C~~ | ~~Modal e estorno~~ | Fechado em 2026-10-13: decisões 34 a 37 |
| ~~5~~ | ~~Fechamento~~ | Fechado em 2026-10-13: decisões 38 a 40 |
| ~~6~~ | ~~Embalagem na Entrada~~ | Fechado em 2026-10-14: decisão 41 |

## 7. Fora do escopo (registrado)

- Lotes, validade e baixa por PVPS (decisão 4).
- Transferência entre praças e locais de estoque (decisão 3).
- Cards de quantidade somada entre insumos (decisão 1).
- Papel "Gerente" (`manager`) ou permissão de estorno por funcionário (decisão 8).
- Limite de tentativas de senha, na reautenticação e no login (decisão 10).
- Liberação temporária reaproveitável para ações sensíveis (decisão 9).
- Estorno parcial, estorno de estorno e estorno do saldo inicial (decisão 11).
- Prazo para estorno e fechamento de período (decisão 12).
- Recalcular o custo das saídas já gravadas entre o erro e o estorno (decisão 13).
- Conciliar a soma do livro com o valor do estoque depois de estornos ("ajuste de reavaliação" no relatório de CMV), quando o relatório existir (decisão 13, revisada).
- Índice de trigramas (`pg_trgm`) na busca do histórico, se a busca ficar lenta (decisão 29, revisada).
- Identificador do dispositivo no livro-razão e na auditoria (decisão 15).
- Lista fixa ou configurável de motivos (decisão 16).
- Cozinheiro lançando saídas e perdas (decisão 18).
- Saldo negativo (decisão 19).
- ~~Lançamento por embalagem comercial (decisão 22).~~ Entrou na Entrada pela decisão 41; nas baixas segue fora.
- Valoração do estoque pela última compra ou pela média de todas as compras do histórico (decisão 23).
- Fuso horário por empresa (decisão 26).
- Comparação "vs. ontem" e ajustes nos cards (decisão 27).
- Chave de idempotência no lançamento (decisão 28).
- Cozinheiro consultando o histórico de movimentações (decisão 32).
- Card "Motivos de perda" e relatórios por motivo (decisão 33).
- Abrir o modal pelo detalhe do insumo (decisão 34). ~~Atalhos numéricos~~: entraram na Transactions 10.
