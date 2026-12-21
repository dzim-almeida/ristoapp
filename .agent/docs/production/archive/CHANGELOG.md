# production — Histórico de alterações (arquivo)

Entradas antigas movidas de [`../CHANGELOG.md`](../CHANGELOG.md) por `.agent/tools/rotate_changelogs.py`, da mais nova para a mais antiga.

## 2026-11-20 — Barra de filtros e contador no rodapé (UI 15)
**Módulos afetados:** production (frontend), components
### Alterado
- Ordens, Lotes e Separação: as barras usam o `BaseFilterBar` e o contador saiu delas; a Separação ganhou o intervalo no rodapé, ao lado da nota do PVPS.

## 2026-11-18 — Docs do módulo numa pasta só
**Módulos afetados:** docs de `production` (sem mudança de comportamento)
### Alterado
- `docs/production/` deixou de ser três pastas (`process/`, `batch/`, `revisao/`) e passou a seguir a estrutura dos outros módulos: `README.md`, `SUMMARY.md`, `CHANGELOG.md`, `learn/`, `figma/` e `previews/` na raiz.
- Os três acordos ficam lado a lado, cada um com a sua numeração de decisões: `ACORDO.md` (ordens), `ACORDO-LOTES.md` (parte 3, antes `batch/ACORDO.md`) e `ACORDO-REVISAO.md` (revisão, antes `revisao/ACORDO.md`).
- Os materiais anexos (documento de visão, escopo e PDFs) foram para `anexos/`. Os dois `figma/LINK.md` viraram um `figma/LINKS.md`.
- Links e menções às pastas antigas atualizados em specs, docs e READMEs. As entradas antigas que citam `process/` e `batch/` (em [`archive/CHANGELOG.md`](../archive/CHANGELOG.md)) contam o que era verdade na época.

## 2026-11-13 — Production 19 Produção no modo dispositivo
**Módulos afetados:** production (frontend), operational (consumidor), `router.ts`
### Adicionado
- Rotas `/dispositivo/producao` (visão geral, nova, separação, lotes, lote e OP), com "Produções" no menu do aparelho; `/dispositivo` abre a visão geral.
- `device/service.ts`, `useProductionApi`, `OperatorStep`, `DeviceActionDialog`, `StepBars`, `DeclaredOperatorDialog`, `usePinErrors`, `useOperators` e `useDeclaredOperator`.
- Testes `views/production-device.test.ts` (11 casos).
### Alterado
- No aparelho: concluir, cancelar, descartar lote e perda de vencidos pedem nome e PIN em duas etapas; abertura, separação, devolução e reimpressão pedem só o nome. Menus "⋯" com cadeado nas ações protegidas. Sem custos, sem "Registrar Saída" e sem a aba "Sem lote".
- `service.ts` virou a fábrica `createProductionService`, usada pelo app e pelo aparelho. O app continua igual.

## 2026-11-13 — Production 18 "Responsável" no app e formulários de ação reutilizáveis
**Módulos afetados:** production (frontend)
### Adicionado
- Cartão "Responsável" no detalhe da OP e coluna "Responsável" na lista, com `responsible_name`.
- `CompleteOrderForm`, `CancelOrderForm`, `LotDiscardReview` e `ExpiredLossReview`, montáveis sem o diálogo (a Production 19 os usa como etapa 1).
### Alterado
- Os diálogos de concluir, cancelar, descartar e perda de vencidos passam a montar esses componentes, com o mesmo comportamento.

## 2026-11-13 — Production 17 Contrato da produção para o Modo Operacional
**Módulos afetados:** production, inventory (lançamentos), operational (consumidor)
### Adicionado
- Colunas `production_orders.opened_device_id` e `closed_device_id` (UUID nulo, sem FK; migração `08920836af76`).
- `responsible_name` em `OrderListOut` e `OrderOut`: quem encerrou nas OPs encerradas, quem abriu nas pendentes (decisão 48 do `operational`).
- `device_id` opcional em `open_orders`, `complete_order` e `cancel_order`, gravado na OP e repassado aos lançamentos.
- `public.py` exporta leituras, prévia, abertura, conclusão, cancelamento e seus schemas.
- `tests/modules/production/test_production_device_contract.py`.
### Alterado
- Leituras e prévia tipam `TenantContext` (CORE-02). As rotas do app não mudaram de corpo.
### Decisões
- Decisão 1 do acordo (nenhum módulo usa o `production`) revista pela decisão 51 do `operational`: só o `operational` usa o `public.py`.

## 2026-11-11 — Auditoria de responsividade: devolução e separação sem corte
**Módulos afetados:** production (frontend)
### Alterado
- Devolução de porção: as opções "Intacta", "Usada em parte" e "Usada" usam `wrap` no celular (ISSUE-010 e família).
- Separação: usa `wrap` em vez do ajuste local.

## 2026-11-11 — Auditoria de responsividade: métodos de separação legíveis no celular
**Módulos afetados:** production (frontend)
### Alterado
- Modal "Separar insumo": os três métodos (Ler QR Code, Digitar código, Sem lote) quebram em duas linhas no celular, em vez de terminar em "Ler Q..." e "Digit..." (ISSUE-010).

## 2026-11-11 — Auditoria de responsividade: nome da ficha fixo e pré-visualização da etiqueta
**Módulos afetados:** production (frontend)
### Alterado
- Tabela de ordens de produção: a coluna "Ficha técnica" fica visível ao rolar na horizontal (no celular, o código da OP sai da tela ao rolar).
- Pré-visualização ampliada da etiqueta: escala 1× no celular e 1,6× a partir de 640 px, para caber na largura da tela.

## 2026-11-10 — Verificação final da revisão (roteiro §5)
**Módulos afetados:** production, recipes, inventory e components (frontend e backend), série da revisão
### Verificado
- Suítes completas: backend 1520 testes (`TEST_DB=local`), frontend 1465 testes; `vue-tsc` e lint limpos.
- No navegador (1440 px), com uma empresa fictícia criada no banco local: Separação em cartões por insumo com "Use primeiro" na linha; "Separar insumo" acha o lote pelo código sem mexer no prefixo, bloqueia o lote vencido, mostra o resumo em linhas e a aba "Sem lote" lista só o que está guardado; Lotes e Validade com o aviso âmbar, a lista dos insumos sem lote e o descarte do vencido pelo menu da linha; Visão Geral com as seções no visual do Estoque; detalhe da OP com "Foi 100% do previsto"; ficha do prato com "1 prato", o ícone entre "Qtd. líquida" e "Fator corr." e a composição do preço com a escala de margem; estoque com custo por kg.
- Não verificado no navegador: a tag "Falta separar" (precisa de uma OP que consome semi-preparado; coberta por teste) e os textos de Inventory 21 no detalhe do insumo (cobertos por teste).
### Corrigido
- Lotes e Validade: a coluna de ações empurrava a tabela para rolagem lateral a 1440 px; o rótulo "Ações" ficou só para leitor de tela e as colunas de saldo e conservação ficaram mais estreitas.
- Separação: larguras das colunas para "Use primeiro" caber na linha da situação e o nome do responsável não cortar.
### Pendências
- O aviso âmbar conta os insumos com saldo sem lote, inclusive os que já estão todo separados; a lista aberta pelo botão mostra só os que têm sem lote guardado.
- A empresa "Cantina Revisão" e a conta de verificação ficam no banco local.

## 2026-11-10 — Production 14 e 15 Cartões da separação, ações dos lotes, aviso sem lote e "Foi X% do previsto"
**Módulos afetados:** production (frontend), série da revisão
### Alterado
- Separação: um cartão por insumo, com cabeçalho próprio (lotes, separado válido, vencidos, cobertura) e "Use primeiro" na linha da situação.
- Lotes e Validade: coluna "Ações" (ver detalhes; descartar o lote vencido pelo diálogo de perda, sem sair da página).
- Aviso de saldo sem lote em âmbar, com a orientação de usar o sem lote primeiro e a lista dos insumos com o que está guardado.
- Detalhe da OP concluída: "Foi 100% do previsto" no lugar de "0,00% do previsto".
### Decisões
- A imagem 8 da revisão é a tabela da Separação; a lista de lotes segue paginada por validade.

## 2026-11-10 — Production 12 e 13 Separação: código, vencido, resumo e sem lote
**Módulos afetados:** production (frontend), inventory (backend), components (`BaseLotCodeInput`), série da revisão
### Corrigido
- "Buscar" no modal "Separar insumo" procurava o número sem o prefixo "OP-AAAA-" e respondia "Lote não encontrado" até o prefixo ser editado. O botão agora usa o mesmo envio do campo.
- A aba "Sem lote" listava insumos cujo saldo sem lote já estava todo separado.
### Adicionado
- `unlotted_stored_quantity` no detalhe do insumo semi-preparado: o sem lote ainda guardado.
### Alterado
- Lote vencido no modal: porções desligadas com o motivo, sem atalhos nem quantidade, e o aviso de descarte.
- Resumo da separação em linhas (o que sai, as porções, o que fica guardado).
- A aba "Sem lote" some quando não há sem lote guardado.

## 2026-11-10 — Production 11 Visão Geral: seções, cabeçalho e "Falta separar" (telas)
**Módulos afetados:** production (frontend), série da revisão de estoque, fichas e produções
### Alterado
- As seções "Visão Geral · Lotes e Validade · Separação" ganharam o visual do seletor de tipo do Estoque (moldura com borda, seção atual em vermelho claro).
- Visão Geral de Produção com a linha "Módulo de produção" acima do título, como as outras páginas.
- "Falta separar" e "Separado" na mesma linha do selo de status da ordem.

## 2026-11-10 — Planejamento dos ajustes da revisão (PDF de estoque, fichas e produções)
**Módulos afetados:** production (planejamento), inventory, tech-spec e components (specs novas); nenhum código alterado
### Adicionado
- Acordo da revisão em [`docs/production/ACORDO-REVISAO.md`](../ACORDO-REVISAO.md) (decisões R1 a R20, pendências P1 a P6) com o PDF de origem copiado para a mesma pasta.
- Roteiro [`specs/production/ROTEIRO-AJUSTES-REVISAO.md`](../../../specs/production/ROTEIRO-AJUSTES-REVISAO.md) e dez specs em Backlog: UI 10, Inventory 21, Tech-spec 12, 13 e 14, Production 11 a 15.
- Índices atualizados: `specs/production/README.md` (§6), `specs/inventory/README.md` (§5), `specs/tech-spec/README.md` (§5) e `specs/components/README.md` (§6).
### Pendente antes de implementar
- Respostas P1 a P6 do acordo; a P3b (pratos já cadastrados com rendimento ≠ 1) bloqueia o passo 4 do roteiro.
- Imagens do PDF: recebidas em 2026-11-10 (16 imagens, lidas no acordo §0 e aplicadas nas specs). Pendente só P1, P2, P3, P3b e P4 (escala de margem).
- Figma sem autorização nesta sessão (`plugin:figma:figma`): nenhuma tela conferida no frame.
- Branch da série (`feat/production-review`) a confirmar.

## 2026-11-06 — Verificação final da parte 3 (roteiro §4, V1 a V12)
**Módulos afetados:** production, movements e inventory (frontend), série da parte 3
### Verificado
- V1 a V12 no navegador e pela API (skill `verify`), com admin, estoquista, cozinheiro e uma segunda empresa: modos sugeridos e teto, ficha sem validade bloqueada, conclusão bloqueada sem separar, separação pelo código e conclusão com porcionamento, leitura dupla recusada, devolução em parte com a sobra pendente e o QR antigo recusado, Saída e Ajuste acima do guardado, Saída com lote e aviso do que vence antes, lote vencido bloqueado e descartado, estorno de dois lotes, alertas e "Ver lotes", saldo sem lote e "Origem sem lote", isolamento e link do QR de outra empresa. Câmera e impressora: não verificado (painel sem câmera; `window.print` simulado).
### Corrigido
- Aba "Sem lote" da separação vazia: a lista de insumos não traz `unlotted_quantity`; o serviço lê o detalhe de cada semi-preparado com estoque (Production 09, revisão 2).
- Recusa de separação com o cartão do lote velho: o lote, o estoque e as ordens recarregam depois da recusa (Production 09, revisão 2).
- Alertas da Visão Geral com um lote: "1 lote sai primeiro…" e "1 lote bloqueado…" (Production 08, revisão 2).

## 2026-11-06 — Production 10 Conclusão com validade e lote, etiquetas, OP e Nova Produção (telas)
**Módulos afetados:** production (frontend), série da parte 3
### Adicionado
- "Concluir produção" (frame `536-2`): modo de conservação copiado com o prazo, porcionamento (lote inteiro ou porções na mesma grandeza, com o restante), semi-preparados separados com o lote e a porção do PVPS ou a falta com a sugestão e "Ler ou digitar", resumo das etiquetas e validade prevista com "Menor prazo"; botão desabilitado com o motivo enquanto faltar separado.
- Prévia das etiquetas (frame `537-2`) logo depois de concluir: etiqueta ampliada, cartões para trocar a selecionada, "Imprimir Depois" e "Imprimir N Etiquetas".
- Detalhe da OP: cartão "Validade da ficha · copiada na abertura", "Ler ou digitar código", sugestão de leitura, coluna "Separado", status "Separado"/"Falta separar" e rodapé "Separação pendente"; na concluída, o cartão do lote (com "Imprimir etiquetas") e os lotes consumidos por semi-preparado.
- Nova Produção: ficha sem validade recusada com o aviso e "Abrir ficha técnica"; validade da ficha no cartão do pedido; coluna "Separado" na prévia com a nota.
### Alterado
- A conclusão envia `conservation_mode_id` e `portioning`; `SEPARATED_STOCK_INSUFFICIENT` recarrega o detalhe e lista o que falta.
### Verificado
- 24 testes novos ou alterados; suíte do `production` com 137 testes verdes; `vue-tsc` e lint limpos; axe sem violações nas stories; telas conferidas contra o frame `536-2` e os previews.

## 2026-11-06 — Production 09 Separação (telas)
**Módulos afetados:** production (frontend), série da parte 3
### Adicionado
- Página "Separação" (`/producao/separacao`, todos os papéis): alerta de separado vencido, cards, busca e situação na URL, tabela agrupada por insumo com a cobertura das OPs pendentes ("Faltam" ou "Coberto"), "Use primeiro", "Separado há", "Devolver" e "Registrar perda".
- Modal "Separar insumo": ler o QR (cada leitura separa na hora; "Desfazer" devolve; recusa com o motivo; QR do lote abre a aba código), digitar o código com o prefixo do ano (cartão do lote, porções com o motivo das bloqueadas, atalhos, resumo) e "Sem lote"; aceita pré-seleção (Production 10).
- "Devolver ao estoque" com porções intactas, ou a declaração de cada porção depois de consumo com a soma conferida, aviso da sobra e aviso de cobertura (não bloqueia); "Etiqueta da sobra" com a prévia e "Imprimir 1 etiqueta".
- "Registrar perda" do separado vencido; botão "Separar insumo" nas três páginas de Produções; aba "Separação" habilitada.
### Verificado
- 23 testes novos; suíte do `production` com 113 testes verdes; `vue-tsc` e lint limpos; axe sem violações nas stories; tela conferida contra o preview "Separação".

## 2026-11-06 — Production 08 Abas, Lotes e Validade, detalhe do lote e alertas (telas)
**Módulos afetados:** production (frontend), série da parte 3
### Adicionado
- Abas "Visão Geral · Lotes e Validade · Separação" nas páginas de Produções (Separação desabilitada até a Production 09).
- Página "Lotes e Validade" (`/producao/lotes`): alerta de vencidos com "Ver vencidos", alerta de saldo sem lote, cards, busca por insumo ou lote, categoria e situação na URL, tabela por validade (PVPS) com a situação relativa, barra do saldo, "Menor prazo" e "Exibindo N lotes".
- Detalhe do lote (`/producao/lotes/:lotId`): cards de saldo (guardado e separado), validade, conservação e porcionamento; detalhes; QR do lote com o código para copiar; insumos com o lote de origem; etiquetas com a situação, a última impressão e a impressão (registra antes, imprime uma por página, bloqueios com o motivo, `?imprimir=todas`); histórico; "Descartar lote" no vencido; "Registrar Saída" e "Ver em Movimentações" para admin e estoquista.
- Link do QR `/l/:lotId` redireciona ao lote guardando `p` e `q`; sem sessão, passa pelo login.
- Visão Geral: alertas "Vencem em 24 h" e "Vencidos com saldo" (escondidos quando zero), selo "Falta separar"/"Separado" na OP pendente e "Lote OP-…" na concluída.
### Verificado
- 33 testes novos; suíte do `production` com 90 testes verdes; `vue-tsc` e lint limpos; axe sem violações em 5 stories; telas conferidas contra os frames `533-2` e `535-2` (Figma MCP e snapshot).

## 2026-11-05 — Production 07 OP com validade, separação e lote
**Módulos afetados:** production (backend), inventory (contrato), recipes (contrato), série da parte 3
### Adicionado
- Tabela `production_order_shelf_lives` e colunas `conservation_mode_id`, `portioning`, `portion_quantity_base`, `portion_count` e `lot_id` em `production_orders` (migração `1c57deeacbe3`); OPs concluídas antes ficam sem lote.
- Prévia e abertura recusam ficha sem validade (`422 RECIPE_WITHOUT_SHELF_LIFE`); a abertura copia os prazos; a prévia mostra `separated_quantity` do semi-preparado.
- Conclusão com modo (`conservation_mode_id`) e porcionamento (`portioning`: lote inteiro ou porções em L/ml, kg/g ou un), separado obrigatório pelo PVPS e lote criado com o código da OP, validade pelo menor prazo e "Origem sem lote"; resposta com `lot`. Recusas: `CONSERVATION_MODE_NOT_ALLOWED`, `PORTION_UNIT_NOT_COMPATIBLE`, `PORTIONING_EXCEEDS_YIELD`, `LABEL_LIMIT_EXCEEDED`, `SEPARATED_STOCK_INSUFFICIENT` (com a falta por insumo) e `409 RECIPE_WITHOUT_SHELF_LIFE` na OP da virada sem validade na ficha (com validade, copia na conclusão).
- Lista: `separation_status` (`separated` · `missing`) na pendente com semi-preparado e `lot` na concluída. Detalhe: `shelf_lives`, `lot`, e por semi-preparado `separated_quantity`, `missing_quantity`, `suggested_lot`, `planned_lots` (pendente) e `consumed_lots` (concluída).
### Alterado
- Perda culposa tira o semi-preparado do separado primeiro.
- Modo copiado ou escolhido por uma OP não pode ser excluído (`CONSERVATION_MODE_IN_USE`).

## 2026-11-03 — Links após a reorganização dos docs
**Módulos afetados:** production (docs), specs de production, inventory, transactions e tech-spec
### Alterado
- Links relativos e referências `@/docs/production/...` atualizados depois que os docs do módulo foram para `process/` e o material da nova fase para `batch/`.

## 2026-10-30 — Filtros de período e categoria na Visão Geral
**Módulos afetados:** production (backend e frontend), recipes (contrato público)
### Adicionado
- `GET /production/orders` com `category_id` (categoria atual da ficha) e `created_from`/`created_to` (período da abertura).
- Visão Geral: filtros "Categoria" e "Período" (Todo o período, Hoje, Últimos 7 dias, Este mês, Personalizado), guardados na URL como nas Movimentações.
### Alterado
- Vazio filtrado: "Ajuste a busca ou os filtros.".

## 2026-10-29 — Verificação final da série (roteiro §4)
**Ambiente:** skill `verify`, opção A (banco e backend no compose, Vite no host pela configuração `frontend-api` do `.claude/launch.json`); contas fictícias de admin, estoquista e cozinheiro da "Cantina Verificação" e um admin da "Outra Cantina" (senhas não registradas; contas mantidas no banco local).

| # | Fluxo | Resultado |
|---|-------|-----------|
| V1 | Cozinheiro abre Molho 3 L e Massa 1 kg na Nova Produção | ✅ Prévia consolidada (Sal 7 g + 3 g = 0,01 kg); OP-2026-007 e 008 pendentes com códigos seguidos; "Reservado: 9 kg · OP-2026-007" no detalhe do Tomate, visto pelo cozinheiro |
| V2 | Abrir Molho 20 L sem saldo livre | ✅ Botão desabilitado na tela; pela API, `409 INSUFFICIENT_FREE_STOCK` com "Tomate Italiano: necessário 60 kg, livre 21,5 kg." e nenhuma OP criada |
| V3 | Estoquista: Saída do Ovo acima do livre, depois Perda | ✅ Saída recusada ("Saldo livre insuficiente: livre 5 un (5 un reservados para produção)"); Perda de 6 un aceita com o aviso amarelo |
| V4 | Cozinheiro conclui a OP-2026-007 com 2,25 L (−25%) | ✅ Pediu confirmação; "Concluída · Rendimento baixo", Previsto 3 L e Rendido 2,25 L na Visão Geral; quatro Saídas e a Entrada de produção com OP-2026-007 em Movimentações |
| V5 | Admin confere custos | ✅ Real R$ 79,51 (Σ baixas) ÷ 2,25 L = R$ 35,34/L; teórico R$ 79,51 (R$ 26,50/L) ao lado; custo médio do Molho R$ 37,3022/L = (132,52 + 39,76 + 79,51) ÷ 6,75 L; cozinheiro sem o card de custos |
| V6 | Cancelar sem uso (OP-2026-004) e com perda (OP-2026-006) | ✅ Sem uso: reserva liberada, nenhum lançamento. Perda: Perdas com "Perda culposa · Queima: Massa queimou no forno"; selo "Com perda" |
| V7 | Admin tenta estornar linha de OP | ✅ `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE`; a tela não oferece "Estornar" |
| V8 | Isolamento | ✅ Outra empresa: lista de OPs e busca de lançamentos vazias; `404` no detalhe e na conclusão da OP, no estorno da linha e no insumo |

- Console e rede: só os `404` das chamadas feitas antes da configuração `frontend-api` e os `401` do refresh depois de "Sair" (esperados).
- axe-core (WCAG A/AA e boas práticas) nas cinco telas: sem violações.
- Achado e corrigido durante a verificação: a busca da Nova Produção guardava o texto depois da escolha (Production 05, Revisão 1).
- Pendência fora da série: a 768 px as páginas com tabela rolam na horizontal (também a Visão Geral de Fichas Técnicas).

## 2026-10-29 — Production 06 Detalhe da OP e diálogos
**Módulos afetados:** production (frontend)
### Adicionado
- Tela **Ordem de Produção** em `/producao/:orderId`: cabeçalho com selos, código, abertura, autor e fechamento; cards "Rendimento esperado"/"Rendido" (Δ% em âmbar quando baixo) e "Ficha técnica" com link; card de custos (real e teórico, ou valor da perda) só para admin e estoquista; informação do cancelamento; tabela "Insumos da produção" nos três estados (saldo e status na pendente, baixado e valor na fechada, reservado na cancelada sem uso) com "Ver lançamentos" para Movimentações filtradas pelo código e pelo dia.
- Diálogos **Concluir produção** (rendimento real, desvio ao vivo, aviso e "Concluir mesmo assim" acima de ±20%) e **Cancelar produção** ("Insumos não usados" ou "Houve perda" com motivo, justificativa de 10 a 400 caracteres); `?acao=concluir|cancelar` vindo do menu da Visão Geral abre o diálogo.
- Erros: `INSUFFICIENT_STOCK` com as linhas no diálogo, `ORDER_NOT_PENDING` fecha e recarrega, `404` mostra "Ordem de produção não encontrada.".

## 2026-10-29 — Production 05 Nova Produção
**Módulos afetados:** production (frontend)
### Adicionado
- Tela **Nova Produção** em `/producao/nova` (todos os papéis): busca de sub-receitas ativas (nome, categoria ou ingrediente), um card por ficha com o volume preenchido pelo rendimento e o selo da prévia ("Insumos validados em estoque", "Saldo parcial", "Insumos em falta"), cartão "Insumos" com o consolidado, saldo livre e status (layout do frame `480-2`), "Responsável" e rodapé com "Limpar seleção" e "Confirmar Pedido de Produção".
- Prévia ao vivo com espera de 400 ms; confirmação desabilitada com volume inválido, prévia desatualizada ou insumo em falta; abertura volta para a Visão Geral com "N ordens criadas: …".
- Erros da abertura: `INSUFFICIENT_FREE_STOCK` com as linhas de falta e prévia recarregada; erro de ficha ou de volume no card da linha.
### Corrigido
- A busca limpa o texto depois de escolher uma ficha (achado na conferência no navegador).

## 2026-10-29 — Production 04 Menu e Visão Geral de Produção
**Módulos afetados:** production (frontend)
### Adicionado
- Feature `features/production/` com as rotas `/producao`, `/producao/nova` e `/producao/:orderId` (as duas últimas com a tela provisória até as Production 05 e 06) e o item "Produções" no menu, entre Fichas Técnicas e Movimentações, para os três papéis.
- Tela **Visão Geral de Produção**: cards "Ordens pendentes", "Concluídas hoje" e "Canceladas hoje" (dia do navegador), busca e status na URL, tabela com código e data, ficha com o ponto de status, previsto, rendido, selos "Com perda" e "Rendimento baixo", "aberta há…", usuário e menu (Ver detalhes, Concluir e Cancelar levam ao detalhe), rodapé com a contagem e a paginação, e o aviso trazido da Nova Produção.
### Decisões
- Ponto da pendente com o token `amber` em vez do `#F59E0B` do Figma (Revisão 1 da spec).

## 2026-10-29 — Production 03 Lista, cards e detalhe das ordens
**Módulos afetados:** production (backend)
### Adicionado
- `GET /orders` (todos os papéis): busca sem acento pelo nome copiado da ficha ou pelo código (`OP-2026-084`, `2026-084`, `084`), filtro de status, pendentes primeiro e depois as mais recentes; previsto, rendido, Δ%, selo `low_yield` (abaixo de −20%), `cancel_kind` e autor.
- `GET /orders/summary`: pendentes agora, concluídas e canceladas no período (`day_from`/`day_to` com fuso).
- `GET /orders/{order_id}`: cópia da ficha, insumo de saída, insumos com saldo físico e status enquanto pendente, valores lançados por insumo, custo real e teórico por unidade de controle e custo da perda; R$ nulos para o cozinheiro.

## 2026-10-29 — Production 02 Concluir, cancelar e registrar perda
**Módulos afetados:** production (backend)
### Adicionado
- `POST /orders/{order_id}/completion` (todos os papéis): trava a OP, lança Saídas e a Entrada de produção pelo contrato do estoque, grava rendimento real, Δ% contra o planejado, custo real (Σ das baixas ÷ rendido), custo teórico dos insumos da ficha do momento (escalado ao planejado) e os valores lançados por insumo; `409 INSUFFICIENT_STOCK` com a lista quando falta saldo físico.
- `POST /orders/{order_id}/cancellation` com `kind` `unused` (só libera a reserva) ou `loss` (Perdas com "Perda culposa · <categoria>: <justificativa>", `loss_cost`); justificativa de 10 a 400 caracteres.
- `ORDER_NOT_FOUND` (outra empresa ou inexistente) e `ORDER_NOT_PENDING` (OP fechada, inclusive em corrida).
### Decisões
- Valores por insumo gravados antes das colunas de fechamento, por causa do `CHECK` por status (Revisão 1 da spec).

## 2026-10-29 — Production 01 Módulo `production` e abertura de ordens
**Módulos afetados:** production (backend), inventory (`format_quantity` no `public.py`)
### Adicionado
- Módulo `src/modules/production/` registrado no `main.py` (rotas em `/api/v1/production`, `Cache-Control: no-store`) e no `alembic/env.py`.
- Tabelas `production_orders` (colunas das três situações, com `CHECK` por status), `production_order_items` e `production_order_counters` (migração `219e3dc25ff4`).
- `POST /orders/preview`: quantidades por OP e consolidado por insumo, saldo livre, status (disponível ≥ 100%, parcial ≥ 50%, em falta) e `can_open`; nunca recusa por falta.
- `POST /orders` (todos os papéis): uma OP por sub-receita, códigos `OP-AAAA-NNN` seguidos na ordem enviada, cópia da ficha e das quantidades (arredondamento da decisão 38) e reserva dos insumos, tudo ou nada; `409 INSUFFICIENT_FREE_STOCK` com um detalhe por insumo em falta.
- Erros da seleção na linha (`lines.{i}.recipe_id`): `DUPLICATE_RECIPE`, `RECIPE_NOT_FOUND`, `RECIPE_NOT_SUB_RECIPE`, `RECIPE_INACTIVE`.
### Decisões
- Contador e reserva num savepoint: a abertura recusada devolve o número (Revisão 1 da spec).
