# Acordo — `stock-count` (contagens de estoque)

_Última atualização: 2026-11-26 (revisão das decisões 3, 14 e 32 pela Stock-Count 14) · Status: **fechado** (decisões 1 a 33 aprovadas pelo usuário; a ordem das specs da §5 é proposta e o design no Figma vem antes das specs de frontend)_

> **Revisão (2026-11-30), aprovada pelo usuário:** o [acordo da contagem e da etiqueta](./ACORDO-CONTAGEM-E-ETIQUETA.md) (decisões 81 a 141) e a [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) reveem as decisões 1, 3, 4, 6, 7, 14, 21, 29 e 34, com nota em cada uma. O código segue o texto original até as specs da série.

Registra o planejamento do módulo de contagens: planejar, executar e validar o inventário físico dos restaurantes e mostrar a divergência contra o saldo registrado. As specs vão citar as decisões pelo número. Decisão numerada nunca muda de número: a removida fica riscada com o motivo, e **(corrigido)** marca o que o usuário mudou em relação à recomendação.

**Origem das decisões.** `[V]` proposta funcional v2; `[L1]` a `[L4]` lote de discussão fechado pelo usuário; `[A]` proposta do agente aceita por ser decisão leve (listada ao fim, antes de fechar o acordo); `[Figma]` decidida ao aprovar o desenho (sessão de Figma de 2026-11-24 e 2026-11-25, ver [`figma/LINKS.md`](archive/figma/LINKS.md)).

| Lote | Tema | Situação |
|------|------|----------|
| 1 | Papel da Contagem, série única, correção do saldo | Fechado em 2026-11-24 |
| 2 | Medição, movimento durante a contagem, validação e correção, contagem cega | Fechado em 2026-11-24 |
| 3 | Agenda das rotinas (fuso, geração, atraso), edição da medição | Fechado em 2026-11-24 |
| 4 | Matriz de papéis e atalho "Ajustar estoque" | Fechado em 2026-11-24 |
| — | Decisões leves (15 a 33) | Confirmadas em bloco em 2026-11-24 |

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| [Proposta funcional v2](archive/anexos/RistoApp_Contagens_Proposta_Funcional_v2.md) (24/11/2026) | Visão, requisitos RF-01 a RF-12, regras críticas, entidades, papéis, escopo, cenários T01 a T32 e decisões D01 a D10. Não é acordo aprovado |
| Os quatro PDFs de 19/11/2026 (VG, CR, GI, EC) | Origem da proposta; não estão no repositório |
| `SUMMARY.md` de `inventory`, `transactions`, `sales`, `production`, `operational`, `team` | O que já existe e os contratos públicos |
| `rules/backend-architecture.md` §4 | Fronteiras entre módulos |
| Código | `inventory/database/model.py`, `services/{ledger,movements,separations,reservations,lots,production_ledger,sales_ledger,conservation_modes}.py`, `schemas/movements.py`, `dependencies.py`, `public.py`; `sales/public.py`, `database/model.py`, `services/{shortfalls,periods,status}.py`; `auth/database/model.py`; `frontend/src/features/stock-count/`, `features/{sales,movements}/route.ts` |

### 1.2. Fatos do sistema que moldaram as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | A origem de lançamento do livro-razão é um enum fechado (`production`, `sales`); ajuste manual tem origem nula e o CHECK exige origem e referência juntas | `inventory/database/model.py:179-248` |
| F2 | O estorno em Movimentações já recusa linha com origem | `inventory/services/movements.py:412` |
| F3 | O Ajuste negativo recusa `lot_id` (sai pela ordem automática); só o positivo aceita lote | `inventory/schemas/movements.py:139-141` |
| F4 | Não há versão por insumo. Toda escrita que altera saldo, lote, separação ou reserva trava a linha do insumo (`FOR UPDATE`); separação e reserva não gravam no livro-razão | `separations.py:66`, `reservations.py:96`, `production_ledger.py:82`, `sales_ledger.py:251,343`, `lots.py:618` |
| F5 | O `public.py` de Sales é vazio; as pendências ficam em `sale_posting_lines` (`shortfall − resolved_quantity`), resolvidas do mais antigo ao mais novo, e não há como encerrar pendência sem baixa | `sales/public.py`, `sales/services/shortfalls.py` |
| F6 | Sales usa datas em UTC; `companies` não tem fuso | `sales/services/status.py:21`, `auth/database/model.py:94` |
| F7 | Dependência entre módulos é de mão única; o precedente de dependência inversa sem import é o `register_usage_check` | `rules/backend-architecture.md` §4 |
| F8 | Não há agendador (cron, fila) no backend | `backend/pyproject.toml`, `backend/src/` |
| F9 | A rota `contagem` existe como placeholder e sem `roles` | `frontend/src/features/stock-count/route.ts` |
| F10 | Escrita de estoque é admin e estoquista; estorno exige a senha do admin; custo médio é único; o frontend já lê `GET /sales/status` com schema próprio | `inventory/dependencies.py`, `movements.py:88`, `docs/sales/SUMMARY.md` |

---

## 2. Decisões

### A. Papel da Contagem e escopo

| # | Decisão | Origem |
|---|---------|--------|
| 1 | **A Contagem observa e informa; nunca escreve no livro-razão.** Cada baixa tem um único dono: Sales (consumo por venda), Production (consumo por OP) e Movimentações (ajuste e perda manuais). O saldo só muda pelo ajuste manual que já existe. Mantém a premissa dos PDFs originais (contagem sem movimentar estoque); a proposta v2 §1.3 deixa de valer e **não há ADR** _(Revista em 2026-11-30 pela [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md): a Contagem passa a escrever no livro e é a única baixa do bruto; também baixa o semi que faltou; decisões 81, 82, 109 e 111.)_ | [L1] |
| 2 | **A V1 é uma série única** (uma branch, um commit por spec concluída, um PR para a `develop` no fim): grupos, rotinas, execução, medição, conferência, recontagem, validação e histórico, mais as specs pequenas de apoio em outros módulos (Movimentações, Inventory). Não há divisão em Série A e Série B. A **conciliação automática** é evolução futura, planejada em acordo novo e só se um gatilho da §7 aparecer. Ficam adiadas com ela: marco por insumo, conciliação de pendência de Sales, correção interna de lote, estorno de contagem, versão de estoque como barreira e aprovação atômica entre módulos. _(Revisada em 2026-11-24: a primeira redação dividia em Série A e B; a decisão 1 tornou a divisão desnecessária.)_ | [L1] |

### B. Correção do saldo

| # | Decisão | Origem |
|---|---------|--------|
| 3 | **Atalho para o painel de Movimentações.** No resultado da contagem, "Ajustar estoque" abre o painel "Nova Movimentação" já preenchido (insumo, direção, quantidade, motivo "Contagem CT-NNNN"), no padrão do atalho `?novo=saida&insumo&lote` da Transactions 14. O ajuste continua sendo o `POST /movements` de hoje. **Sem contrato novo no backend**; exige uma spec pequena de frontend em Movimentações. _(Revisada em 2026-11-26 pelo usuário, [Stock-Count 14](../../specs/stock-count/completed/SPEC-14-FRONT-CORRECTIONS-STOCK-COUNT.md) §6.3: o painel abre **na própria tela do resultado, sem mudar de rota**, para o usuário fazer os ajustes em sequência. É o mesmo `MovementDrawer`, pedido pela ponte `shared/composables/useStockAdjustment.ts` e montado pelo `StockAdjustmentHost` de Movimentações no `App.vue`; o atalho por URL continua em Movimentações.)_ _(Revista em 2026-11-30 pela [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md): "Ajustar estoque" sai: não há ajuste manual; decisões 102 e 121.)_ | [L1] |
| 4 | **Aviso de vendas atrasadas na conferência.** O frontend lê `GET /sales/status` (precedente `useSalesStatus`) e avisa quando as vendas estão lançadas só até uma data anterior à contagem, antes de o admin ajustar. Só leitura, sem acoplar módulos _(Revista em 2026-11-30 pela [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md): o aviso sai e entra "contado há X dias"; decisão 114.)_ | [L1] |

### C. Medição, movimento, validação e contagem cega

| # | Decisão | Origem |
|---|---------|--------|
| 5 | **Medição por total do insumo**, com várias parcelas (unidade ou fardo cadastrada), fator aplicado guardado, quantidade na base e zero explícito como medição válida. Os lotes do semi-preparado aparecem na conferência **só como leitura**; nenhuma parcela leva lote. Ficam fora da V1 a divergência por componente (lote, porção, separação) e os cenários T09, T11 e T31 | [L2] |
| 6 | **Movimento durante a contagem é sinal de qualidade, não barreira.** A rodada guarda o saldo e o custo médio de referência e o **marcador do livro-razão** (`entry_number` da última linha do insumo) no início. Ao enviar e ao validar, o servidor compara: se mudou, o item fica "movimentado durante a contagem", com atalho para o filtro de Movimentações, e o admin aceita ou pede recontagem. Detecta o T21 (mesmo saldo final). Separação, reserva e lote não mudam o total físico e não entram no marcador. Exige uma leitura mínima nova no `public.py` do Inventory (só leitura, sem `commit`), em spec do Inventory _(Revista em 2026-11-30 pela [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md): o marcador passa a ser o da medição, e o aceite por id vira regra por tipo de linha; decisões 108 e 109.)_ | [L2] |
| 7 | **Concluída é imutável.** Erro achado depois de validar → nova **contagem corretiva** vinculada à original, que fica marcada "corrigida por CT-NNNN". Não há reabertura nem edição. Antes de validar, o admin cancela (com motivo) ou pede recontagem _(Revista em 2026-11-30 pela [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md): continua imutável e ganha o estorno da contagem inteira; decisão 114.)_ | [L2] |
| 8 | **Contagem cega omitida pelo servidor.** Saldo esperado, custo e diferenças não saem em nenhuma resposta da execução nem da recontagem cega (T24 vira teste de API). Depois do **envio**, o estoquista vê o resultado, só leitura. O admin vê tudo. A recontagem cega nunca mostra diferença nem saldo | [L2] |

### D. Agenda, grupos e avulsa

| # | Decisão | Origem |
|---|---------|--------|
| 9 | **Fuso fixo `America/Sao_Paulo`** na V1, como constante do módulo. Cada rotina guarda o fuso em coluna própria, com esse valor padrão, então o fuso por empresa (mudança no Auth) entra depois sem quebrar dados. Restaurante fora do horário de Brasília vê o dia local errado até lá | [L3] _(Revisão 2026-12-21: rotinas, agenda e grupos de contagem saem da API e da operação, arquivados pela migração, sem apagar dados; Stock-Count 53)_ |
| 10 | **Ocorrências virtuais.** A regra da rotina calcula, na leitura, as ocorrências previstas (dentro de uma janela de datas); a linha da execução só é **gravada** quando alguém **inicia** ou **cancela** o dia (com motivo). Uma por rotina e data prevista (restrição única), então reenviar não duplica. `GET` nunca grava. Pausar a rotina esconde as virtuais futuras; as gravadas permanecem. Sem job nem agendador | [L3] _(Revisão 2026-12-21: rotinas, agenda e grupos de contagem saem da API e da operação, arquivados pela migração, sem apagar dados; Stock-Count 53)_ |
| 11 | **Só a mais recente perdida vira "Atrasada" e iniciável.** As anteriores não viram linha; o total de "não realizadas" é **derivado** (datas esperadas sem execução). Nada é apagado. Uma nova ocorrência da mesma rotina só inicia quando a anterior estiver Concluída ou Cancelada | [L3] _(Revisão 2026-12-21: rotinas, agenda e grupos de contagem saem da API e da operação, arquivados pela migração, sem apagar dados; Stock-Count 53)_ |
| 12 | **Só o responsável edita as medições** de uma execução _(Revisão 2026-12-21: por cartão a partir da Stock-Count 50; na Stock-Count 49 o cartão só acompanha a execução)_. O admin, para editar a medição de outro, **assume** a execução antes (reatribuição, sem reescrever a autoria anterior). Sem fluxo de conflito na tela. Duas abas do mesmo usuário: ver a lista de decisões leves | [L3] |

### E. Papéis, telas e navegação

| # | Decisão | Origem |
|---|---------|--------|
| 13 | **Matriz de papéis.** Admin: gerencia grupos e rotinas, atribui e assume execuções, pede recontagem, exclui item (justificado), cancela, valida e inicia contagem corretiva; vê saldo, diferenças e valores. Estoquista: inicia avulsa própria e ocorrência de que é responsável, mede, envia, cancela a própria, vê o histórico e, depois do envio, o resultado. Cozinheiro: fora da V1; a rota `contagem` passa a `roles: ['admin', 'stockist']`. Não muda nenhuma permissão de outro módulo. Servidor e tela aplicam as mesmas regras. _(Esclarecido em 2026-11-25, na sessão de Figma: o estoquista não vê valores em R$ nem custo no resultado; vê esperado, físico, diferença e acuracidade. Os valores são só do admin.)_ | [L4] _(Revisão 2026-12-21: a partir da Stock-Count 50 o cozinheiro entra nas rotas de contagem só pelo próprio cartão, sem valores; ADR-004 §9)_ |
| 14 | **Atalho "Ajustar estoque"** aparece **só em contagem Concluída**, para quem já pode ajustar (admin e estoquista). O motivo cita o código da contagem, que não muda mais (decisão 7). _(Revisada em 2026-11-26, Stock-Count 14: o atalho abre o painel na própria tela; ao confirmar, a tela diz "Ajuste de X registrado." e continua no resultado; a contagem não muda.)_ _(Revista em 2026-11-30 pela [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md): o atalho sai; decisões 102 e 121.)_ | [L4] |

### F. Regras de detalhe (decisões leves, confirmadas em bloco pelo usuário em 2026-11-24)

| # | Tema | Decisão | Origem |
|---|------|---------|--------|
| 15 | Formas de contagem (D01) | Rotina recorrente e avulsa, no mesmo fluxo de execução, conferência e validação | [A] _(Revisão 2026-12-21: rotinas, agenda e grupos de contagem saem da API e da operação, arquivados pela migração, sem apagar dados; Stock-Count 53)_ |
| 16 | Grupos (D02) | Opcionais; um insumo pode estar em vários. A execução tem um item único por insumo e o progresso geral é deduplicado (3/5 = 60%, não 4/6). Grupo com histórico é inativado; grupo sem insumo ativo não origina execução | [A] _(Revisão 2026-12-21: rotinas, agenda e grupos de contagem saem da API e da operação, arquivados pela migração, sem apagar dados; Stock-Count 53)_ |
| 17 | Modalidade (D04) | Cega por padrão. Só o admin escolhe a aberta, na criação. A modalidade de uma rodada iniciada não muda | [A] |
| 18 | Nomes e códigos | Backend `modules/stock_count`, prefixo `/api/v1/stock-count`, docs e specs em `stock-count`, frontend em `features/stock-count` (já existe). Contador por empresa, como o `VD` do Sales, só para a execução: `CT-NNNN`. **(corrigido)** A rotina e o grupo **não têm código**: são identificados pelo nome, único por empresa. _(Revisada em 2026-11-24, na sessão de Figma: a primeira redação trazia também `RT-NNN` (rotina) e `GR-NNN` (grupo), propostas do agente por simetria com o `VD`; o usuário decidiu removê-los porque nenhuma tela, motivo ou vínculo cita esses códigos e o nome já é único. O `CT-NNNN` fica, pois é citado no motivo do ajuste de estoque e na contagem corretiva. As specs Stock-Count 01, 02 e 03 ainda citam `GR-NNN` e `RT-NNN` e serão revisadas.)_ | [A] |
| 19 | Frequências | Diária; semanal com dias escolhidos; quinzenal a cada 14 dias a partir de uma data âncora; mensal no dia escolhido, ou no último dia válido do mês quando o dia não existe | [A] _(Revisão 2026-12-21: rotinas, agenda e grupos de contagem saem da API e da operação, arquivados pela migração, sem apagar dados; Stock-Count 53)_ |
| 20 | Janela da agenda | As virtuais são calculadas 90 dias para trás (para derivar "não realizadas") e 30 para frente. Atraso conta por dia local, não por hora; o horário da rotina só ordena | [A] _(Revisão 2026-12-21: rotinas, agenda e grupos de contagem saem da API e da operação, arquivados pela migração, sem apagar dados; Stock-Count 53)_ |
| 21 | Exclusividade por insumo | Sem bloqueio. A tela avisa "este insumo também está em CT-NNNN aberta" _(Revista em 2026-11-30 pela [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md): continua sem bloqueio, mas a segunda contagem do mesmo insumo exige recontagem; decisão 109.)_ | [A] |
| 22 | Contagem avulsa | Seleciona todos os elegíveis, categorias, grupos ou itens. Elegível é insumo ativo (bruto, revenda ou semi-preparado). Exige ao menos um item e mostra o resumo deduplicado antes de abrir | [A] |
| 23 | Catálogo mudou durante a execução | Inativar o insumo ou mudar a unidade sinaliza o item; o admin conta ou exclui com justificativa. A parcela guarda o fator aplicado, então mudar o fator de fardo não reescreve medições. Renomear não afeta o snapshot | [A] |
| 24 | Exclusão excepcional | Só admin, com justificativa. Preserva o registro e aparece nos totais ("8/9, 1 excluído"). Execução com todos os itens excluídos não valida; só cancela | [A] |
| 25 | Cancelamento | Motivo obrigatório. Admin cancela qualquer uma; estoquista a própria. Preserva medições e eventos | [A] _(Revisão 2026-12-21: só o admin cancela, inclusive a contagem de que o estoquista é responsável; Stock-Count 51)_ |
| 26 | Duas abas do mesmo usuário | Campo de versão no item. Escrita desatualizada recebe `409 ITEM_VERSION_CONFLICT` e a tela recarrega o valor atual com aviso, sem tela de resolução (complementa a decisão 12) | [A] |
| 27 | Salvamento automático | Com atraso após digitar. Estados "Salvando", "Salvo" e "Erro ao salvar". Envio bloqueado com escrita pendente. Sem modo offline | [A] |
| 28 | Precisão e custo | Usa conversões e casas do Inventory (`to_base`, 4 casas). Quantidade não representável é recusada, sem arredondar em silêncio. Custo ausente aparece como "sem custo", nunca como zero | [A] |
| 29 | Fórmulas da divergência | Diferença = físico − saldo (na base). Percentual "não aplicável" se o esperado for 0. Faltas e sobras separadas e o líquido também. Acuracidade = itens sem divergência ÷ itens conferidos, sem tolerância e com a cobertura informada _(Revista em 2026-11-30 pela [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md): a acuracidade dá lugar ao "não explicado"; decisões 114, 116 e 118.)_ | [A] |
| 30 | Recontagem | Por item, com motivo e responsável. A nova rodada refaz todo o conjunto do item; as anteriores são preservadas e uma só é a válida. A causa da divergência é opcional na validação (pode ser "não identificada") | [A] |
| 31 | Contagem corretiva | Nova execução avulsa vinculada à original, com os mesmos itens pré-selecionados e editáveis | [A] |
| 32 | Visão Geral e histórico | _(Revisada em 2026-11-26, Stock-Count 14: na tela, "execução" passa a "contagem" e a aba **Contagens** vem antes de **Rotinas**, como aba padrão; identificadores e rotas continuam `execution`.)_ Os indicadores contam execuções (programadas hoje, em andamento, aguardando validação, concluídas no mês); atraso é condição, não estado. Histórico com filtros por período, responsável, situação e busca (rotina, grupo, insumo), paginado, sem exportação | [A] _(Revisão 2026-12-21: rotinas, agenda e grupos de contagem saem da API e da operação, arquivados pela migração, sem apagar dados; Stock-Count 53)_ |
| 33 | Auditoria | Tabela de eventos só de inserção: início, envio, reatribuição, exclusão, cancelamento, recontagem, validação e cancelamento de dia. _(Ampliada em 2026-11-25, na sessão de Figma: início e envio entram porque a trilha do resultado mostra "Contagem iniciada" e "Contagem enviada".)_ | [A] |
| 34 | Causa da divergência | Lista fechada de seis códigos, escolhida em um seletor na validação, opcional: `breakage` (Quebra), `waste` (Perda), `unlogged_consumption` (Consumo não lançado), `unlogged_entry` (Entrada não lançada), `count_error` (Erro de contagem) e `unidentified` (Não identificada). O código fica gravado; o rótulo é da tela. Substitui o texto livre previsto nas specs (revisão da decisão 30) _(Revista em 2026-11-30 pela [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md): saem "Entrada não lançada" e "Erro de contagem"; decisão 114.)_ | [A] confirmada pelo usuário em 2026-11-25 |
| 35 | Modalidade da rotina | A modalidade (cega ou aberta) de uma rotina **trava depois da primeira contagem iniciada**; trocar antes é livre. Evita misturar contagens cegas e abertas na mesma série | [Figma] |
| 36 | Insumo inativo no grupo | Ao salvar um grupo, qualquer insumo inativo na lista é recusado; a tela mostra "Insumo inativo: remova para salvar" (substitui a tolerância ao insumo já ligado da Stock-Count 02) | [Figma] |
| 37 | Formulários da rotina | O formulário mostra, antes de salvar, as próximas ocorrências e quantos insumos únicos e repetidos há nos grupos (`POST /routines/preview`), e lista os responsáveis possíveis (`GET /responsibles`). Sem lógica de calendário no frontend | [Figma] |

---

## 3. Consequências

| Decisão | O que muda |
|---------|------------|
| 1 e 2 | O módulo toca só o próprio código e o frontend de Movimentações. Sai do escopo o contrato novo de Inventory e Sales. Estados da execução: Programada, Rascunho, Em andamento, Aguardando validação, Concluída e Cancelada (sem `Estornada`) |
| 3 | Spec de frontend em Movimentações: parâmetros de URL que preenchem o painel |
| 4 | Conferência lê `GET /sales/status`; `roles` da rota `contagem` passa a admin e estoquista |
| 5 | Uma única tela de medição para bruto, revenda e semi-preparado. Cenários T09, T11 e T31 saem da V1 |
| 6 | Spec do Inventory com uma leitura do marcador por insumo. A rodada e o item ganham o estado "movimentado durante a contagem" (condição, não estado terminal) |
| 7 | Execução ganha o vínculo "corrige / corrigida por"; sem estado novo |
| 8 | Dois formatos de resposta da execução (cega e aberta), escolhidos no servidor pelo papel e pela modalidade |
| 9 | Coluna de fuso na rotina e na execução; datas previstas guardadas como data local + fuso |
| 10 | Restrição única (rotina, data prevista) na execução; endpoint de agenda calcula as virtuais numa janela de datas; "iniciar" e "cancelar dia" são as duas escritas que criam a linha |
| 11 | O contador "não realizadas" é calculado; a Visão Geral mostra no máximo uma atrasada por rotina |
| 12 | Escrita de medição exige ser o responsável efetivo; ação "assumir" do admin gera evento de reatribuição |
| 13 e 14 | `roles: ['admin','stockist']` na rota; atalho "Ajustar estoque" só em contagem Concluída |
| 15 a 33 | Detalhes de regra; entram nas specs pelo número |

### 3.1. Telas e estados para a sessão de Figma

| # | Tela | Conteúdo e estados |
|---|------|--------------------|
| 1 | **Visão Geral** | Quatro indicadores; abas Rotinas e Execuções; filtros combináveis e busca; "Nova rotina", "Nova contagem", "Gerenciar grupos" (admin). Atrasada com "+N não realizadas". Carregando, vazio e erro |
| 2 | **Grupos** | Lista com busca e categoria; criar e editar com seleção ordenada (alternativa acessível a arrastar); inativar |
| 3 | **Rotina** | Nome, instruções, responsável padrão, modalidade, frequência e fuso, grupos, total único de insumos; criar grupo sem perder o formulário |
| 4 | **Contagem avulsa** | Seleção por todos, categorias, grupos ou itens; resumo deduplicado; responsável e modalidade |
| 5 | **Detalhes da rotina e da execução** | Configuração, ocorrência prevista, responsável, histórico |
| 6 | **Progresso** | Geral e por grupo (deduplicado), excluídos, "movimentado durante a contagem", aviso de outra execução aberta, estado de salvamento, envio |
| 7 | **Medição** | Parcelas, unidade ou fardo, zero explícito, Salvando, Salvo e Erro, conflito `409`; versões cega e aberta |
| 8 | **Conferência e validação** | Esperado, físico, diferença e valor; faltas e sobras; aviso de vendas atrasadas; lotes só leitura; pedir recontagem, excluir item, validar |
| 9 | **Resultado e histórico** | Imutável; "Ajustar estoque"; "Contagem corretiva"; marcação "corrigida por CT-NNNN" |
| 10 | **Diálogos** | Cancelar contagem, cancelar dia, excluir item, assumir ou atribuir, pedir recontagem, validar |

Todas com carregando, vazio, erro e layout responsivo. Os papéis da decisão 13 definem o que cada perfil enxerga.

## 4. Endpoints e códigos de erro

Prefixo `/api/v1/stock-count`, `Cache-Control: no-store`, envelope e erros do `rules/api-contract.md`. Rotas preliminares: as specs fixam os corpos.

| Recurso | Rotas | Quem |
|---------|-------|------|
| Grupos | `GET/POST /groups`, `GET/PATCH /groups/{id}`, `PATCH /groups/{id}/status` | Leitura: admin e estoquista. Escrita: admin |
| Rotinas | `GET/POST /routines`, `GET/PATCH /routines/{id}`, `PATCH /routines/{id}/status` (pausar e retomar) | Leitura: admin e estoquista. Escrita: admin |
| Agenda e Visão Geral | `GET /overview` (indicadores), `GET /schedule` (ocorrências virtuais e gravadas na janela) | Admin e estoquista |
| Execução | `POST /executions` (avulsa), `POST /routines/{id}/occurrences` (iniciar), `POST /routines/{id}/occurrences/cancel` (cancelar o dia), `GET /executions`, `GET /executions/{id}`, `POST /executions/{id}/assign`, `/start`, `/submit`, `/cancel`, `/validate`, `POST /executions/{id}/corrections` | Conforme a matriz da decisão 13 |
| Itens | `PUT /executions/{id}/items/{item_id}/measurements` (conjunto de parcelas e `version`), `POST .../exclude`, `POST .../recount` | Responsável efetivo (medir); admin (excluir, recontar) |
| Resultado | `GET /executions/{id}/result` (formato cego ou aberto, escolhido no servidor) | Conforme as decisões 8 e 13 |

**Revisão (2026-11-25, depois do design aprovado):** as specs 01 a 06 receberam a Revisão 1 (sem código de rotina e de grupo, resultado do estoquista sem valores, causa em lista fechada, eventos `started` e `submitted`, `GET /responsibles`, `POST /routines/preview`, modalidade travada, lista de grupos e de execuções com os campos das telas). A lista de pendências do design está em [`figma/REVISOES-DAS-SPECS.md`](archive/figma/REVISOES-DAS-SPECS.md).

**Revisão (2026-11-24, ao escrever as specs de backend):** as rotas e os códigos acima são o ponto de partida; as specs [02](../../specs/stock-count/completed/SPEC-02-GROUPS-STOCK-COUNT.md) a [06](../../specs/stock-count/completed/SPEC-06-REVIEW-VALIDATION-STOCK-COUNT.md) fixam a versão final. Mudanças: `PUT .../measurements` virou `PATCH /executions/{id}/items/{item_id}` (a regra `api-contract.md` §2 só admite `PUT` no PIN); entram `POST /executions/preview`, `GET /executions/{id}/result` e `/result/summary`, `GET .../items/{item_id}/lots` e `/rounds`, `GET /executions/{id}/events`; `CANCEL_REASON_REQUIRED` sai (o schema responde `VALIDATION_ERROR`); entram `ITEM_*`, `RESULT_NOT_AVAILABLE`, `RECOUNT_*`, `MOVED_ITEMS_NOT_ACKNOWLEDGED`, `SELECTION_*`, `OCCURRENCE_*` e `RESPONSIBLE_INVALID`.

Erros previstos (código estável; a mensagem é texto de tela): `GROUP_NAME_TAKEN`, `GROUP_EMPTY`, `GROUP_ITEM_INACTIVE`, `ROUTINE_NAME_TAKEN`, `ROUTINE_NO_ACTIVE_GROUPS`, `ROUTINE_PAUSED`, `OCCURRENCE_INVALID_DATE`, `OCCURRENCE_BLOCKED_BY_OPEN` (decisão 11), `EXECUTION_NOT_FOUND`, `EXECUTION_STATUS_INVALID`, `NOT_RESPONSIBLE` (decisão 12), `SELECTION_EMPTY`, `ITEM_VERSION_CONFLICT` (409, decisão 26), `MEASUREMENT_INVALID` (unidade incompatível ou quantidade não representável), `ITEMS_PENDING` (envio com item sem medição), `ALL_ITEMS_EXCLUDED`, `CANCEL_REASON_REQUIRED`, `ALREADY_CORRECTED`. Acesso a outra empresa devolve `404`, como nos outros módulos.

## 5. Mapeamento das specs

Série única `stock-count` (decisão 2): uma branch, um commit por spec concluída, um PR para a `develop` no fim. **Ordem das 15 specs (revista em 2026-11-25, depois do design aprovado).** O backend (1 a 7) pode começar antes do frontend; o design foi aprovado em 2026-11-25 e as specs de frontend (8 a 15) já estão escritas.

| Ordem | Spec | Módulo | Camada | Conteúdo | Depende de |
|-------|------|--------|--------|----------|------------|
| 1 | Stock-Count 01 | `stock-count` | Backend | Fundação: models e migração, contador `CT`, constante de fuso, erros, dependências de papel, registro no `main.py` e no Alembic | — |
| 2 | Inventory 27 | `inventory` | Backend | Leitura do marcador do livro-razão por insumo no `public.py` (decisão 6), sem escrita nem `commit` | — |
| 3 | Stock-Count 02 | `stock-count` | Backend | Grupos (decisões 15, 16) | 1 |
| 4 | Stock-Count 03 | `stock-count` | Backend | Rotinas, frequências, agenda virtual, Visão Geral (decisões 9, 10, 11, 19, 20, 32) | 1, 3 |
| 5 | Stock-Count 04 | `stock-count` | Backend | Execução: avulsa, iniciar ocorrência, cancelar o dia, congelamento da composição, assumir, cancelar, eventos (decisões 12, 22, 24, 25, 33) | 4 |
| 6 | Stock-Count 05 | `stock-count` | Backend | Medição: parcelas, versão, exclusão, envio, referência e marcador (decisões 5, 6, 26, 27, 28) | 2, 5 |
| 7 | Stock-Count 06 | `stock-count` | Backend | Conferência, recontagem, validação, corretiva, resultado cego e aberto, histórico (decisões 7, 8, 29, 30, 31) | 6 |
| 8 | UI 17 | `components` | Frontend | `BaseProgress`, `BaseChipGroup` (seleção múltipla) e a variante tracejada do `BaseButton` (decisões 19 e 32) | — |
| 9 | Transactions 19 | `transactions` | Frontend | Atalho "Ajustar estoque": parâmetros de URL que preenchem o painel de Movimentações (decisões 3 e 14) | — |
| 10 | Stock-Count 07 | `stock-count` | Frontend | Base da feature, regra de acesso do módulo e Visão Geral (decisões 13, 32) | 4, 3 |
| 11 | Stock-Count 08 | `stock-count` | Frontend | Grupos: lista, criar e editar (decisões 15, 16, 36) | 3, 10 |
| 12 | Stock-Count 09 | `stock-count` | Frontend | Rotinas (criar, editar e detalhes) e contagem avulsa (decisões 9, 11, 17, 19, 22, 35, 37) | 4, 5, 8, 10, 11 |
| 13 | Stock-Count 10 | `stock-count` | Frontend | Progresso e medição, com salvamento automático (decisões 8, 12, 26, 27, 28) | 6, 8, 12 |
| 14 | Stock-Count 11 | `stock-count` | Frontend | Conferência, recontagem e validação (decisões 4, 6, 7, 29, 30, 34) | 7, 13 |
| 15 | Stock-Count 12 | `stock-count` | Frontend | Resultado, histórico e contagem corretiva (decisões 3, 7, 13, 14, 31, 33) | 9, 14 |

Componentes base novos que o Figma pedir entram como specs da série UI (`specs/components/`), não nas telas. O [roteiro](../../specs/stock-count/ROTEIRO-IMPLEMENTACAO.md) (ordem, pontos de atenção e a verificação final ponta a ponta) foi escrito em 2026-11-25; os casos de teste estão em cada spec.

## 6. Pontos pendentes

### 6.1. Abertos e resolvidos

| # | Ponto | Lote |
|---|-------|------|
| ~~P1~~ a ~~P4~~ | Fechados no Lote 2 (decisões 5 a 8) | 2 |
| ~~P5~~ | Fechado no Lote 3 (decisões 9 a 11) | 3 |
| ~~P6~~ | Fechado no Lote 4 (decisões 13 e 14) | 4 |
| ~~P7~~ | Decisões leves confirmadas em bloco (decisões 15 a 33) | — |
| ~~P8~~ | Nomes dos parâmetros do atalho e do marcador: fixados nas specs Transactions 19 e Inventory 27 | Specs |
| ~~P9~~ | Textos exatos das telas e componentes base novos: lidos dos frames aprovados e escritos nas specs 07 a 12 e na UI 17 | Figma |

### 6.1.1. Confirmações do usuário depois da revisão das specs (2026-11-25)

| # | Ponto | Resposta |
|---|-------|----------|
| 1 | Breadcrumb | **Títulos de rota estáticos** ("Editar Grupo", "Progresso"...); o nome e o código ficam no título da página. Título dinâmico no layout fica para uma spec futura da série UI |
| 2 | Causa da divergência | **Lista fechada de seis códigos** (decisão 34 confirmada) |
| 3 | Telas sem frame (menu da linha da rotina, diálogo de responsável ao iniciar, gaveta de rodadas, contagem corretiva) | **Aceito o desenho mínimo** escrito nas specs; ajustes na verificação visual |
| 4 | Aviso de vendas atrasadas | Quando `posted_until` é anterior ao dia anterior ao início da contagem |
| 5 | "Enviar contagem" do admin que não é o responsável | **Desabilitado**, com a dica "Assuma a contagem para enviar." |

### 6.2. O que mudou em relação à proposta v2

| Proposta v2 | No acordo |
|-------------|-----------|
| Aprovação com ajuste, conciliação de Sales e de lotes, estado `Estornada` | Fora da V1 (decisão 1); estado `Validada` = `Concluída` sem efeito no saldo |
| Barreira por versão de estoque (REV-01) | Sinal de qualidade (decisão 6) |
| Exclusividade por insumo (REV-02) | Aviso (decisão 21) |
| Medição por componente de lote (RF-06) | Total por insumo (decisão 5) |
| Revisão de medição alheia pelo admin | Admin assume a execução (decisão 12) |
| Cenários T06 a T12, T23, T27, T29 (estorno), T31 e T32 | Retirados com a conciliação |
| Cenários T04, T05, T15, T18, T21, T22 | Adaptados (decisões 6, 21, 12 e 26) |
| Demais cenários (T01 a T03, T13, T14, T16, T17, T19, T20, T24 a T26, T28, T30) | Mantidos |

## 7. Fora do escopo (registrado)

### 7.1. Conciliação automática (evolução futura)

Vira acordo novo se algum gatilho aparecer: admins pedindo "aplicar todos os ajustes" de uma contagem; média de ajustes manuais por contagem acima de N; necessidade de CMV real com vínculo formal entre ajuste e contagem. A proposta v2 §6 traz o ponto de partida (marco, conciliação de Sales, correção por lote, estorno) e os fatos F1 a F5 mostram o que cada contrato exigiria.

### 7.2. Adiado pela proposta v2 §10

Notificações e lembretes externos; exportação PDF e Excel; copiar link da execução; reinício integral com limpeza de medições; fornecedor como filtro; cozinheiro e aparelho operacional (PIN); distribuição de tarefas entre operadores; QR Code na conferência; contagem por local físico; tolerâncias configuráveis e análise avançada de acuracidade; relatório completo de CMV real; funcionamento offline.
