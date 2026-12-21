# Stock-Count — Histórico de alterações

> Entradas anteriores a 2026-12-10: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-21 — Stock-Count 54: Visão Geral sem rotinas, nome da contagem nas telas (frontend)
**Módulos afetados:** stock-count (frontend)
### Alterado
- A Visão Geral vira só a lista de contagens: três cartões ("Em andamento", "Aguardando validação", "Concluídas no mês"), sem abas, com "CMV por período" (admin) e "Nova contagem" (admin e estoquista, agora o botão principal). A URL perde `aba`, `grupo` e `frequencia`; um link antigo com `aba=` abre a lista.
- Cada contagem aparece pelo `display_name` (o nome; o código nas antigas) em todas as telas; a contagem antiga sem nome ganha a linha "Rotina X", "Contagem avulsa" ou "Contagem corretiva" na lista. A busca diz "nome, código ou insumo".
- `/responsibles` com cozinheiro passa no schema; `useResponsibles` filtra o cozinheiro por padrão (`withCooks` para os cartões). `RESPONSIBLE_ROLE_LABELS` (com "Cozinheiro") vira o rótulo único dos papéis nos seletores.
### Removido
- As telas, componentes, composables, schemas e o store de rotinas, agenda e grupos de contagem (e seus testes e stories); as seis rotas de rotina e de grupos caem na "Página não encontrada". O serviço `routines` vira `executions`.
### Corrigido
- —

## 2026-12-21 — Stock-Count 53: rotinas arquivadas e fora da API; grupos de contagem sem rotas (backend)
**Módulos afetados:** stock-count (backend)
### Alterado
- Migração de dados `5e8a1d4b7c93`: arquiva todas as rotinas (`archived_at`); nada é apagado e o `downgrade` não faz nada.
- `GET /stock-count/overview` perde `scheduled_today` e `overdue`; `GET /stock-count/responsibles` passa a listar também os cozinheiros ativos (`role: "cook"`). O router vira `overview.py` (Visão Geral, CMV e responsáveis).
### Removido
- As rotas de rotina (`/routines`, `/routines/{id}`, status e prévia), a agenda (`/schedule`) e os grupos de contagem (`/groups`): respondem `404`.
- O código sem uso: serviços, schemas e repositórios de rotina, agenda, recorrência, ocorrências e grupos de contagem, e as fábricas de erro e constantes que só eles usavam. Os models e as tabelas ficam, como histórico das contagens antigas.
### Corrigido
- —

## 2026-12-21 — Stock-Count 52: abertura por grupo de insumo, com responsável em cada cartão (backend)
**Módulos afetados:** stock-count (backend)
### Adicionado
- Escopo `item_groups` em `POST /stock-count/executions` e na prévia (`item_group_ids`, até 20 grupos de insumo): traz os insumos contáveis (ativos e inativos com saldo) dos grupos escolhidos, contem ou não no CMV; grupo sem insumo contável não gera cartão.
- `cards` no corpo de abertura (`item_group_id` + `responsible_id`): o responsável de cada cartão, com o da contagem como padrão. Erros `CARD_RESPONSIBLE_INVALID` (`field = "cards"`) e `SELECTION_INVALID` para cartão repetido ou que não existe; o estoquista só indica a si mesmo (`403 EXECUTION_ACTION_FORBIDDEN`). A prévia mostra o `responsible` padrão de cada grupo.
- Migração `3c9d2e51a7b4`: o CHECK do escopo da execução aceita `item_groups`.
### Alterado
- Todo escopo (`all`, `item_groups`, `items`) divide a contagem em cartões pelos grupos de insumo, por nome; as contagens corretiva e tardia nascem assim também, com o responsável da contagem.
### Removido
- Os escopos `categories` e `groups` (grupos de contagem) ao abrir: respondem `422 VALIDATION_ERROR`. As contagens antigas seguem legíveis.
- As rotas `POST /routines/{id}/occurrences` e `/occurrences/cancel` (`404`); rotinas e agenda saem na Stock-Count 53.
### Corrigido
- —

## 2026-12-21 — Stock-Count 51: finalização pelo admin, corte na finalização, recontagem e reatribuição por cartão (backend)
**Módulos afetados:** stock-count (backend)
### Adicionado
- `POST /stock-count/executions/{id}/cards/{card_id}/assign` (só admin): reatribui um cartão não enviado a admin, estoquista ou cozinheiro (inclusive o admin assumindo); evento `assigned` com `card`. Erros `CARD_ALREADY_SUBMITTED` e `CARD_RESPONSIBLE_INVALID`.
- Erro `COUNT_NOT_ALL_CARDS_SENT` (409) na finalização, com o nome de cada cartão pendente.
### Alterado
- `POST /stock-count/executions/{id}/submit` passa a ser a finalização: só o admin, com todos os cartões enviados; o corte (`cut_at`) é gravado na primeira finalização (antes, no primeiro envio). O evento `submitted` da finalização traz `cards` nos detalhes.
- A recontagem reabre o cartão do item e, com `responsible_id`, reatribui só esse cartão (o responsável da execução muda apenas para item sem cartão; o cozinheiro pode receber o cartão).
- `assign` da execução volta a trocar só o responsável da execução (os cartões deixam de segui-lo).
- Cancelar a contagem é só do admin (o estoquista responsável deixa de cancelar).
### Removido
- O aviso `recounted_after_cut` (decisão 119): com o corte na finalização, o livro já leva a medição da recontagem ao corte.
### Corrigido
- —

## 2026-12-21 — Stock-Count 50: cozinheiro no módulo, acesso por cartão e envio do cartão (backend)
**Módulos afetados:** stock-count (backend)
### Adicionado
- O cozinheiro entra nas rotas de contagem: lista só as contagens em andamento ou aguardando validação em que tem cartão e vê só os próprios cartões (`CookExecutionListOut`, `CookExecutionOut` e `CookItemOut`: sem esperado, saldo, outras contagens, responsável da contagem nem cartão alheio).
- `POST /stock-count/executions/{execution_id}/cards/{card_id}/submit`: fecha as rodadas dos itens do cartão, grava o envio no cartão e um evento `submitted` com `card`; a contagem continua em andamento. Reenvio é idempotente; admin envia qualquer cartão.
- Erros `CARD_NOT_FOUND` (404) e `CARD_NOT_YOURS` (403).
### Alterado
- Medir, ler e desfazer etiqueta exige ser o responsável do **cartão do item** (admin e estoquista incluídos); item sem cartão segue o responsável da execução. O cozinheiro nunca digita código de etiqueta.
- Contagem sem cartão do cozinheiro, ou fora de em andamento e aguardando validação, responde `404 EXECUTION_NOT_FOUND` a ele (antes: `403 FORBIDDEN_ROLE`).
### Corrigido
- —

## 2026-12-21 — Stock-Count 49: nome da contagem, responsável por cartão e rotina arquivada (dados)
**Módulos afetados:** stock-count (backend + migração `7b8f707fa0d9`)
### Adicionado
- `name` (1 a 80 caracteres, sem unicidade) obrigatório em `POST /stock-count/executions`, `/corrections` e `/late-counts`; erro de nome é `VALIDATION_ERROR` com `field = "name"`.
- `name` e `display_name` (o nome, senão `CT-NNNN`) na lista e no detalhe da execução; a busca da lista também procura no nome.
- Cada cartão (grupo congelado) tem `responsible`, `submitted_at` e `submitted_by_name`. O cartão nasce com o responsável da execução; a migração preenche os cartões das contagens abertas.
- `archived_at` na rotina (só a coluna; o uso é da Stock-Count 53).
### Alterado
- Reatribuir a execução (rota `assign` e recontagem com outro responsável) leva junto os cartões ainda não enviados, até a Stock-Count 51.
- O frontend atual não envia `name`: a criação de contagem pela tela fica indisponível até a Stock-Count 55 (série numa branch só, PR único no fim).
### Corrigido
- —

## 2026-12-20 — Nomenclatura: "embalagem" passa a se chamar "fardo"
Troca de terminologia nos textos, nas mensagens da API, nos testes, nas specs e nos docs deste módulo, sem mudança de comportamento. Detalhes no [Inventory](../inventory/CHANGELOG.md).

## 2026-12-19 — Barra de ações e próximo grupo na medição (Stock-Count 40 e 41)
**Módulos afetados:** stock-count (frontend)
### Adicionado
- Medição: "Próximo grupo" (primário, abre quando o grupo está todo contado ou excluído) e "Voltar ao progresso" (secundário) no fim de cada grupo; no último grupo só o voltar.
- Perguntar antes de trocar de grupo com medição não salva.
### Alterado
- Formulários de grupo e rotina, contagem avulsa, conferência e progressão usam a `BaseActionBar` (flutua também no desktop); a ação primária da progressão sai do cabeçalho.
- A seção "Categorias" da progressão e os textos "nesta categoria" da medição passam a "Grupos" e "neste grupo".

## 2026-12-18 — Stock-Count 39: leitura pública do consumo por ciclo validado (backend)
**Módulos afetados:** stock-count (backend). Sem rota, migração ou campo novo.
### Adicionado
- `get_item_consumption` e `ItemConsumption` no `public.py`, o primeiro contrato do módulo: consumo (sem entradas nem perdas), dias e ciclos por insumo, na janela dos últimos ciclos validados que somam `min_window_days`. Ciclo por insumo; contagem estornada não é corte; insumo contado uma vez, ou com janela de menos de 1 dia, fica de fora. Duas consultas, qualquer que seja o número de insumos. Lido pelo `purchasing` (Insumos importantes).
### Alterado
- `services/report.py` passa a usar `consumed_quantity` e `consumed_value` de `services/consumption.py`; o relatório não muda.
### Verificado
- 17 testes novos (casos 01 a 16, com o 11 em dois) e a suíte do backend (ver o resumo da sessão).

## 2026-12-14 — Stock-Count 38: contagem completa dividida pelos grupos de insumo (backend)
**Módulos afetados:** stock-count (backend + migração `da9b1aaa41cd`), inventory (leitura pública). Sem rota ou campo novo.
### Alterado
- A contagem completa (avulsa e da rotina "Todos os insumos") congela um grupo por grupo de insumo que conta no CMV e tem insumo contável, por nome: a tela mostra um cartão por grupo com o progresso, em vez do cartão único. Contagens já criadas ficam em lista única. A prévia da completa lista os grupos.
### Adicionado
- `stock_count_execution_groups.inventory_group_id` (sem FK; `group_id` passa a anulável; CHECK `one_source`). O downgrade apaga os grupos congelados das contagens completas (os insumos ficam).
- Inventory: `get_item_groups` e `ItemGroupRef` no `public.py`.

## 2026-12-14 — Stock-Count 37: contagem completa ou parcial (frontend)
**Módulos afetados:** stock-count (frontend). Sem mudança de API.
### Alterado
- Contagem avulsa: "O que contar" abre com os cartões **Completa** e **Parcial** (os da ficha técnica). A Completa mostra o aviso "Entram só os grupos que contam no CMV", com o total e o link "Ver grupos de insumo"; a Parcial traz as abas Insumos, Categorias e Grupos (volta à última aba usada). O resumo da completa diz "N insumos do CMV".
- Rotina: o controle "Todos os insumos" · "Grupos" vira os mesmos cartões; a Parcial segue por grupos de contagem.
- "Todos os insumos" vira "Completa" na tabela de rotinas, no cabeçalho da rotina e no da execução.
### Adicionado
- `COUNT_NO_CMV_GROUPS`: a prévia da avulsa mostra o aviso e desliga "Iniciar contagem" e "Salvar rascunho"; a criação e o início da ocorrência mostram a mensagem; a prévia da rotina com 0 mostra o aviso (a rotina ainda salva). Novo texto de `SELECTION_EMPTY` na completa.
- `CountKindCards` e `CompleteCountNotice`.

## 2026-12-13 — Stock-Count 36 (fechamento e CMV pela opção): fechamento e CMV pelos grupos que contam no CMV (backend)
**Módulos afetados:** stock-count (backend). Sem rota, campo ou erro novo; mudam valores de campos existentes.
### Alterado
- Uma contagem fecha o ciclo quando cobre os insumos dos grupos marcados (`covers_cmv`, antes `covers_all`); sem insumo CMV nada fecha. A prévia (`closing`) e o `kind` seguem a regra.
- O fechamento grava em `stock_count_closing_items` só os insumos da contagem que são CMV na validação; a completude (`complete`/`partial`, "faltam N") e `missing_at_closing` seguem o mesmo conjunto, lido uma vez por validação.
- O CMV de cada ciclo (`GET /cmv`, `/cmv/cycles/{id}`, relatório da contagem) soma só os insumos que o fechamento do fim exigiu; mudar a opção ou o grupo do insumo não muda ciclo fechado. Fechamentos antigos mantêm o CMV (exigiram todos os contáveis).
### Mantido
- Insumo fora do CMV contado num fechamento é medido e baixado do estoque normalmente; aparece no relatório da contagem, não no cartão do ciclo.

## 2026-12-13 — Stock-Count 35 (contagem completa pelos grupos CMV): contagem completa pelos grupos que contam no CMV (backend)
**Módulos afetados:** stock-count (backend). Sem rota ou campo novo.
### Alterado
- `scope="all"` e a rotina "Todos os insumos" (`all_items`) trazem só os insumos contáveis (ativos, e inativos com saldo) dos grupos do inventory que contam no CMV, em lista única, na ordem de categoria e nome. Com todos os grupos marcados (o padrão) nada muda.
- `composition.cmv_item_ids` para a Stock-Count 36 (da mesma série).
### Adicionado
- Erro `422 COUNT_NO_CMV_GROUPS` na prévia e na criação da avulsa e ao iniciar a ocorrência; a prévia da rotina com `all_items` mostra `unique_item_count=0`. A contagem aberta mantém a composição congelada.
- Numerada 35 e 36 (a 33 e a 34 são as specs do estoque do ciclo e dos anéis, do mesmo dia).

## 2026-12-13 — Stock-Count 34: cartão "CMV do ciclo" com os anéis (frontend)
**Módulos afetados:** stock-count (frontend)
### Alterado
- O cartão "CMV do ciclo" do relatório da contagem segue o G01i-1 novo (`2064:1373`): a equação saldo inicial + compras − saldo final = CMV total, o anel do estoque do ciclo (com as compras listradas) e o anel da composição do CMV. Todos os valores vêm da API (Stock-Count 33).
- `WeekCmvCascade` dá lugar a `CycleCmvCard` e `CmvRing`.
### Removido
- A cascata, a barra "Valor de estoque", a legenda Aumenta/Reduz, a linha-ponte "Soma dos insumos…" do "Consumo por insumo" e o `sumMoney`.
### Corrigido
- **Teste instável do frontend:** um caso de `ExecutionsTable.test.ts` falhava quando o arquivo rodava inteiro. O helper `menuOf` agora espera o menu fechado devolver o foco.

## 2026-12-13 — Stock-Count 33: estoque do ciclo e composição do CMV (backend)
**Módulos afetados:** stock-count (backend)
### Adicionado
- **API (aditivo):** o ciclo fechado (`CycleOut`) traz `stock_value` (saldo inicial + compras), `stock_cmv_percent` (CMV sobre o estoque do ciclo, uma casa, meia para cima; `null` sem estoque) e `composition` (`unexplained`, `production`, `adjustments`, `losses`, `others`, `surpluses`), com a soma, menos as sobras, igual ao `total`. Vale em `GET /stock-count/cmv`, no detalhe do ciclo e no `cycle` do relatório. Sem migração.

## 2026-12-13 — Spec do cartão "CMV do ciclo" com os anéis (docs)
**Módulos afetados:** nenhum código.
### Adicionado
- [Stock-Count 33](../../specs/stock-count/completed/SPEC-33-CYCLE-STOCK-COMPOSITION-STOCK-COUNT.md) (backend) e [Stock-Count 34](../../specs/stock-count/completed/SPEC-34-FRONT-CYCLE-CMV-RINGS-STOCK-COUNT.md) (tela), aprovadas pelo usuário em 2026-12-13. A tela troca a barra e a cascata do cartão "CMV do ciclo" por dois anéis: o do estoque do ciclo e o da composição do CMV (frame G01i-1 novo, `2064:1373`).
- Contrato aditivo aprovado pelo usuário: o ciclo ganha `stock_value`, `stock_cmv_percent` e `composition`, porque todos os dados do cartão vêm do backend (Q1-B). As respostas Q2 a Q5 ficaram com a opção A e estão na §13 da Stock-Count 34.
### Alterado
- [Links do Figma](./figma/LINKS-CONTAGEM-E-ETIQUETA.md): o G01i-1 `2064:1373` substitui o `1867:7980`, que saiu do arquivo. Os textos que o usuário trocou na conversa ficam registrados ("CMV total", "Compras" e "Estoque final").

## 2026-12-13 — Sem tag de módulo no cabeçalho (frontend)
**Módulos afetados:** stock-count (frontend)
### Alterado
- "Módulo de auditoria e estoque" sai do cabeçalho da Visão Geral da contagem.

## 2026-12-14 — Responsivo no celular: tabelas do CMV, medição, histórico e celular deitado (frontend)
**Módulos afetados:** stock-count (frontend)
Origem: varredura das telas em 390, 360 e 320 px e em paisagem (667 px) com o backend e os dados dos seeds. Nenhuma tela estourava a largura da página; os defeitos estavam em tabelas com rolagem lateral e em componentes apertados.
### Corrigido
- **Tabelas do CMV no celular (< 640 px):** `CycleItemsTable` (o ciclo, com o CMV fora da tela), `ReportConsumptionTable` ("% do CMV" cortado, valores em duas linhas) e `CyclesTable` ("Situação" cortada, período em cinco linhas) viram cartões, no padrão do módulo (`usePhone`, `BaseTable` com `stacked` e o slot `card`). Os `data-part` da tabela se mantêm nos cartões. O cartão do ciclo fecha com o "Total do ciclo".
- **Medição:** as três abas dividem a largura do celular (`block` e `wrap` do `BaseSegmentedControl`), em vez de rolar de lado e esconder "Contados". A linha de medição quebra em duas (quantidade, depois unidade e lixeira) onde não cabe em uma, e o campo "Quantidade" deixa de ficar com 96 px e o placeholder cortado.
- **Progresso:** o botão "Mostrar histórico" sai de ao lado do título (que quebrava em três linhas) e vai para baixo do cabeçalho do cartão.
- **Celular deitado (640 a 767 px):** a Visão Geral perdia as colunas finais, e o menu ⋮ da linha ficava fora da tela. Abaixo de 1024 px a "Composição" desce para baixo da origem (`useTablet`), a coluna de ações encolhe para o botão, e abaixo de 768 px o recuo das células é de 8 px (`px-2!`). A tabela de resultado ganha o mesmo recuo e perde a rolagem de 6 a 16 px que tinha só por causa dele.
- **Filtros (640 a 767 px):** o `FiltersPanel` abre o painel "Filtros" abaixo de 768 px (novo `useCompact`), e não de 640. Entre 640 e 767 px a barra empilhava os quatro filtros um por linha. O `BaseFilterBar` (compartilhado) não mudou.
### Pendente
- **A 1024 px (tablet deitado, menu lateral aberto)** a Visão Geral, o resultado e a conferência ainda rolam de lado (702 px de área para 857 a 1002 px de tabela). Já era assim e não é de celular; não foi tratado.
- **Menores, não pedidos:** placeholders cortados nas buscas ("Buscar por cód…"), "Contagem Estela…" na ficha da medição, o banner "Você não é o responsável" apertado, o ⋮ solto à esquerda de "Editar rotina" e links de código com 17 a 24 px de altura.
- O gráfico "CMV fechado por ciclo" rola de lado no celular (8 barras em 266 px); é rolagem proposital e ficou como está.
### Verificado
- Vitest inteiro (373 arquivos, 2619 testes), `vue-tsc -p tsconfig.app.json` e lint sem achados. No navegador (Chromium emulado): 390, 360, 320, 640, 667 e 768 px sem rolagem lateral além do gráfico.

## 2026-12-10 — Documentação enxugada: arquivo, funcionamento unificado e status atualizado (docs)
**Módulos afetados:** nenhum código.
### Alterado
- Documentos superados e registros de verificação movidos para [`archive/`](./archive/), fora do índice: acordo e planejamento da baixa, o CMV por período antigo, ADR-001, verificações V1–V16 e C1–C11, progresso, coordenação da ADR-003, anexos e os links de Figma de rodadas antigas.
- `PLANEJAMENTO-CONTAGEM-E-ETIQUETA` virou [`COMO-FUNCIONA`](./COMO-FUNCIONA.md), o documento único de funcionamento. O CMV por ciclo (ADR-003) substitui o CMV por período da versão anterior (§5.6).
- README e SUMMARY reescritos com o estado atual: implementado, série dos ciclos de fechamento concluída e pendências listadas.
- Status "planejada" e "backlog" corrigido no índice das specs, no roteiro e na ADR-003 (specs 29 a 32 concluídas).
- `AGENT.md`: situação da tabela de módulos encurtada; o detalhe fica no SUMMARY de cada módulo.

