# Stock-Count 11 — Conferência, recontagem e validação

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-26) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 05](./SPEC-05-MEASUREMENT-STOCK-COUNT.md) e [Stock-Count 06](./SPEC-06-REVIEW-VALIDATION-STOCK-COUNT.md) (backend, Revisão 1), [Stock-Count 10](./SPEC-10-FRONT-PROGRESS-MEASUREMENT-STOCK-COUNT.md) |
| Bloqueia     | [Stock-Count 12](./SPEC-12-FRONT-RESULT-HISTORY-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO.md) decisões 4, 5, 6, 7, 8, 13, 24, 29, 30 e 34; Figma "21 · Conferência e validação" (`1123:2`), "21-1 · Menu do item" (`1115:459`), "21-2 · Revisar itens movimentados" (`1123:504`), "22 · Diálogos" (`1116:2`, diálogos 3, 5 e 6), "25 · Estados" (`1118:464`) e "26 · Anotações" (`1118:654`), em [`figma/LINKS.md`](../../../docs/stock-count/archive/figma/LINKS.md); skill `design` |

---

## 1. Objetivo

A tela do **admin** para conferir uma contagem enviada (`/contagem/execucoes/:executionId/conferencia`): ver, item a item, o esperado, o físico, a diferença e o valor estimado; escolher a causa; revisar os itens que tiveram movimento (aceitar ou pedir recontagem); pedir recontagem, excluir item e ver as rodadas anteriores; e **validar**. Nada aqui muda o saldo do estoque.

## 2. Escopo

**Dentro do escopo**
- A rota e a view; o resumo, a tabela do resultado (compartilhados com a Stock-Count 12), o aviso de vendas atrasadas, o aviso e a gaveta dos itens movimentados, o menu do item e os diálogos de excluir, recontagem e validar; os estados; o service de resultado; os testes.

**Fora do escopo**
- O resultado da contagem concluída, o "Ajustar estoque", o histórico e a contagem corretiva (Stock-Count 12); a conferência do estoquista (não existe: ele só vê o resultado depois do envio, Stock-Count 12).

## 3. Inventário do Figma

| Elemento | Texto exato |
|----------|-------------|
| **Cabeçalho (`1123:2`)** | Breadcrumb "Início › Contagem › Conferência"; "Voltar para Contagem"; título "{rotina} · CT-0031"; selo "Aguardando validação"; subtítulo "Confira a divergência de cada item, aceite ou peça recontagem e valide. Depois de validada, a contagem não muda mais."; botão primário "Validar contagem"; ficha (a da Stock-Count 10) com "Enviada" ("Hoje, 09:15" e "há 20 minutos") |
| **Vendas atrasadas** | Aviso âmbar "As vendas estão lançadas só até 22/11" · "O saldo de referência não considera as vendas depois dessa data. Lance as vendas antes de ajustar o estoque." · botão "Lançar vendas" |
| **Itens movimentados** | "2 itens tiveram movimento durante a contagem" · "Revise cada um: aceite ou peça recontagem. Falta decidir 1 de 2." · "Ver movimentações" · "Revisar itens" |
| **Resumo** | Quatro cartões: "ACURACIDADE" `86%` ("12 de 14 itens sem divergência"), "FALTAS" `−R$ 214,40` ("3 itens"), "SOBRAS" `+R$ 38,00` ("1 item"), "LÍQUIDO" `−R$ 176,40` ("1 item sem custo fica fora") |
| **Filtros** | "Buscar por nome ou código..." · "Todos os grupos" · "Todas as divergências" |
| **Tabela** | Colunas INSUMO · ESPERADO · FÍSICO · DIFERENÇA · VALOR EST. · CAUSA · ALERTAS · (menu). Linha: nome e, ao lado, a diferença em selo colorido ("−7 un" vermelho, "+3 un" verde), abaixo o grupo e o percentual ("Bebidas do Salão · −14,58%"); "48 un" · "41 un"; a diferença e o valor ("−R$ 87,50", ou "igual" e "R$ 0,00"); a causa ("Quebra", "Não identificada" ou "—"); os alertas ("Movimentado", "Movimento aceito", "Sem custo"). Semi-preparado: linha expansível "Lotes de Molho de Pimenta Artesanal (2)" · "só leitura, sem comparação com o físico" · "L-0231 · Validade 02/12/2026 · 1,500 kg" · "L-0229 · Validade 30/11/2026 · 0,800 kg"; item sem custo: "sem custo" no lugar do valor |
| **Rodapé** | "Exibindo 1 a 7 de 15 itens" · "1 de 2 itens movimentados revisados. Revise o outro para poder validar." |
| **Itens excluídos** | Bloco "Itens excluídos (1)" · "ficam fora dos totais e do envio" · "{insumo} · Excluído por Carlos André: "Garrafa quebrada, item descontinuado."" com o selo "Excluído" |
| **Menu do item (`1115:459`)** | "Pedir recontagem" · "Ver rodadas anteriores" (só se o item já foi recontado) · "Excluir item"; "Só o admin vê este menu." |
| **Gaveta (`1123:504`)** | "Itens movimentados" · "O saldo destes insumos mudou entre o início da contagem (07:32) e o envio (09:15). Decida cada um." · "1 de 2 revisados"; um cartão por item: nome, "BEB-004 · Destilados", "Esperado no início" `4 un`, "Contado" `0 un`, o link "Ver movimentações deste insumo" e "Aceitar movimento" · "Pedir recontagem" (ou "Movimento aceito" · "Desfazer"); "Aceitar não muda o saldo nem o resultado." · "Fechar" |
| **Excluir item (diálogo 3)** | "Excluir este item da contagem?" · "{insumo} · BEB-006 · Destilados" · "O item sai dos totais e do envio. O registro e as medições ficam preservados e aparecem como "Excluído"." · "Justificativa" (obrigatória, "37/500") · "Voltar" · "Excluir item" |
| **Pedir recontagem (diálogo 5)** | "Pedir recontagem do item" · "{insumo} · Rodada 1 → 2" · "Motivo" (obrigatório, "48/500") · "Responsável pela recontagem" (select, "Marcos Silva (atual)") · "Trocar o responsável reatribui a contagem inteira." · "Quem recontar refaz todo o conjunto de medições do item. A rodada anterior fica guardada. Em contagem cega, a nova rodada não mostra saldo nem diferença." · "Voltar" · "Pedir recontagem" |
| **Validar (diálogo 6)** | "Validar a contagem CT-0031?" · "CT-0031 · Aguardando validação · {rotina} · 14 itens conferidos" · "Acuracidade" `86%`, "Líquido" `−R$ 176,40`, "Movimentados aceitos" `2 de 2` · "Depois de validada, a contagem não muda mais. Se achar um erro, abra uma contagem corretiva." · "Validar não altera o saldo do estoque. Para corrigir o saldo, use "Ajustar estoque" no resultado." · "Voltar" · "Validar contagem" |
| **Estados (`1118:464`)** | Carregando: esqueleto do resumo e da tabela, ações desabilitadas. Antes do envio (`RESULT_NOT_AVAILABLE`): "Resultado ainda não disponível" · "O resultado só aparece depois que a contagem é enviada" · "Termine as medições e envie a contagem. O resultado fica disponível logo em seguida." · "Voltar ao progresso". Sem divergência: "Nenhuma divergência" · "Todos os 14 itens conferidos bateram com o saldo de referência. Acuracidade de 100%."; filtro sem resultado: "Nenhum item encontrado" · "Nenhum resultado para os filtros aplicados." · "Limpar filtros". Tudo excluído: "Todos os itens foram excluídos. Cancele a contagem; ela não pode ser validada." · "Cancelar contagem" (o "Validar contagem" fica desabilitado). Bloqueios ao validar: "Há itens com movimento durante a contagem. Aceite-os ou peça recontagem.", "Há itens sem medição. Conte todos ou peça ao administrador para excluir.", "Esta contagem já foi corrigida por CT-0032." e "Não foi possível validar agora. Tente novamente." · "Tentar novamente". Erro: "Não foi possível carregar o resultado" · "Verifique sua conexão e tente novamente."; 404: "Contagem não encontrada" · "Ela pode ter sido removida ou não pertence a esta empresa." |
| **Papéis e adaptação (`1118:654`)** | Só o admin vê a conferência (o estoquista vê o resultado depois do envio, Stock-Count 12). Tablet: resumo 2×2, a tabela esconde "Esperado" e "Valor est.", o detalhe do item abre numa gaveta. Celular: cada item vira um cartão com a diferença em destaque, "Validar contagem" fixo no rodapé, os filtros num painel; os diálogos em tela cheia |

**Sobras e divergências do desenho (registradas):**
(a) "Ver rodadas anteriores" não tem tela no frame: esta spec define uma **gaveta** `RoundsDrawer` (§9.7), aprovada pelo usuário em 2026-11-25 como desenho mínimo;
(b) a causa aparece como texto "Quebra" e "Não identificada" no frame; a lista completa das opções não está aberta: as seis do acordo (decisão 34), com os rótulos "Quebra", "Perda", "Consumo não lançado", "Entrada não lançada", "Erro de contagem" e "Não identificada", confirmadas pelo usuário em 2026-11-25;
(c) "Exibindo 1 a 7 de 15 itens" soma o excluído; a API lista **só os contados** (14) e os excluídos vêm do bloco à parte (Stock-Count 06 D11): o rodapé diz "de 14 itens";
(d) o desenho coloca o aviso de vendas só na conferência e no resultado do admin; a regra "vendas atrasadas" (§9.3) é proposta;
(e) o breadcrumb com o código ("Início › CT-0031") é estático nesta spec (Stock-Count 07 D2).

## 4. Estrutura de arquivos

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/stock-count/route.ts` | alterar | A filha `conferencia` (§5), só admin |
| `frontend/src/features/stock-count/service.ts` | alterar | Resultado, resumo, lotes, rodadas, excluídos, excluir, recontagem, validar, vendas (§8) |
| `frontend/src/features/stock-count/schemas/result.schema.ts` | criar | `ResultItemOut`, `ResultItemReadOut`, `ResultSummaryOut` e o de leitura |
| `frontend/src/features/stock-count/schemas/round.schema.ts` | criar | `RoundOut`, `EventOut` |
| `frontend/src/features/stock-count/schemas/review-actions.schema.ts` | criar | Excluir, recontagem, validar |
| `frontend/src/features/stock-count/schemas/sales-status.schema.ts` | criar | `GET /sales/status` (schema próprio) |
| `frontend/src/features/stock-count/composables/useResult.ts` | criar | Itens do resultado, com filtros na URL |
| `frontend/src/features/stock-count/composables/useResultSummary.ts` | criar | O resumo |
| `frontend/src/features/stock-count/composables/useExcludedItems.ts` | criar | Os itens excluídos |
| `frontend/src/features/stock-count/composables/useItemLots.ts` | criar | Lotes de um semi-preparado |
| `frontend/src/features/stock-count/composables/useRounds.ts` | criar | Rodadas de um item |
| `frontend/src/features/stock-count/composables/useSalesStatus.ts` | criar | `GET /sales/status` |
| `frontend/src/features/stock-count/composables/useReviewState.ts` | criar | Aceites e causas na tela (§9.5) |
| `frontend/src/features/stock-count/composables/useExcludeItem.ts` | criar | Excluir item |
| `frontend/src/features/stock-count/composables/useRequestRecount.ts` | criar | Pedir recontagem |
| `frontend/src/features/stock-count/composables/useValidateExecution.ts` | criar | Validar |
| `frontend/src/features/stock-count/components/ResultSummaryCards.vue` | criar | Os quatro cartões (a 12 os reaproveita) |
| `frontend/src/features/stock-count/components/ResultTable.vue` | criar | A tabela (a 12 a reaproveita, §9.4) |
| `frontend/src/features/stock-count/components/ResultFilters.vue` | criar | Busca e filtros |
| `frontend/src/features/stock-count/components/SignedValue.vue` | criar | Valor com cor e sinal |
| `frontend/src/features/stock-count/components/CauseSelect.vue` | criar | O seletor de causa |
| `frontend/src/features/stock-count/components/ItemAlerts.vue` | criar | "Movimentado", "Movimento aceito", "Sem custo" |
| `frontend/src/features/stock-count/components/ItemLotsRow.vue` | criar | A linha expandível dos lotes |
| `frontend/src/features/stock-count/components/ExcludedItemsBlock.vue` | criar | O bloco dos excluídos (a 12 o reaproveita) |
| `frontend/src/features/stock-count/components/SalesStatusNotice.vue` | criar | O aviso de vendas |
| `frontend/src/features/stock-count/components/MovedItemsNotice.vue` | criar | O aviso dos movimentados |
| `frontend/src/features/stock-count/components/MovedItemsDrawer.vue` | criar | A gaveta |
| `frontend/src/features/stock-count/components/ResultItemMenu.vue` | criar | O menu do item |
| `frontend/src/features/stock-count/components/ExcludeItemDialog.vue` | criar | Excluir |
| `frontend/src/features/stock-count/components/RecountDialog.vue` | criar | Recontagem |
| `frontend/src/features/stock-count/components/ValidateDialog.vue` | criar | Validar |
| `frontend/src/features/stock-count/components/RoundsDrawer.vue` | criar | Rodadas anteriores |
| `frontend/src/features/stock-count/views/ReviewView.vue` | criar | A conferência |
| `frontend/src/features/stock-count/views/ReviewView.stories.ts` | criar | Stories (caso 44) |
| `frontend/src/features/stock-count/constants.ts`, `types.ts`, `utils.ts`, `fixtures.ts`, `README.md` | alterar | Causas, filtros, formatação com sinal, exemplos |
| (testes) | criar | Casos 01 a 46, ao lado de cada arquivo |

Conferido no código (2026-11-25):
- O resultado vem de `GET /result` (só itens contados, uma página por vez), `GET /result/summary` e `GET /items?status=excluded` (Stock-Count 06 e 05); o admin recebe os campos de valor, o estoquista não (Stock-Count 06, Revisão 1). Esta tela é do admin, mas os componentes **não pressupõem** os campos de valor: a Stock-Count 12 os reaproveita para o estoquista.
- O aviso de vendas lê `GET /sales/status` (Sales 09: `posted_until`, `days_behind`, `overdue`, `rhythm`), a leitura que o estoque já faz com **schema próprio** (`features/inventory/composables/useSalesStatus.ts`, "o estoque lê GET /sales/status pela chave `['sales','status']`"; `docs/sales/SUMMARY.md`); o cozinheiro e o aparelho não a chamam. Aqui é a mesma leitura, com o schema da feature.
- Componentes: `BaseTable` com `rowExpanded` e o espaço `expanded` (UI 16), `BaseDrawer` `variant="panel"`, `BaseDialog`, `BaseDropdownMenu`, `BaseStatCard` (`caption`), `BaseSelect`, `BaseCheckbox`, `BaseAlert`, `BaseBadge`, `BaseFilterBar`, `BaseTableFooter`, `BaseTextarea` (`counter`), `BaseTooltip`, `BaseEmptyState`, `BaseSkeleton`. Tudo existe.
- As rotas de Vendas e de Movimentações têm nomes estáveis, escritos como texto pelas outras features: `vendas-novo` (`features/sales/constants.ts`) e `movimentacoes` (`features/movements/route.ts:7`); o filtro de Movimentações aceita `?busca=` (`features/movements/schemas/filters.schema.ts:11`).

## 5. Rota e navegação

| Caminho | Nome | `meta.title` | Acesso |
|---------|------|--------------|--------|
| `execucoes/:executionId/conferencia` | `contagem-conferencia` | "Conferência" | só admin (`requireAdmin`) |

A view só atende `awaiting_validation`: em `in_progress` e `draft` redireciona ao progresso; em `completed` ao resultado; em `cancelled` ao progresso (que mostra o aviso). O estoquista que abre a URL cai na Visão Geral. Validar com sucesso leva a `contagem-resultado` (Stock-Count 12).

## 6. Contrato consumido

`GET /stock-count/executions/{id}`, `GET /executions/{id}/result`, `GET /executions/{id}/result/summary`, `GET /executions/{id}/items?status=excluded`, `GET /executions/{id}/items/{item_id}/lots`, `GET /executions/{id}/items/{item_id}/rounds`, `POST /executions/{id}/items/{item_id}/exclude`, `POST /executions/{id}/items/{item_id}/recount`, `POST /executions/{id}/validate`, `POST /executions/{id}/cancel`, `GET /stock-count/responsibles`; `GET /sales/status`.

| Código | Onde | Mensagem na tela |
|--------|------|------------------|
| `RESULT_NOT_AVAILABLE` (409) | abrir | O estado "Resultado ainda não disponível" do frame 25 |
| `MOVED_ITEMS_NOT_ACKNOWLEDGED` (409) | validar | "Há itens com movimento durante a contagem. Aceite-os ou peça recontagem." no diálogo; a tela marca os itens que a API listou |
| `ITEMS_PENDING` (422) | validar | "Há itens sem medição. Conte todos ou peça ao administrador para excluir." |
| `ALL_ITEMS_EXCLUDED` (422) | validar | "Todos os itens foram excluídos. Cancele a contagem; ela não pode ser validada." |
| `CAUSE_ITEM_INVALID` (422) | validar | "Não foi possível validar agora. Tente novamente." e a tela recarrega o resultado |
| `ITEM_VERSION_CONFLICT` (409) | excluir, recontar | "Este item foi alterado. Recarregamos o resultado; confira e tente de novo." |
| `RECOUNT_NOT_ALLOWED` (409) | recontar | "Este item não pode ser recontado agora." |
| `RECOUNT_RESPONSIBLE_INVALID` (422) | recontar | "Escolha um administrador ou estoquista ativo." |
| `EXECUTION_STATUS_INVALID` (409) | qualquer | A tela recarrega a contagem e leva ao destino da nova situação (§5) |
| `ALREADY_CORRECTED` (409) | validar | "Esta contagem já foi corrigida por {código}." (o código vem de `corrected_by`) |
| `EXECUTION_NOT_FOUND` (404) | abrir | "Contagem não encontrada" |
| Rede ou 5xx | qualquer | "Não foi possível validar agora. Tente novamente." no diálogo ou o estado de erro do frame 25 |

## 7. Schemas e tipos

`ResultItemOut`, `ResultItemReadOut`, `ResultSummaryOut`, `ResultSummaryReadOut`, `RoundOut`, `EventOut` e `LotListOut` (Stock-Count 06 §5, Revisão 1; Inventory 17 para o lote); `ItemOut` (Stock-Count 05) para os excluídos. Os campos de valor (`estimated_value`, `cost_missing`, `shortage_value`, `surplus_value`, `net_value`, `items_without_cost`) são **opcionais** nos schemas zod (ausentes para o estoquista), e `types.ts` os marca `?`. Formulários: excluir (`version`, `reason` 10 a 500), recontagem (`version`, `reason` 10 a 500, `responsibleId` opcional) e validar (`accepted_moved_item_ids`, `causes`). `CauseCode`: `breakage` · `waste` · `unlogged_consumption` · `unlogged_entry` · `count_error` · `unidentified`.

## 8. Dados

`service.ts` ganha `getResult(id, query)`, `getResultSummary(id)`, `listExcludedItems(id)`, `getItemLots(id, itemId)`, `getItemRounds(id, itemId)`, `excludeItem(id, itemId, body)`, `requestRecount(id, itemId, body)`, `validateExecution(id, body)` e `getSalesStatus()`. Filtros do resultado na URL: `?busca=&grupo=<id do grupo congelado>&divergencia=todas|faltas|sobras|sem-divergencia|movimentados|sem-custo&pagina=` (20 por página; valor desconhecido cai no padrão; `sem-custo` só para o admin). Chaves `stockCountKeys.result(id, query)`, `.resultSummary(id)`, `.excluded(id)`, `.lots(id, itemId)`, `.rounds(id, itemId)`, `.salesStatus`. Excluir, recontar e validar invalidam `['stock-count']`; o aviso de vendas tem `staleTime` de 5 minutos.

## 9. Componentes

1. **`ReviewView.vue`:** cabeçalho (título, selo, "Validar contagem", `ExecutionHeaderCard` da Stock-Count 10), `SalesStatusNotice`, `MovedItemsNotice`, `ResultSummaryCards`, `ResultFilters`, `ResultTable`, `ExcludedItemsBlock`, o rodapé (`BaseTableFooter`) e o texto "{R} de {M} itens movimentados revisados. Revise o outro para poder validar." enquanto faltar decidir.
2. **`ResultSummaryCards.vue`:** quatro `BaseStatCard`: Acuracidade (`accuracy` com 0 casa: "86%", legenda "{N} de {M} itens sem divergência"), Faltas (`shortage_value` em vermelho com "−", legenda "{shortage_count} itens"), Sobras (`surplus_value` em verde com "+", "{surplus_count} itens"), Líquido (`net_value` com cor e sinal, legenda "{items_without_cost} item sem custo fica fora" quando houver). Sem os campos de valor (estoquista), os cartões de valor não são desenhados (Stock-Count 12).
3. **`SalesStatusNotice.vue`:** `BaseAlert` âmbar. Aparece quando `GET /sales/status` traz `posted_until` nulo, ou **anterior ao dia anterior ao início da contagem** (no fuso local: contagem iniciada em 24/11 avisa se as vendas vão só até 22/11 ou antes; até 23/11 não avisa, D5). "As vendas estão lançadas só até {dd/mm}" (ou "Nenhuma venda foi lançada ainda") e o botão "Lançar vendas" para `vendas-novo` (só para o admin e se a rota existir). Falha de leitura: o aviso some em silêncio (não bloqueia a conferência).
4. **`ResultTable.vue`:** `BaseTable` com `rowExpanded`: itens `semi_prepared` ganham a linha expansível `ItemLotsRow` (lotes lidos sob demanda de `GET .../lots`, "só leitura, sem comparação com o físico"). Colunas e textos do §3; `SignedValue` desenha a diferença e os valores: **vermelho com "−" para faltas, verde com "+" para sobras, sem seta**, "igual" e "R$ 0,00" para zero (um valor vermelho sem sinal pode ser lido como "diminuiu"); a diferença no selo ao lado do nome ("−7 un"); o percentual com 2 casas ("−14,58%"); `percent` nulo mostra "—"; `cost_missing` mostra "sem custo" no lugar do valor. `CauseSelect` (só admin, só em item com diferença diferente de zero): as seis causas; **sem escolha mostra "Não identificada"** e, ao validar, o item vai com `unidentified` (D4). `ItemAlerts`: "Movimentado" (`moved_during_count`), "Movimento aceito" (aceito na tela), "Sem custo". Menu de três pontos (`ResultItemMenu`): "Pedir recontagem", "Ver rodadas anteriores" (só com `recount_count > 0`) e "Excluir item".
5. **Estado da tela (`useReviewState`):** guarda **em memória** os itens movimentados aceitos e as causas escolhidas, por execução; vão no corpo do `POST /validate` (`accepted_moved_item_ids`, `causes` só de itens com divergência). "Aceitar" e "Desfazer" só mudam a tela até validar (achado 6.9). Pedir recontagem de um item o tira do estado (a nova rodada recomeça). Recarregar a página zera os aceites e as causas (o aviso do `sales` sobre rascunho em memória vale aqui).
6. **`MovedItemsNotice.vue` e `MovedItemsDrawer.vue`:** o aviso soma os itens com `moved_during_count` e diz quantos faltam decidir; "Ver movimentações" leva a `movimentacoes`; "Revisar itens" abre a gaveta (`BaseDrawer` panel) com um cartão por item: esperado no início (`expected`), contado (`physical`), o link "Ver movimentações deste insumo" (`movimentacoes?busca={nome do insumo}`), "Aceitar movimento" (vira "Movimento aceito" · "Desfazer") e "Pedir recontagem" (abre o `RecountDialog`). A gaveta mostra a hora do início e a do envio (`started_at` e `submitted_at`). "Aceitar não muda o saldo nem o resultado.".
7. **Diálogos:** `ExcludeItemDialog` (justificativa 10 a 500 com contador; sucesso: "Item excluído." e recarrega); `RecountDialog` (motivo, "Responsável pela recontagem" com o responsável atual marcado "(atual)" e os de `GET /responsibles`; sem trocar, não envia `responsible_id`; sucesso: "Recontagem pedida. A contagem voltou para {responsável}." e a tela leva ao progresso, porque a execução voltou a `in_progress`); `ValidateDialog` (o resumo do frame; "Validar contagem" com `loading`; sucesso leva ao resultado com "Contagem validada."; os erros do §6 aparecem no próprio diálogo, com "Tentar novamente"); `RoundsDrawer` (`BaseDrawer` panel, "Rodadas de {insumo}": uma seção por rodada, da mais nova à mais antiga, com o número, "Contagem inicial" ou "Recontagem pedida por {nome}: "{motivo}"", a situação ("Em vigor" ou "Substituída"), o esperado da referência e as parcelas com o autor).
8. **"Validar contagem":** fica desabilitado enquanto houver item movimentado sem decisão, `all excluded`, execução com pendência ou uma requisição em andamento; o texto de apoio explica o motivo (o do rodapé do frame).
9. **Responsivo:** o resumo em 2×2 (tablet e celular); a tabela esconde "Esperado" e "Valor est." no tablet e o detalhe do item abre numa gaveta; no celular cada item é um cartão com a diferença em destaque e os filtros ficam num painel; "Validar contagem" fixo no rodapé.

## 10. Ações e erros

Excluir, recontar e validar mostram a confirmação no próprio diálogo; falha de rede mantém o diálogo aberto e preenchido com "Tentar novamente". Depois de uma recontagem, a execução volta ao responsável e a tela leva ao progresso; depois de validar, ao resultado. `404` e `RESULT_NOT_AVAILABLE` mostram os estados do frame 25.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Aceitar movimento é estado de tela até validar e vai no `POST /validate` | Achado 6.9 e Stock-Count 06 D3: o aceite explícito é do corpo da validação; "Desfazer" não precisa de endpoint |
| D2 | A tela só atende `awaiting_validation`; as outras situações redirecionam | A conferência não tem sentido depois de validada (imutável) nem antes do envio (decisão 8) |
| D3 | Os componentes de resultado não pressupõem os campos de valor | A Stock-Count 12 os reaproveita para o estoquista, que não os recebe (Stock-Count 06 D9) |
| D4 | O item divergente sem causa escolhida é validado como `unidentified` | A tela mostra "Não identificada" por padrão; gravar o que se vê evita divergência entre tela e dado |
| D5 | O aviso de vendas considera "atrasado" quando `posted_until` é anterior ao dia anterior ao início da contagem | A venda do dia anterior costuma ser lançada no dia seguinte; avisar por um dia de atraso seria ruído. Confirmada pelo usuário em 2026-11-25 (o desenho só mostra o caso de dois dias) |
| D6 | O link "Ver movimentações deste insumo" usa `?busca=` com o nome | A única chave de filtro de Movimentações por insumo é a busca por texto; não há filtro por id |
| D7 | `RoundsDrawer` é uma gaveta nova, sem frame | "Ver rodadas anteriores" existe no menu e a API entrega as rodadas (Stock-Count 06); a gaveta é o desenho mínimo. Aprovada pelo usuário em 2026-11-25 |
| D8 | Rodapé "de 14 itens" (só os contados) | O excluído tem bloco próprio (Stock-Count 06 D11); somar 15 contradiria o resumo |

## 12. Ajustes em outras specs e regras

- **Stock-Count 10:** o banner de "Enviada" ganha o botão "Conferir contagem" (admin) para `contagem-conferencia`; o estoquista vê o botão "Ver resultado" (para a 12).
- **Stock-Count 12:** reaproveita `ResultSummaryCards`, `ResultTable`, `ResultFilters`, `SignedValue`, `ItemLotsRow`, `ExcludedItemsBlock` e `SalesStatusNotice`.
- `docs/stock-count/figma/LINKS.md`: correção do frame 16 (`1112:2`) ao concluir a Stock-Count 10.
- `AGENT.md` §1, `CODEMAP.md` e README de código: ao concluir a série. **Testes existentes:** nenhum quebra.

## 13. Critérios de aceite

- [x] O admin vê a diferença de cada item com cor e sinal, o resumo, as causas e os lotes só de leitura; o estoquista não abre a tela.
- [x] Itens movimentados são revisados na gaveta (aceitar ou pedir recontagem); "Validar contagem" só habilita quando todos têm decisão.
- [x] Excluir item e pedir recontagem pedem motivo; recontagem pode trocar o responsável; validar mostra o resumo e leva ao resultado.
- [x] O aviso de vendas atrasadas aparece com o link para lançar vendas; falha na leitura não bloqueia.
- [x] Os estados do frame 25 (carregando, antes do envio, sem divergência, tudo excluído, bloqueios e erros) existem.
- [x] `vue-tsc`, lint e `npm run test` inteiros verdes; `axe` sem violações; verificação visual (skill `design`) em 1440, 768 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `schemas/result.schema.test.ts` | Respostas de admin e de estoquista | Passam; os campos de valor opcionais |
| 02 | `utils.test.ts` | `formatSigned` para −7, +3 e 0 (quantidade, percentual e dinheiro) | "−7 un", "+3 un", "igual"; "−14,58%"; "−R$ 87,50", "+R$ 38,00", "R$ 0,00" |
| 03 | `utils.test.ts` | `adjustmentTone` | Falta vermelho, sobra verde, zero neutro |
| 04 | `utils.test.ts` | `salesNoticeNeeded(posted_until, startedAt)` | Nulo avisa; 22/11 com início em 24/11 avisa; 23/11 não |
| 05 | `schemas/review-actions.schema.test.ts` | Justificativa de 9 e 501 caracteres | Recusadas; 10 e 500 aceitas |
| 06 | `service.test.ts` | `getResult`, `excludeItem`, `requestRecount`, `validateExecution` | Rotas, filtros e corpos certos |
| 07 | `composables/useReviewState.test.ts` | Aceitar, desfazer, pedir recontagem | O conjunto de aceites e a remoção do item recontado |
| 08 | `composables/useReviewState.test.ts` | Corpo da validação | `accepted_moved_item_ids` dos aceites e `causes` só dos itens com divergência, `unidentified` quando sem escolha |
| 09 | `components/SignedValue.test.ts` | Falta, sobra, zero, sem custo | Cor, sinal e texto certos, sem seta |
| 10 | `components/ResultSummaryCards.test.ts` | Admin; sem campos de valor | Quatro cartões; só a acuracidade e as contagens |
| 11 | `components/ResultTable.test.ts` | Linhas do frame | Nome, selo, grupo e percentual, esperado, físico, valor, causa e alertas |
| 12 | `components/ResultTable.test.ts` | Semi-preparado expandido | Lotes lidos sob demanda, "só leitura, sem comparação com o físico" |
| 13 | `components/ResultTable.test.ts` | Item sem custo e item com esperado zero | "sem custo"; "—" no percentual |
| 14 | `components/CauseSelect.test.ts` | Escolher "Quebra"; sem escolha; item sem divergência | Emite `breakage`; mostra "Não identificada"; não aparece |
| 15 | `components/ItemAlerts.test.ts` | Movimentado, aceito, sem custo | Os três selos |
| 16 | `components/ResultItemMenu.test.ts` | Item recontado; não recontado | "Ver rodadas anteriores" só no primeiro |
| 17 | `components/SalesStatusNotice.test.ts` | Atrasado; sem lançamento; em dia; falha | O texto certo; nenhum aviso; some em silêncio |
| 18 | `components/MovedItemsNotice.test.ts` | 2 itens, 1 decidido | "Falta decidir 1 de 2." |
| 19 | `components/MovedItemsDrawer.test.ts` | Aceitar, desfazer, pedir recontagem | O estado muda; o diálogo abre; o link vai a Movimentações com `busca` |
| 20 | `components/ExcludeItemDialog.test.ts` | Motivo curto e válido | "Excluir item" desabilitado e habilitado; envia `version` e `reason` |
| 21 | `components/RecountDialog.test.ts` | Sem trocar o responsável; trocando | Sem `responsible_id`; com ele; texto "(atual)" |
| 22 | `components/ValidateDialog.test.ts` | O resumo | Acuracidade, líquido e "Movimentados aceitos 2 de 2" |
| 23 | `components/RoundsDrawer.test.ts` | Duas rodadas | Da mais nova à mais antiga; "Em vigor" e "Substituída"; o motivo do pedido |
| 24 | `composables/useExcludeItem.test.ts` | Sucesso; `ITEM_VERSION_CONFLICT` | "Item excluído." e recarga; a mensagem |
| 25 | `composables/useRequestRecount.test.ts` | Sucesso; `RECOUNT_NOT_ALLOWED`; `RECOUNT_RESPONSIBLE_INVALID` | Vai ao progresso; as mensagens |
| 26 | `composables/useValidateExecution.test.ts` | Sucesso | Vai ao resultado; "Contagem validada." |
| 27 | `composables/useValidateExecution.test.ts` | `MOVED_ITEMS_NOT_ACKNOWLEDGED`, `ITEMS_PENDING`, `ALREADY_CORRECTED`, rede | Cada mensagem do §6 no diálogo, com "Tentar novamente" |
| 28 | `views/ReviewView.test.ts` | Montar com `awaiting_validation` | Cabeçalho, avisos, cartões, tabela e excluídos |
| 29 | `views/ReviewView.test.ts` | Itens movimentados sem decisão | "Validar contagem" desabilitado e o texto do rodapé |
| 30 | `views/ReviewView.test.ts` | Todos decididos | Habilita; abre o diálogo de validar |
| 31 | `views/ReviewView.test.ts` | Situações `in_progress`, `completed`, `cancelled` | Redireciona ao progresso, ao resultado, ao progresso |
| 32 | `views/ReviewView.test.ts` | Estoquista | A rota redireciona à Visão Geral |
| 33 | `views/ReviewView.test.ts` | `RESULT_NOT_AVAILABLE`; sem divergência; filtro vazio; tudo excluído; erro; 404 | Os textos do frame 25 |
| 34 | `views/ReviewView.test.ts` | Filtros e busca | Chamadas com `search`, `group_id`, `divergence`; URL atualizada; página 1 |
| 35 | `views/ReviewView.test.ts` | Pedir recontagem de um item | O diálogo, o envio e o redirecionamento ao progresso |
| 36 | `views/ReviewView.test.ts` | Excluir item | O item sai da tabela e entra no bloco "Itens excluídos"; os totais recarregam |
| 37 | `views/ReviewView.test.ts` | Validar com uma causa escolhida e outra sem | `causes` com `breakage` e `unidentified` |
| 38 | `views/ReviewView.test.ts` | Contagem cega | O esperado e o valor aparecem ao admin (ele os recebe); nenhuma chamada além das do §6 |
| 39 | `views/ReviewView.test.ts` | Sem a rota de Vendas | O aviso de vendas sem botão e sem erro |
| 40 | `route.test.ts` | Meta e `requireAdmin` | Nome, título e acesso |
| 41 | `components/ResultFilters.test.ts` | Opções de divergência | "Sem custo" só para o admin |
| 42 | `components/ExcludedItemsBlock.test.ts` | Um excluído | Texto do frame com o autor e o motivo |
| 43 | `views/ReviewView.test.ts` | Resumo com 14 contados, 1 excluído | Rodapé "de 14 itens" |
| 44 | stories | "Conferência", "Itens movimentados", "Gaveta", "Diálogos", "Estados" | `axe` sem violações |
| 45 | `components/ResultTable.test.ts` | Tablet (sem "Esperado" e "Valor est.") | As colunas somem e o detalhe abre numa gaveta |
| 46 | `components/ResultTable.test.ts` | Valor vermelho sem sinal não existe | Todo valor negativo vem com "−" |

> **Revisão 1 (2026-11-26), na implementação:**
> - **Contrato real:** `ResultItemOut` não traz `version`, e excluir e recontar a exigem: os composables leem o item (`GET /items/{item_id}`) logo antes de enviar. O backend grava causa nula para o item que não vier em `causes`; para cumprir a D4, a tela lê, ao validar, todos os itens de falta e de sobra (páginas de 100) e manda cada um com a causa escolhida ou `unidentified`. Os itens movimentados também são lidos inteiros (`divergence=moved`), para o aviso, a gaveta e o bloqueio do "Validar contagem". O aviso de vendas usa a chave própria `['stock-count', 'sales-status']` (o estoque lê a mesma rota com outro schema).
> - **Arquivos:** os casos 09, 10, 14 a 18, 39, 41 e 42 estão em `components/ResultParts.test.ts`; 19 a 23 em `components/ReviewDialogs.test.ts`; 24 a 27 em `composables/useReviewActions.test.ts`. `useResult.ts` também tem `useResultFilters` e `useResultItems`. O `ExecutionHeaderCard` ganhou `sent` ("Enviada" e "Resultado só depois do envio", frame 21).
> - **Textos decididos aqui (sem frame):** "Ver lotes" e "Ocultar lotes" (o frame mostra a linha aberta); "Nenhum lote com saldo." e "Não foi possível carregar os lotes."; "Todos os itens movimentados foram revisados."; "Nenhum item contado"; o singular do rodapé ("0 de 1 item movimentado revisado. Revise-o para poder validar."); os cartões sem valor (estoquista, para a Stock-Count 12) mostram as quantidades de faltas e sobras.
> - **Aparência, padrões do sistema sobre o frame:** a causa é um `BaseSelect` de 176 px; no tablet a tabela esconde "Esperado" e "Valor est.", mas o detalhe do item não abre numa gaveta; no celular a tabela rola de lado (os cartões por item e o painel de filtros não foram feitos) e "Validar contagem" fica fixo no rodapé. "Ver movimentações" e "Lançar vendas" só aparecem quando as rotas existem.
> - **Fora da lista:** `composables/useExecutionActions.ts` (a última falha e o texto de rede de cada ação); `service.ts` (`toResultParams`, `listAllResultItems`); `schemas/filters.schema.ts` (filtros do resultado na URL); `constants.ts` (causas, divergências, chaves, nomes de rota de Vendas e Movimentações); `components/ExecutionHeaderCard.vue`; `README.md` da feature.
> - **Verificação:** 47 testes novos (casos 01 a 46 e os de apoio), suíte inteira do frontend, `vue-tsc` e lint; axe sem violações nas 4 stories (Conferência, Gaveta, Diálogos, Tudo excluído); Storybook no Chromium a 960 px de conteúdo, 768 e 390, sem rolagem horizontal da página, comparado com `1123:2` e `1123:504` por `get_screenshot`.

> **Revisão 2 (2026-11-26), pedido do usuário na Stock-Count 12:** a tabela do resultado chama a primeira coluna de "Insumos / Grupo" e mostra só o nome e o grupo; o selo da diferença e o percentual saíram dessa coluna, porque repetiam a coluna "Diferença" (que mantém o valor e o percentual).


> **Revisão 3 (2026-11-26), verificação ponta a ponta (V7):** depois de "Pedir recontagem" (e de "Cancelar contagem") na conferência, a invalidação de `['stock-count']` relia `/result`, `/result/summary` e os movimentados enquanto a execução ainda constava como `awaiting_validation` no cache: três `409 RESULT_NOT_AVAILABLE` no console antes de a tela ir ao progresso. O `ReviewView` passa a desligar as consultas do resultado (`reading`) enquanto uma ação que tira a contagem da conferência está em curso ou concluída; a tela (`reviewing`) não muda, e as consultas voltam se a ação falhar. Testes: `views/ReviewView.test.ts` ("does not read the result again once the recount...", "...once the count is cancelled" e "keeps the review and the recount dialog with the error when the recount fails").

> **Revisão 4 (2026-11-26), verificação ponta a ponta (V7):** a gaveta "Ver rodadas anteriores" mostrava a unidade crua da parcela ("12 l"), diferente do resto da tela ("12 L"). O `RoundsDrawer` passa a usar `UNIT_LABELS`. Teste: `components/ReviewDialogs.test.ts` ("shows each part with the unit label of the screen").

> **Revisão 5 (2026-11-26), correções do usuário ([Stock-Count 14](./SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md), itens 1, 2 e 4):** a conferência mostra a trilha "Histórico da contagem" depois dos excluídos; a faixa de lotes do semi-preparado não traz lotes esgotados (backend); a acuracidade do cartão e do diálogo "Validar contagem" tem a cor da faixa, com o nome dela para leitor de tela.

> **Revisão 6 (2026-12-04), [Stock-Count 19](./SPEC-19-FRONT-LABELS-PENDINGS-STOCK-COUNT.md):** sai o aceite dos itens movimentados (`MovedItemsNotice`, `MovedItemsDrawer`, rodapé "{n} de {m} itens movimentados revisados" e `accepted_moved_item_ids`), trocado pelas pendências e avisos de `GET /pendings`. A conferência tem os cartões do F01b, as faixas de pendências e avisos e o rodapé da tabela; "Validar contagem" vira "Validar e baixar", com a caixa das compras e o corpo `{ purchases_attested, causes, accepted_surpluses, found_labels }`. A causa tem só quatro opções (sem "Entrada não lançada" e "Erro de contagem"; as antigas são lidas como "Não identificada"). A coluna "Alertas" mostra os selos das pendências e do `surplus_status`, sem "Movimentado".

> **Revisão 7 (2026-12-04), [verificação de 2026-12-04](../../../docs/stock-count/archive/VERIFICACAO-CONTAGEM-E-ETIQUETA.md), F2:** a Conferência não mostra mais o aviso de vendas (`SalesStatusNotice`, UI-14) nem lê `/sales/status`. Pela decisão 118 da série da contagem e da etiqueta, as vendas são só análise; o aviso "Lance as vendas antes de ajustar o estoque" levava o admin a lançar vendas antes de validar. O F01b não tem o aviso.

> **Revisão 8 (2026-12-04) — verificação ponta a ponta, F10 e F11:** sem composição gravada, o cartão "Composição" diz "Definida na validação" enquanto a contagem aguarda a validação (antes: "—"). No diálogo de validar, o cartão do corte mostra o dia da semana e a data, e a hora vem depois, sem quebrar ("· 15:34").

> **Revisão 9 (2026-12-07), revisão de frontend da série ADR-003 (decisões 168 a 178; A3 do acordo):** (1) **Rótulo:** a coluna "Esperado" da Conferência vira **"Estoque atual"**. No Figma, os 11 textos "ESPERADO" e "ESPERADO NO MARCO" da Rodada 2 · F (seção `1528:3480`) foram trocados para "ESTOQUE ATUAL" e "ESTOQUE ATUAL NO MARCO" em 2026-12-07; a Rodada 5 já usa essa grafia. (2) **Validação (decisão 172):** o corpo de `POST .../validate` ganha `discards`, `read_reversals` e `password`, além de `purchases_attested`, `causes`, `accepted_surpluses` e `found_labels` (Revisão 6). O backend já aceita os três campos (`62fac45` e `3c18829`), então o contrato deixa de estar pendente. (3) **Decisão 175:** sem custo médio, a "Entrada na sobra" fica desabilitada, na [Stock-Count 19](./SPEC-19-FRONT-LABELS-PENDINGS-STOCK-COUNT.md); a validação não falha por falta de custo (decisão 175, backend). (4) As demais decisões não mudam a implementação desta spec.

> **Revisão 10 (2026-12-21), [Stock-Count 58](./SPEC-58-FRONT-REVIEW-CARD-RECOUNT-HISTORY-STOCK-COUNT.md):** a recontagem reabre o cartão de cada item. O diálogo ganha a coluna "Cartão" e a opção "Manter o responsável de cada cartão" (o padrão); escolher alguém reatribui os cartões dos itens, e o cozinheiro entra na lista. Sem cartões (contagem antiga), vale a regra de antes: trocar o responsável reatribui a contagem inteira. A conferência ganha o bloco "Cartões" e o filtro por cartão no lugar do filtro por grupo.
