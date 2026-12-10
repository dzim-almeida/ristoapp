# Revisões pendentes nas specs — `stock-count`

> **Arquivado em 2026-12-10.** Revisões das specs de 2026-11-25, já executadas nas próprias specs. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../../SUMMARY.md); decisões: [README.md](../../../../specs/stock-count/README.md).

Registro das mudanças que a sessão de Figma da rodada 1 (2026-11-24 e 2026-11-25) pede nas specs e no acordo. **Nada aqui foi executado nas specs**: elas serão revisadas em outra sessão. As telas estão em [`LINKS.md`](LINKS.md); as decisões numeradas, no [acordo](../../ACORDO.md).

Ao executar, siga a regra do Harness: spec com divergência recebe uma nota de revisão (`> **Revisão N (YYYY-MM-DD):** ...`), nunca uma correção silenciosa; a revisão de cada spec segue a skill `code-review` (§3) antes do commit.

> **Situação em 2026-11-25 (sessão de specs):** as revisões 1.1 (códigos), 2.1 a 2.7, 5.1 a 5.4 e 6.1 a 6.4 foram executadas como **Revisão 1** das specs Stock-Count 01 a 06, com o resumo no topo de cada uma. O que não é de backend (5.5, 5.6, 6.5 a 6.10) entrou nas specs de frontend Stock-Count 07 a 12, na Transactions 19 e na UI 17. Decisões novas, registradas no acordo: 34 (causa em lista fechada, **a confirmar**), 35 (modalidade trava), 36 (insumo inativo bloqueia o grupo), 37 (prévia da rotina e lista de responsáveis pelo servidor) e a ampliação da 33 (eventos `started` e `submitted`). Itens de design ainda sem frame: Contagem corretiva (§7), "Ver rodadas anteriores", o diálogo de responsável ao iniciar uma rotina cujo padrão foi desativado e o menu da linha da rotina na Visão Geral.

## 1. Decidido pelo usuário (executar)

### 1.1. Tirar os códigos de rotina e de grupo (decisão 18)

O acordo já foi atualizado (commit `ccd440a`): só a execução tem código (`CT-NNNN`). Rotina e grupo são identificados pelo nome, único por empresa. Falta alinhar as specs. Linhas conferidas em 2026-11-25; confirme antes de editar.

| Spec | Onde | O que fazer |
|------|------|-------------|
| Stock-Count 01 | Linha 18 (lista de entregas), 76-77 (tabela de grupos congelados na execução: `group_code_number`), 83 (`stock_count_counters`, tipos de contador), 102 (`CHECK routine_consistent` com `routine_code_number`), 136-137 (`CODE_PREFIXES` e `CODE_MIN_DIGITS`), 155 (docstring), 197 (D1) e 228 (caso de teste 01 de `format_code`) | Remover os tipos `routine` e `group` do contador e das constantes, as colunas `routine_code_number` (execução) e `group_code_number` (grupos congelados) e o `routine_code_number` do `CHECK`. Ajustar a migração e o caso de teste (`CT-0001`, `CT-0042`, `CT-12345`). A tabela de contadores continua, só com `execution`. |
| Stock-Count 02 | Linha 74 (`search` por nome ou código), 95 (`code` em `GroupListOut`), 147 (critério de aceite do `GR-NNN`), 159-160 e 178 (casos de teste) | Remover o `code` da resposta e do critério; a busca passa a ser só por nome (sem acento) e, se mantida, pelo nome de insumo. Refazer os casos 01, 02 e 20. |
| Stock-Count 03 | Linha 107 (`RoutineListOut`: `code` da rotina e `code` dentro de `groups`), 152 (`create_routine` gera `RT-NNN`), 220 e 237 (casos 15 e 32) | Remover `code` da rotina e dos grupos listados; `create_routine` não pede mais `next_code_number(kind="routine")`; a busca deixa de aceitar `RT-001`. |
| Stock-Count 04, 05 e 06 | 4, 1 e 1 ocorrências de "code" (não conferidas uma a uma) | Conferir se alguma citação é de `RT-` ou `GR-` (por exemplo, o snapshot da execução com `routine_code`). O `CT-NNNN` fica. |

## 2. Provável, depende da aprovação da rodada 1 (não executar antes)

| # | Mudança | Origem na tela |
|---|---------|----------------|
| 2.1 | **Filtro de categoria na lista de grupos.** O `GroupListQuery` da Stock-Count 02 só tem `search` e `status` (linhas 74-75). O acordo §3.1 pede "busca e categoria", e a tela 3 tem o filtro "Todas as categorias". Definir como o filtro age (grupos que contêm ao menos um insumo da categoria) e acrescentar o parâmetro e o caso de teste. | Tela 3 |
| 2.2 | **Coluna "Rotinas vinculadas" na lista de grupos.** A tela 3 mostra o nome da rotina de cada grupo, mas o `GroupListOut` não tem isso, e a Stock-Count 02 vem antes da 03 (rotinas). Decidir: o grupo devolve a contagem ou os nomes das rotinas ativas (a Stock-Count 03 estende a lista), ou a coluna sai da tela. | Tela 3 |
| 2.3 | **Lista de execuções.** A tela 2 mostra: origem (rotina, avulsa ou corretiva "corrige CT-NNNN"), modalidade, "N de M itens", "N itens movimentados" e "corrigida por CT-NNNN". Conferir se o `ExecutionListOut` da Stock-Count 04 e 06 devolve cada um desses campos. A `RoutineListOut` (Stock-Count 03, linha 107) já traz `next_date`, `overdue_date`, `not_performed_count` e `open_execution`. | Telas 1 e 2 |
| 2.4 | **Histórico da rotina com acurácia e "N excluídos".** A tela 8 mostra, por execução, a acurácia (só admin) e "14 de 15 · 1 excluído". Conferir o resumo de resultado (Stock-Count 06, decisões 24 e 29) e o filtro por rotina na lista de execuções. | Tela 8 |
| 2.5 | **Menu de ações da rotina.** "Pausar" e "Retomar" já existem (`PATCH /routines/{id}/status`). "Cancelar o dia" (`POST /routines/{id}/occurrences/cancel`) deve ficar indisponível quando já há execução aberta daquela ocorrência (`OCCURRENCE_BLOCKED_BY_OPEN`). Conferir a Stock-Count 03. | Tela 8 e menu 7-1 |
| 2.6 | **Seletor de grupos da rotina.** Lista só grupos ativos (os já na rotina aparecem desabilitados). Conferir se `GET /groups/options` (Stock-Count 02) serve a esse seletor e a mensagem de `ROUTINE_NO_ACTIVE_GROUPS`. | Diálogo 6-1 |
| 2.7 | **Mensagens de erro de campo** da folha 11: `GROUP_NAME_TAKEN`, `ROUTINE_NAME_TAKEN`, `SELECTION_EMPTY`, `ROUTINE_NO_ACTIVE_GROUPS`, `GROUP_ITEM_INACTIVE`. Conferir se os textos de tela devem vir da API ou da tela. | Folha 11 |

## 3. Decisões da rodada 1

**Resolvidas em 2026-11-25:**
1. **Grupos:** a lista única com diálogo de seleção em lote é a oficial. As telas de duas colunas foram apagadas do Figma.
2. **Detalhes da rotina:** vale a versão com a faixa da ocorrência e o cartão em 4 colunas. A de quatro cartões foi apagada.

3. **"Atrasada" é condição, não estado (decisão 32).** A rotina atrasada mantém o selo "Programada"; a coluna Ocorrência mostra a data em vermelho e "Atrasada · +N não realizadas". No acordo §3.1, o texto "Atrasada com +N não realizadas" vale como rótulo de exibição, não como estado. Nenhuma spec de backend muda por isso: `RoutineListOut` já devolve `overdue_date` e `not_performed_count`.
4. **Coluna "Modalidade" sai da aba Execuções.** A linha de origem indica "Contagem aberta" só nas execuções abertas (a cega é o padrão e não aparece). A modalidade completa fica no detalhe da execução (rodada 2). O `ExecutionListOut` ainda precisa devolver a modalidade para essa indicação (ver 2.3).

Todas as decisões da rodada 1 estão resolvidas e as telas foram aprovadas pelo usuário em 2026-11-25.

## 4. Para as specs de frontend (Stock-Count 07 a 12 e Transactions 19), depois da aprovação

- **Componentes base que o desenho pede e que talvez não existam em `frontend/src/shared/components/`** (não verificado): menu de três pontos (dropdown de ações), controle segmentado (abas e modalidade), diálogo com lista selecionável em lote e botão tracejado de "adicionar". Se faltarem, viram specs da série UI (`specs/components/`), não parte das telas.
- **Fonte e padrão:** Inter, no padrão da Visão Geral do Estoque.
- **Papéis (frame 13):** estoquista não acessa as rotas de escrita (grupo e rotina) e vê as listas em leitura; cozinheiro não acessa o módulo.
- **Responsivo:** tablet e celular só estão descritos no frame 13, não desenhados.
- **Rodadas 2 e 3** ainda não existem: Contagem avulsa, Progresso, Medição, Conferência, Resultado e diálogos.

## 5. Achados da rodada 2 (Contagem avulsa, Progresso e Medição)

Conferidos nas specs 04 e 05 em 2026-11-25. Dependem da aprovação da rodada 2.

| # | Achado | Spec |
|---|--------|------|
| 5.1 | **Códigos de grupo e de rotina também aparecem nas respostas da execução:** `routine {id, code, name}` e `groups [{id, code, name, ...}]` em `ExecutionListOut`, `ExecutionOut` e `PreviewOut` (Stock-Count 04, linhas 127-129) e `groups [{id, code, name}]` em `ItemOut` (Stock-Count 05, linha 104). Entram na revisão do item 1.1. | 04 e 05 |
| 5.2 | **A tela de medição precisa das opções de unidade e das embalagens ativas de cada insumo.** O `ItemOut` não traz isso e a Stock-Count 05 não expõe uma rota para elas (as embalagens vêm de `get_item_packages` só no servidor, linha 42). Decidir: acrescentar `packages` (e as unidades compatíveis) ao `ItemOut`, ou o frontend consulta o Inventory. | 05 |
| 5.3 | **Aviso "N insumos desta contagem também estão em CT-XXXX".** O `ItemOut` tem `other_executions` por item, mas a `ExecutionOut` não tem o total agregado, e a lista de itens é paginada. Decidir: campo agregado na `ExecutionOut` (por exemplo, contagem de insumos em outras execuções abertas) ou o aviso só por item. | 04 e 05 |
| 5.4 | **Resumo deduplicado da avulsa:** o `PreviewOut` já traz `item_count` (únicos), `skipped_inactive`, `groups[].item_count` e `too_large`. O "N insumos em mais de um grupo" é a soma dos grupos menos `item_count`, calculada na tela. | 04 |
| 5.5 | **"Assumir contagem"** (admin que não é o responsável) usa `POST /executions/{id}/assign` com o próprio id; o diálogo de atribuir é da rodada 3. | 04 |
| 5.6 | **Menu do item (Excluir item, admin)** não está nas telas de Medição; entra na rodada 3 com o diálogo. | 05 |

## 6. Achados da rodada 3 (Conferência, Resultado e diálogos)

Conferidos na Stock-Count 06 em 2026-11-25. A rodada 3 foi aprovada pelo usuário em 2026-11-25.

| # | Achado | Spec |
|---|--------|------|
| 6.1 | **Resolvido pelo usuário em 2026-11-25: o estoquista não vê valores em R$ nem custo.** O servidor deve omitir `estimated_value`, `cost_missing`, `shortage_value`, `surplus_value`, `net_value` e `items_without_cost` das respostas de `GET /result` e `/result/summary` para o estoquista (como a contagem cega omite o saldo), e a Stock-Count 06 (caso 16) muda: admin e estoquista recebem os mesmos itens e a mesma diferença, mas só o admin recebe valores. O acordo (decisão 13) já traz o esclarecimento. | 06 |
| 6.2 | **Causa por item na validação:** a tela mostra um seletor "Causa" por item (opcional, "Não identificada"). O `ValidateRequest.causes` aceita texto livre (`cause`, máx. `CAUSE_MAX_LENGTH`). Decidir se a causa é texto livre ou uma lista curta de causas comuns (quebra, perda, erro de lançamento...). | 06 |
| 6.3 | **Aceitar item movimentado:** a tela usa uma caixa "Aceitar" por item e só habilita "Validar" quando todos estão aceitos ou recontados, o que casa com `accepted_moved_item_ids` e `MOVED_ITEMS_NOT_ACKNOWLEDGED`. | 06 |
| 6.4 | **Histórico da contagem:** a tela 23 usa `GET /executions/{id}/events` (`EventOut`: tipo, item, autor, motivo, detalhes). Os textos de cada `event_type` (iniciada, enviada, recontagem pedida, item excluído, atribuída, validada, cancelada, dia cancelado) são de tela e precisam de um mapa. | 06 e 04 |
| 6.5 | **Aviso de vendas atrasadas (decisão 4):** a Conferência lê `GET /sales/status` no frontend; nenhum contrato novo. | frontend |
| 6.6 | **Lotes do semi-preparado:** a linha expansível usa `GET .../items/{item_id}/lots`, só leitura e sem comparação com o físico (decisão 5). | 06 |
| 6.7 | **"Contagem corretiva":** `POST /executions/{id}/corrections` com `item_ids` opcional; a tela de seleção dos itens da corretiva reaproveita a Contagem avulsa (frame 14). Falta desenhar a variante com os itens pré-selecionados (decisão 31). | 06 e rodada 3 |
| 6.8 | **Três pontos nas tabelas de resultado.** Na tabela do resultado concluído (tela 23) e no histórico da rotina (tela 8), a coluna de ação virou um botão de três pontos sem cabeçalho. No resultado, o clique leva direto a Movimentações já preenchido (decisão 3, Transactions 19), sem abrir menu; a dica "Ajustar estoque" aparece ao passar o mouse. No histórico da rotina, leva direto ao resultado da execução. Sem mudança de contrato. | Transactions 19 e frontend |
| 6.9 | **Revisão dos movimentados numa gaveta.** O aviso "N itens tiveram movimento" abre uma gaveta com um cartão por item (esperado no início, contado, "Ver movimentações deste insumo", "Aceitar movimento" ou "Pedir recontagem"). Aceitar é estado de tela até validar: vai em `accepted_moved_item_ids` no `POST /validate`, e "Desfazer" é só da tela. A API não informa o que mudou no saldo (só que houve movimento), então a gaveta mostra o link para Movimentações. Sem mudança de contrato. | 06 |
| 6.10 | **Diferenças e valores em cor e com sinal.** Faltas em vermelho com "−" e sobras em verde com "+", sem setas, em todos os valores (diferença, percentual, valor estimado, faltas, sobras e líquido). Um valor vermelho sem sinal pode ser lido como "diminuiu" em vez de "negativo". A API continua devolvendo o valor assinado; o frontend formata. | frontend |

## 7. Situação do design

Rodadas 1, 2 e 3 aprovadas em 2026-11-25. O que falta, em outra sessão: revisar o acordo e as specs 01 a 06 (itens 1.1, 2.x, 5.x e 6.x acima), escrever as specs de frontend (Stock-Count 07 a 12 e Transactions 19) e o `ROTEIRO-IMPLEMENTACAO.md`, e desenhar a Contagem corretiva com os itens pré-selecionados (decisão 31) e as versões de tablet e celular.

## 8. Execução da revisão de frontend (2026-12-07)

Sessão filha da série ADR-003, item 5 da seção 8.5 do [PROGRESSO](../PROGRESSO-CONTAGEM-E-ETIQUETA.md). Escopo: specs de frontend 07 a 12, 19 e 20 (uma nota de revisão por spec) e a troca "Esperado" → "Estoque atual" no Figma (A3 do acordo). Decisões 168 a 178 (Revisão 9 do acordo) aplicadas onde tocam a spec.

### 8.1. Executado

| Item | O que foi feito | Onde |
|------|-----------------|------|
| 5.6 | Menu do item e "Excluir item" entram na Conferência (ExcludeItemDialog) | Stock-Count 11 |
| 6.5 | Aviso de vendas sai da Conferência (decisão 118: vendas só análise) | Stock-Count 11, Revisão 7 |
| 6.8 | Três pontos no resultado e no histórico, sem cabeçalho | Stock-Count 12, Revisão 2; Stock-Count 20, Revisão 3 |
| 6.9 | Gaveta de movimentados sai, trocada pelas pendências de `GET /pendings` | Stock-Count 11, Revisão 6; Stock-Count 19, Revisão 6 |
| A3 / D8 | Rótulo "Esperado" → "Estoque atual": 11 textos da Rodada 2 · F trocados no Figma (`ESPERADO` → `ESTOQUE ATUAL`, `ESPERADO NO MARCO` → `ESTOQUE ATUAL NO MARCO`, seção `1528:3480`). A Rodada 5 já trazia "ESTOQUE ATUAL" | Figma, página "RistoApp - Contagem e Etiqueta" |
| 168 a 178 | Decisões aplicadas nas specs 11, 12, 19 e 20 (contrato de validação, texto do QR, devolver pela contagem, sobra sem custo, estorno da leitura) | Notas de revisão de cada spec |

Specs com nota de revisão nesta sessão: 07 (Rev. 5), 08 (Rev. 3), 09 (Rev. 5), 10 (Rev. 6), 11 (Rev. 9), 12 (Rev. 5), 19 (Rev. 8), 20 (Rev. 8). Sem mudança de texto nas specs 07, 08 e 09 (as decisões 168 a 178 não as tocam).

### 8.2. Em aberto, com o motivo

| Item | Motivo |
|------|--------|
| Frases "o saldo esperado…" e "Com saldo esperado" nos frames aprovados da Rodada 2 · E (seção `1527:2876`) | Os rótulos "Saldo esperado: X" já foram trocados por "Estoque atual: X" (8.3, item 1). As frases descritivas não foram alteradas: a redação delas segue sem confirmação do usuário |
| "ESPERADO VENDAS" e "CONSUMO ESPERADO" (Rodada 4 · K, seção `1619:6481`) | Pendência de revisão da feature (8.3, item 2): não decidido agora. Não alterados no Figma nem nas specs |
| Justificativa mínima de "Devolver ou justificar" | Resolvido pelo usuário: 10 caracteres (8.3, item 3) |
| Justificativa da "Entrada na sobra" com custo | Resolvido pelo usuário: não exige justificativa (8.3, item 4) |
| Corpo de "Validar e baixar" com `discards`, `read_reversals` e `password` (Stock-Count 11 e 19) | Contrato aprovado (172) e já no backend, mas o frontend não envia os campos. É implementação, não revisão; fica para a sessão de código |
| Specs 13, 14, 15 e 32 (frontend) | Fora da lista desta sessão (07 a 12, 19 e 20). Continuam pendentes da seção 8.5, item 5 do PROGRESSO |
| Item 6.7 (variante da Contagem corretiva com itens pré-selecionados, decisão 31) | Não verificado nesta revisão |
| Item 6.10 (sinal e cor de diferenças) | Não verificado nesta revisão |
| Itens 5.1 a 5.4 e 6.1 a 6.4 | Não verificados nesta revisão (ficaram de rodadas anteriores) |

### 8.3. Confirmações do usuário (2026-12-07)

| # | Decisão | Aplicado em |
|---|---------|-------------|
| 1 | "Saldo esperado: X" → "Estoque atual: X" na Rodada 2 · E (10 textos no Figma) | Figma; Stock-Count 10 (Revisão 7) e 19 (Revisão 9) |
| 2 | "ESPERADO VENDAS" e "CONSUMO ESPERADO" não decididos agora: não alterar o Figma nem as specs; registrar como **pendência de revisão da feature** (vamos rever depois) | Esta seção. Sem alteração no Figma |
| 3 | Justificativa mínima de "Devolver ou justificar" (decisão 174): **10 caracteres**, sem mudar código | Stock-Count 19 (Revisão 9), caso 14 |
| 4 | "Entrada na sobra" com custo **não exige justificativa** (decisão 175) | Stock-Count 19 (Revisão 9), caso 13, ajustado na implementação |

### 8.4. Confirmações de textos (sessão filha da série, 2026-12-07)

Registro feito a partir do pedido da sessão coordenadora, que relata a confirmação do usuário. Nenhum código foi alterado e o Figma não foi aberto nem alterado nesta sessão.

| # | Texto | Situação | Código (divergências, não alteradas) | Figma |
|---|-------|----------|--------------------------------------|-------|
| 1 | "O estoque atual aparece durante a contagem." (cartão "Contagem aberta"; substitui "O saldo esperado aparece durante a contagem.") | Confirmado. Specs: Stock-Count 14, Revisão 4 e 5 | `frontend/src/features/stock-count/components/ModalityCards.vue:38` e o teste `ModalityCards.test.ts:15` ainda trazem "O saldo esperado aparece durante a contagem." | Precisa trocar a frase no frame do cartão "Contagem aberta". Não feito |
| 2 | "o saldo esperado…" (frase da Medição aberta, Stock-Count 10, Revisão 7) | Mesma frase do item 1: Stock-Count 10, Revisão 8 | Sem código com a frase nova | Mesmo que o item 1 |
| 3 | "Com saldo esperado" | Relatado como confirmado, **mas a redação confirmada não veio no pedido**. Nada foi registrado como texto novo | Não encontrada no código | Pendente: falta a redação confirmada |
| 4 | "ESPERADO VENDAS" e "CONSUMO ESPERADO" | **Conflito, não registrado como confirmado.** O item 2 da §8.3 (mesmo dia) diz "não decididos agora". Falta o usuário dizer qual vale | "Consumo esperado" nos cartões de vendas (o `BaseStatCard` deixa em maiúsculas por CSS). "ESPERADO VENDAS" não aparece em tela: `CountReportView` não mostra vendas (decisão 147). Ainda consta na Stock-Count 21 (Frontend, §9.4 `ReportSemiTable`) | Sem alteração. Decisão pendente |

Figma: precisa de atualização para o item 1 (e o item 2, se for a mesma frase). Não verificado nesta sessão.
