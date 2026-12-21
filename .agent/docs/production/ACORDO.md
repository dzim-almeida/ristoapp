# Acordo — `production` (produção de cozinha e ordens de produção)

_Última atualização: 2026-10-29 · Status: **fechado** (2026-10-29). Lotes de discussão 1 a 4 respondidos pelo usuário em 2026-10-29. Specs escritas em três lotes de revisão (decisão 36): lote 1 (Inventory 14, Transactions 11, Tech-spec 09) aprovado em 2026-10-29, com as quatro recomendações da entrega aceitas (decisão 38, Inventory 14 D1 a D3); lote 2 (Production 01 a 03) aprovado em 2026-10-29 com as seis recomendações da entrega aceitas; lote 3 (telas) aprovado em 2026-10-29, com Production 04 antes da Inventory 15 (o link para a OP precisa da rota); as tabelas seguem os frames (`480-2` e `480-868`), e só o bloco de reservas, o card de custos, a informação do cancelamento e os diálogos são layouts sem frame. Implementação não iniciada (pedido do usuário)._

> **Revisão (2026-11-30), aprovada pelo usuário e não implementada:** pela [ADR-002 da Contagem](../stock-count/adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) e pelo [acordo da contagem e da etiqueta](../stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md), a OP deixa de reservar, bloquear e baixar o bruto (decisões 4, 5 e 14), o lote nasce com o custo da ficha (decisão 21) e o cancelamento com perda vira perda declarada (decisão 16). Ver as decisões 84 e 88 a 93. O código segue o texto abaixo até a Production 20.

Registra o planejamento do módulo de produção: abertura, reserva, finalização e cancelamento de Ordens de Produção (OP) de sub-receitas, com baixa dos insumos e crédito do insumo semi-preparado no livro-razão. As specs vão citar as decisões pelo número.

**Lotes de discussão** (pedido do usuário: cada funcionalidade em separado, três opções com recomendação, melhorias e dúvidas):

| Lote | Tema | Situação |
|------|------|----------|
| 1 | Fundação: onde vive o código, granularidade da OP, fichas aceitas, reserva de saldo, sub-receita aninhada | Fechado em 2026-10-29 |
| 2 | Ciclo de vida: abertura por volume, código, finalização, cancelamento, perda, papéis | Fechado em 2026-10-29 |
| 3 | Custeio e livro-razão: custo real × teórico, extras do lote, tipos de lançamento, vínculo com a OP, estorno, valores na tela | Fechado em 2026-10-29 |
| 4 | Telas e impactos no estoque: lista, nova produção, detalhe, modais sem frame, textos, reservado no estoque, divisão em specs | Fechado em 2026-10-29 |

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| `RistoApp · Módulo de Produção de Cozinha e Ordens de Produção (OP).md` (2026-10-29; removido do repositório em 2026-12-21) | Documento de visão: escopo, ciclo de vida (PENDENTE, FINALIZADO, CANCELADO), reserva de saldo, zero edição, zero estorno físico, perda culposa, rendimento e custeio, evoluções futuras |
| Figma (`figma/LINKS.md`) | `Visão Geral de Produção` (`480-538`), `Nova Produção - Seleção de Preparos` (`480-286`), `Ordem de Produção #OP-2026-084` (`480-2`), `Produção de Molho de Tomate Rústico` (`480-868`). Lidos pelos SVGs versionados renderizados no Chromium (`_shared/learn/2026-10-13-figma-screenshot-blocked-render-svg.md`) |
| [`../../inventory/SUMMARY.md`](../inventory/SUMMARY.md), [`../../transactions/SUMMARY.md`](../transactions/SUMMARY.md), [`../../tech-spec/SUMMARY.md`](../tech-spec/SUMMARY.md), [`../../tech-spec/ACORDO.md`](../tech-spec/ACORDO.md) | O que estoque, motor de movimentações e fichas técnicas já entregam |
| Código | `inventory/database/model.py` (`MovementType`, `StockMovement`), `inventory/services/ledger.py`, `inventory/services/movements.py`, `inventory/public.py`, `inventory/dependencies.py`, `recipes/database/model.py`, `recipes/public.py`, `recipes/dependencies.py`, `frontend/src/features/*/route.ts` |

### 1.2. Fatos do sistema que moldam as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | O "Estoque de Produção" do documento já existe como **insumo semi-preparado** (`kind = semi_prepared`), na mesma tabela `inventory_items` e no mesmo livro-razão do insumo bruto. A separação é lógica, pelo `kind`; não há depósito nem local de estoque | Inventory 11; tech-spec decisões 3 e 37 |
| F2 | Toda sub-receita tem um insumo semi-preparado 1:1 (`recipes.inventory_item_id`). A ficha guarda rendimento (`yield_quantity`, `yield_unit`, `yield_base`), porções e, na composição, a quantidade bruta na base (`gross_base`), que a ficha já marca como "custo e futura baixa" | `recipes/database/model.py` |
| F3 | A composição pode conter outro insumo semi-preparado (árvore de até 5 níveis) | tech-spec decisões 3, 4 e 15 |
| F4 | O livro-razão já aceita `production_use` (hoje é a "Saída" manual) e `waste` (Perda); não há tipo para a **entrada** de produção. As colunas `lot_id` e `device_id` existem e estão vazias. `reason` é texto livre. Linha nova só por `ledger.append`, com o insumo travado; `CHECK balance_after >= 0` | `MovementType`, `StockMovement`, `services/ledger.py` |
| F5 | Entrada por compra de insumo semi-preparado é recusada (`SEMI_PREPARED_PURCHASE_NOT_ALLOWED`): hoje ele só ganha saldo pelo saldo inicial da sub-receita ou por Ajuste. A produção será a primeira entrada "normal" dele | tech-spec decisão 9 |
| F6 | Saída, Perda e Ajuste manuais conferem só o saldo físico (`INSUFFICIENT_STOCK`) e recusam insumo inativo (`ITEM_INACTIVE`); não existe conceito de reserva | `services/movements.py` |
| F7 | Entre módulos, só pelo `public.py` do outro, num sentido só. O `inventory/public.py` não expõe escrita no livro-razão nem leitura de saldo para baixa; o `recipes/public.py` está vazio | `rules/backend-architecture.md` §4; `inventory/public.py`; `recipes/public.py` |
| F8 | O cozinheiro hoje não escreve nada: estoque, movimentações e fichas são de admin e estoquista (`InventoryWriterContext`, `RecipeWriterContext`). O cozinheiro não vê valores em R$ | `inventory/dependencies.py`, `recipes/dependencies.py`; inventory decisão 16 |
| F9 | Custo médio móvel é o único critério do estoque (ADR-001 do `inventory`). A tech-spec decisão 10 previa: "na fase seguinte, cada ordem de produção dá entrada pelo **teórico** do dia" | Inventory 09; tech-spec decisão 10 |
| F10 | O custo teórico da sub-receita inclui mão de obra do lote e perdas (`labor_cost`, `losses_cost`): custo repassado = consolidado ÷ rendimento | tech-spec decisões 20 e 21 |
| F11 | "Contagem" é só a tela marcadora da NAV-01 (`features/stock-count/`), sem backend | `frontend/src/features/stock-count/` |
| F12 | Menu atual (ordem): Painel 10, Estoque 20, Fichas Técnicas 25, Movimentações 30 (só admin e estoquista), Contagem 40, Compras 50, Configurações 60. O Figma põe "Produções" entre Ficha Técnica e Movimentações | `features/*/route.ts`; Figma `480-538` |
| F13 | Não há fuso horário por empresa no backend. Os cards por período de Movimentações recebem o início e o fim do período (`created_from`, `created_to`) calculados pelo navegador | `inventory/schemas/movements.py`; `repository.py` |

### 1.3. Divergências entre o documento, o Figma e o sistema

| # | Divergência | Lote |
|---|-------------|------|
| V1 | Documento: uma OP = uma ficha. Figma: a OP é um cabeçalho com várias fichas ("Pedidos Atuais", "2 receitas selecionadas"); a lista repete `#OP-2026-084` em duas linhas e o detalhe de cada ficha diz "Parte da #OP-2026-084", com Cancelar e Concluir por ficha | 1 |
| V2 | Documento: OP só de sub-receita. Figma: "Prato Principal • Lasanha Bolonhesa Clássica" na OP e busca por "pratos finalizados" | 1 |
| V3 | Documento: PENDENTE, FINALIZADO, CANCELADO. Figma: selo "CONFIRMADA" no cabeçalho da OP, "Pendente" e "Concluído" na lista | 2 |
| V4 | Documento: criação bloqueada sem saldo livre. Figma: OP já criada com "ESTOQUE PARCIAL" e "EM FALTA"; selos "Insumos validados em estoque" e "Insumos disponíveis em estoque" | 1 e 2 |
| V5 | Documento: lotes, etiquetas e impressão fora. Figma: "Impressora: Conectado", "HARDWARE CONECTADO: TP-80 TH", busca por "lote", "registro do lote" | 4 |
| V6 | Documento §1.2: "Especificação de telas e interface da cozinha" fora do escopo. Figma: quatro frames prontos | 1 (dúvida) |
| V7 | Sem frame para: conclusão (rendimento real), cancelar, registrar perda, filtros avançados | 4 |
| V8 | Detalhe da OP com "Voltar para Estoque"; ponto decimal ("15.0 L", "0.75 kg"); "Concluído" × FINALIZADO; card "Concluídas hoje" | 4 |
| V9 | Documento §4.2: entrada do semi-preparado pelo custo **real** dos insumos baixados (custo médio) ÷ rendimento real. Tech-spec decisão 10: entrada pelo custo **teórico** do dia | 3 |
| V10 | Documento §1.2: rateio de custos indiretos (mão de obra, gás) fora. A ficha da sub-receita tem mão de obra e perdas do lote no custo teórico (F10) | 3 |
| V11 | Documento §3.1 pede justificativa no "Cancelar (insumos não usados)"; §2.3 só pede justificativa no "Registrar perda" | 2 |
| V12 | Documento §2.1: o estoquista vê o saldo reservado na contagem; a Contagem não existe (F11) | 4 |

---

## 2. Decisões

### A. Premissas (lote 1, decisão do usuário em 2026-10-29)

| # | Decisão |
|---|---------|
| 7 | **Telas entram nesta série** (P1, V6), apesar do §1.2 do documento. Layouts sem frame (concluir, cancelar, registrar perda) são propostos nas specs de tela. |
| 8 | **Hierarquia de fontes** (P2): o documento de visão vence nas regras de negócio; o Figma vence no layout. O layout ainda vai receber acréscimos, discutidos passo a passo com o usuário. **(Nota de 2026-12-21):** o documento de visão (`anexos/`) foi removido do repositório; as regras de negócio que ele trazia ficam como registradas nas decisões deste acordo e no [README](./README.md) do módulo. |
| 9 | **Estoque de Produção = insumo semi-preparado** (P3, F1): mesma tabela e mesmo livro-razão, separado pelo `kind`. Sem depósito ou local de estoque. "Estoque Seco" = insumo bruto. |

### B. Arquitetura e modelo da OP (lote 1)

| # | Decisão |
|---|---------|
| 1 | **Módulo novo `production`.** Backend em `src/modules/production/` (rotas em `/api/v1/production`), frontend em `features/production/` (rota `/producao`). Usa o estoque e as fichas só pelos `public.py` deles (funções novas nos dois, em specs desses módulos). Nem o `inventory` nem o `recipes` importam o `production`. Descartados: código no `recipes` (mistura cadastro com operação) e no `inventory` (o estoque passaria a conhecer as fichas). |
| 2 | **Uma OP por ficha, com seleção múltipla na abertura.** A Nova Produção aceita várias fichas e cria uma OP por ficha, cada uma com código próprio, numa única transação: ou todas são criadas ou nenhuma (melhoria aceita). O frame consolidado `Ordem de Produção #OP-2026-084` (`480-2`) sai; o frame por ficha (`480-868`) vira o detalhe da OP. Descartados: OP com várias fichas e status derivado (código compartilhado, OP meio concluída) e uma ficha por tela. |
| 3 | **Só sub-receita ativa abre OP** (V2). O Prato Final do Figma é sobra de design: não tem insumo para receber o crédito e o documento o exclui. |
| 4 | **Reserva no `inventory`.** Tabela de reservas no estoque (insumo, quantidade na base, referência textual da OP, situação), escrita só pelo `inventory/public.py` (reservar, liberar, consumir). Saldo livre = saldo físico − reservas ativas. O estoque mostra "Reservado" e "Livre" no detalhe do insumo e no modal de movimentação (melhoria aceita). Descartados: reserva calculada só no `production` (o estoque não a enxerga) e contador no insumo (deriva). |
| 5 | **Movimentação manual × reserva:** a Saída manual acima do saldo livre é recusada ("Só 5 kg livres; 45 kg reservados pela OP-2026-084"); Perda e Ajuste nunca são barrados pela reserva, porque registram fatos físicos, e o modal avisa quando o físico fica abaixo do reservado. Descartados: só avisar (a falta aparece só na conclusão) e bloquear os três (o estoque deixaria de refletir perdas e contagens reais). **Revisada em 2026-11-04 pela decisão 62 do [acordo da parte 3](ACORDO-LOTES.md):** Saída, Ajuste e Perda manuais não tiram do estoque Separado do semi-preparado. |
| 6 | **Insumo semi-preparado na composição baixa só no primeiro nível**: sai do saldo dele no Estoque de Produção, que precisa ter sido produzido antes. A árvore não é descida. Atalho "Abrir OP do semi-preparado em falta" registrado como melhoria futura. |
| 10 | **Prévia consolidada dos insumos na Nova Produção** (melhoria aceita): antes de confirmar, tabela com insumo, quantidade necessária, saldo livre e status, somando as fichas selecionadas. É a tabela "Insumos" do frame `480-2` levada para a abertura. |
| 11 | **O cozinheiro abre e conclui OPs** (decisão do usuário). É a primeira escrita do papel `cook` no sistema; ele continua sem ver valores em R$. Demais ações na decisão 17. |

### C. Ciclo de vida da OP (lote 2, fechado em 2026-10-29)

Fechado pelo documento, sem opções: a OP guarda cópia da composição e do rendimento teórico na abertura (editar a ficha depois não muda a OP); a conclusão é atômica (baixa, consumo da reserva, crédito do semi-preparado e custo médio numa transação); toda ação grava o usuário logado; o Δ% de rendimento é gravado e não bloqueia; quantidade necessária = bruta da ficha × (volume ÷ rendimento da ficha), arredondada pela decisão 38.

| # | Decisão |
|---|---------|
| 12 | **Abertura só por volume** (decisão do usuário): o operador informa o volume desejado na unidade de controle da ficha (kg, L ou un), até 3 casas, > 0. **Nenhuma lógica de batelada** na API nem na tela: sai o "5× a ficha base de 3,0 L" do Figma. A proporção volume ÷ rendimento existe só no cálculo das quantidades. |
| 13 | **Código `OP-AAAA-NNN`** por empresa, numeração recomeçando a cada ano, mínimo 3 dígitos, nunca reaproveitada, gerada na criação na mesma transação. |
| 14 | **Conclusão com insumo em falta é bloqueada**, com a lista dos insumos e quanto falta; o detalhe da OP mostra "EM FALTA" ao vivo. **Confirmação de desvio** (melhoria aceita): se \|Δ%\| > 20%, a tela pede confirmação antes de concluir, sem bloquear. **Rendimento muito abaixo do previsto** (decisão do usuário): a OP concluída com Δ% < −20% ganha um selo visível na tabela da Visão Geral de Produção, que passa a ter as colunas **previsto** e **rendido**. |
| 15 | **Cancelar (insumos não usados) exige justificativa** de no mínimo 10 caracteres (V11). |
| 16 | **Registrar perda:** categorias fixas Queima, Contaminação, Erro de Pesagem e Outro, todas com justificativa de 10+ caracteres. A OP fica com um status só, **Cancelada**, com o selo "Com perda" quando houve perda. Perda parcial não existe: queimou metade e sobrou metade aproveitável é conclusão com rendimento menor. |
| 17 | **Todos os papéis abrem, concluem, cancelam e registram perda**, sem autenticação extra; o autor fica gravado. **O autor da OP aparece na tabela da Visão Geral de Produção**, como o responsável na tabela de Movimentações (decisão do usuário). O cozinheiro continua sem valores em R$. |
| 18 | **OP pendente esquecida:** nada automático. O card "Ordens pendentes" e a linha da OP mostram há quanto tempo ela está aberta. |
| 19 | **Sub-receita inativada com OP pendente** (D1): a OP aberta segue e pode ser concluída; a ficha inativa só some da busca de novas OPs. |
| 20 | **Insumo inativado com reserva ativa** (D2): a OP conclui normalmente; a baixa da OP não passa pela trava de insumo inativo das movimentações manuais. |

### D. Custeio e livro-razão (lote 3, fechado em 2026-10-29)

| # | Decisão |
|---|---------|
| 21 | **Entrada do semi-preparado pelo custo real** (V9, documento §4.2): Σ (quantidade baixada × custo médio do insumo no momento) ÷ rendimento real; o custo médio do semi-preparado segue a fórmula do §4.3 (a mesma do livro-razão). A OP grava também o **custo teórico** da ficha no momento da conclusão, para o relatório futuro de CMV real × teórico. A decisão 10 do `tech-spec` ganha nota de revisão ("entrada pelo teórico do dia" substituída pelo custo real). |
| 22 | **Mão de obra e perdas do lote da ficha ficam fora da OP** (V10): o custo real é só de insumos. O custo médio do semi-preparado fica abaixo do teórico da ficha quando ela tem mão de obra; o Prato Final continua usando o teórico da sub-receita (com a mão de obra). |
| 23 | **Tipos de lançamento:** a baixa da OP é Saída (`production_use`); a perda culposa é Perda (`waste`), com motivo "Perda culposa · <categoria>: <justificativa>"; a entrada do semi-preparado ganha o tipo novo **Entrada de produção** (`production_output`). A categoria da perda fica estruturada na OP. |
| 24 | **Referência no lançamento:** campo novo de texto no livro-razão com o código da OP (ex.: `OP-2026-084`). Movimentações mostra o código com link para a OP e a busca acha pelo código. O estoque não conhece o módulo de produção. |
| 25 | **Lançamento gerado por OP não pode ser estornado** em Movimentações (zero edição). Correção por Ajuste do semi-preparado. "Desfazer conclusão" da OP inteira fica como evolução futura. |
| 26 | **Valores em R$ só no detalhe da OP**, para admin e estoquista: custo real total, custo real por unidade de controle e custo teórico ao lado. A Visão Geral de Produção não tem valores. O cozinheiro recebe `null`. |
| 27 | **Filtro "Origem: Produção"** no histórico de Movimentações (melhoria aceita): lançamentos com referência de OP. |
| 28 | **Entrada manual (compra) de semi-preparado continua proibida** (D3): OP e Ajuste são os únicos caminhos de entrada. |

O selo de rendimento baixo da decisão 14 é só para Δ% < −20% (D4, decisão do usuário); a confirmação na conclusão cobre os dois lados.

### E. Telas e impactos no estoque (lote 4, fechado em 2026-10-29)

Sobras do Figma que saem (decisão 8): "Impressora: Conectado", "HARDWARE CONECTADO: TP-80 TH", "PRODUCTION ENGINE V2.1.2", "lote" na busca e em "registro do lote", selo "CONFIRMADA", "5× a ficha base" (decisão 12), frame consolidado da OP (decisão 2) e Prato Final (decisão 3). "Voltar para Estoque" vira "Voltar para Produções"; vírgula decimal em toda a tela (V8). O Figma não recebe frames novos (D6): os layouts sem frame (diálogos de concluir e cancelar, prévia consolidada, reservado no estoque) são propostos nas specs de tela (decisão 7).

| # | Decisão |
|---|---------|
| 29 | **Menu e breadcrumb "Produções"**, rota `/producao`, entre Fichas Técnicas e Movimentações (`order: 27`), para todos os papéis. |
| 30 | **Status na tela: Pendente · Concluída · Cancelada**, com os selos "Com perda" (decisão 16) e "Rendimento baixo" (decisão 14). No código: `pending`, `completed`, `cancelled`. |
| 31 | **Cards da Visão Geral: Ordens pendentes (agora) · Concluídas hoje · Canceladas hoje.** "Hoje" pelo fuso do navegador, que envia início e fim do dia, como os cards de Movimentações (F13). |
| 32 | **Tabela da Visão Geral:** Código / Data · Ficha técnica · Previsto · Rendido ("—" se pendente ou cancelada) · Status (selos e "aberta há N dias" na pendente) · Usuário (autor) · Ações ("Ver detalhes"; na pendente, também "Concluir produção" e "Cancelar produção"). Ordem: pendentes primeiro, depois a mais recente. **Filtros:** busca por ficha ou código da OP e select de Status, guardados na URL; o funil do Figma sai. Rodapé "Exibindo 1 a 6 de 18 ordens". |
| 33 | **Nova Produção:** busca de sub-receitas ativas; card por ficha com o campo de volume (preenchido com o rendimento da ficha) e o selo ao vivo ("Insumos validados em estoque" · "Insumos em falta"); prévia consolidada (decisão 10) entre "Pedidos" e "Responsável"; o chip do código sai (o código só existe depois de criar). Ao confirmar, volta para a Visão Geral com o aviso "N ordens criadas: OP-…". |
| 34 | **Detalhe da OP** (frame `480-868`): cabeçalho com nome, código, data e autor; cards "Rendimento esperado" e ficha técnica com link; card de custo para admin e estoquista (decisão 26); tabela de insumos (necessário, saldo, Disponível · Parcial · Em falta). Concluída ou cancelada: só leitura, com quantidade baixada, rendido e Δ%, ou categoria e justificativa. **"Cancelar produção"** abre um diálogo com dois cartões (`BaseOptionCardGroup`): "Insumos não usados" (justificativa) ou "Houve perda" (categoria e justificativa). **"Concluir produção"** abre um diálogo com "Rendimento real" na unidade da ficha, previsto ao lado e Δ% ao vivo; acima de ±20%, aviso amarelo e botão "Concluir mesmo assim" (decisão 14). |
| 35 | **Reservado e Livre no estoque:** no detalhe do insumo e no modal de movimentação (decisão 4), com a lista das OPs que reservam o insumo e link para cada uma ("Reservado por OP-2026-084 · 45 kg"). A Visão Geral de Estoque não muda. A Contagem, quando for construída, mostra o reservado (V12). |
| 36 | **Uma série na `feat/production`**, um commit por spec concluída, um PR para a `develop` no fim (`AGENT.md` §7). Specs escritas em três lotes de revisão (§5). |
| 37 | **O cozinheiro continua sem Movimentações** (D5): o link "Ver lançamentos" do detalhe da OP aparece só para admin e estoquista. |

### F. Revisão do lote 1 das specs (decisão do usuário em 2026-10-29)

| # | Decisão |
|---|---------|
| 38 | **Arredondamento das quantidades da OP** (P6; **(corrigido)** o "4 casas na base" do parágrafo do lote 2): necessário = bruta da ficha × volume ÷ rendimento, na base, arredondado meio para cima no inteiro em g e ml (mínimo 1) e em 3 casas em un (mínimo 0,001). Mesma regra de exatidão do livro-razão (Transactions, decisão 22). Aceitos junto: a referência guarda id e código da OP (refina a 24; Inventory 14 D1), insumo com reserva deixa de ser recém-criado (Inventory 14 D3) e o estorno de Entrada não confere o livre (Inventory 14 D2). |

## 3. Consequências

- **Telas novas:** Visão Geral de Produção (`/producao`), Nova Produção, detalhe da OP com os diálogos de concluir e cancelar. Menu ganha "Produções".
- **Telas que mudam:** detalhe do insumo (reservado, livre e OPs que reservam), modal de movimentação (livre e aviso de reserva; Saída recusada acima do livre), histórico de Movimentações (tipo "Entrada de produção", código da OP com link, filtro "Origem: Produção", estorno indisponível nas linhas de OP).
- **Dados:** tabela de reservas no `inventory`; campo de referência e tipo `production_output` no livro-razão; tabelas novas do `production` (ordens, insumos copiados da ficha, contador de código por empresa e ano).
- **Livro-razão:** a conclusão grava, numa transação, uma Saída por insumo, uma Entrada de produção do semi-preparado e consome as reservas; a perda grava uma Perda por insumo e consome as reservas; o cancelamento sem uso só libera as reservas.
- **Papéis:** primeira escrita do cozinheiro no sistema (abrir, concluir, cancelar e registrar perda).
- **Outros acordos:** a decisão 10 do `tech-spec` recebe nota de revisão (decisão 21).

## 4. Endpoints e códigos de erro

### 4.1. `inventory` (prefixo `/api/v1/inventory`)

| Mudança | Spec |
|---------|------|
| `ItemOut` ganha `reserved_quantity`, `free_quantity` e a lista de reservas ativas (código da OP e quantidade) | Inventory 14 |
| `POST /movements` Saída acima do saldo livre → `409 INSUFFICIENT_FREE_STOCK` (Perda e Ajuste nunca, decisão 5) | Inventory 14 |
| `inventory/public.py`: reservar, liberar e consumir reservas; baixa, entrada de produção e perda pela OP; saldo livre em lote | Inventory 14 (reservas), Transactions 11 (lançamentos) |
| Tipo `production_output`; `MovementOut` ganha `reference`; `GET /movements?origin=production` e busca pelo código da OP | Transactions 11 |
| `POST /movements/{movement_id}/reversal` de lançamento de OP → `409 PRODUCTION_MOVEMENT_NOT_REVERSIBLE` | Transactions 11 |

### 4.2. `recipes`

| Mudança | Spec |
|---------|------|
| `recipes/public.py`: ficha para a OP (sub-receita ativa, rendimento, composição na base, insumo semi-preparado) e custo teórico por unidade | Tech-spec 09 |
| A busca da Nova Produção usa a rota existente `GET /api/v1/recipes/recipes?recipe_type=sub_recipe&status=active` (todos os papéis) | — |

### 4.3. `production` (prefixo `/api/v1/production`, `Cache-Control: no-store`)

| Método e rota | Papéis | Spec |
|---------------|--------|------|
| `POST /orders/preview` (prévia consolidada de uma seleção) | todos | Production 01 |
| `POST /orders` (cria uma OP por ficha da seleção, tudo ou nada) | todos | Production 01 |
| `POST /orders/{order_id}/completion` | todos | Production 02 |
| `POST /orders/{order_id}/cancellation` (`unused` ou `loss`) | todos | Production 02 |
| `GET /orders` (`search`, `status`, paginação) | todos | Production 03 |
| `GET /orders/summary` (`day_from`, `day_to`) | todos | Production 03 |
| `GET /orders/{order_id}` (valores `null` para o cozinheiro) | todos | Production 03 |

### 4.4. Códigos de erro previstos

| Código | Status | Quando |
|--------|--------|--------|
| `INSUFFICIENT_FREE_STOCK` | 409 | Saída manual acima do livre; abertura de OP sem saldo livre (com a lista dos insumos) |
| `INSUFFICIENT_STOCK` | 409 | Conclusão com saldo físico menor que o necessário (com a lista dos insumos; decisão 14) |
| `PRODUCTION_MOVEMENT_NOT_REVERSIBLE` | 409 | Estorno de lançamento gerado por OP |
| `ORDER_NOT_FOUND` | 404 | OP de outra empresa ou inexistente |
| `ORDER_NOT_PENDING` | 409 | Concluir ou cancelar OP já concluída ou cancelada (inclusive em corrida) |
| `RECIPE_NOT_FOUND`, `RECIPE_NOT_SUB_RECIPE`, `RECIPE_INACTIVE`, `DUPLICATE_RECIPE` | 404 · 422 · 422 · 422 | Seleção da abertura |

Validações de campo (volume e rendimento > 0 com até 3 casas, justificativa de 10 a 500 caracteres, categoria obrigatória na perda) seguem o `422` padrão.

## 5. Mapeamento das specs

A série cruza módulos: as specs ficam na pasta de cada módulo. Ordem e passos no [roteiro](../../specs/production/ROTEIRO-IMPLEMENTACAO.md).

| Lote | Ordem | Spec | Camada | Conteúdo | Depende de |
|------|-------|------|--------|----------|------------|
| 1 | 1 | Inventory 14 | Backend | Tabela de reservas, saldo livre no insumo, Saída barrada pela reserva, reservas no `public.py` | Inventory 12, Transactions 02 |
| 1 | 2 | Transactions 11 | Backend | Tipo `production_output`, referência no livro-razão, estorno recusado, filtro de origem, baixa, entrada e perda pelo `public.py` | Inventory 14 |
| 1 | 3 | Tech-spec 09 | Backend | `recipes/public.py` com a ficha para a OP e o custo teórico | Tech-spec 04 |
| 2 | 4 | Production 01 | Backend | Módulo `production`, tabelas, código `OP-AAAA-NNN`, prévia e abertura em lote com reserva | Inventory 14, Tech-spec 09 |
| 2 | 5 | Production 02 | Backend | Concluir (custo real, Δ%, teórico gravado), cancelar sem uso e registrar perda | Production 01, Transactions 11 |
| 2 | 6 | Production 03 | Backend | Lista, filtros, cards e detalhe | Production 02 |
| 3 | 7 | Production 04 | Frontend | Menu, rota e Visão Geral de Produção | Production 03 |
| 3 | 8 | Inventory 15 | Frontend | Reservado, livre e OPs no detalhe do insumo | Inventory 14, Production 04 (rota da OP) |
| 3 | 9 | Transactions 12 | Frontend | Modal com livre e aviso; tipo novo, código da OP com link, origem e estorno indisponível no histórico | Transactions 11, Production 04 (rota da OP) |
| 3 | 10 | Production 05 | Frontend | Nova Produção com prévia consolidada | Production 01, Production 04 |
| 3 | 11 | Production 06 | Frontend | Detalhe da OP e diálogos de concluir e cancelar | Production 02, Production 03, Production 05 |

Nenhum componente base novo previsto: tabela, cards, diálogos, cartões de opção, combobox e campo decimal já existem.

## 6. Pontos pendentes

| # | Ponto | Onde fecha |
|---|-------|------------|
| ~~P1~~ | ~~Telas entram nesta série?~~ Sim (decisão 7) | — |
| ~~P2~~ | ~~Documento × Figma?~~ Documento na regra, Figma no layout (decisão 8) | — |
| ~~P3~~ | ~~Estoque de Produção = insumo semi-preparado?~~ Sim (decisão 9) | — |
| ~~P4~~ | ~~Movimentação manual × reserva~~ Fechado em 2026-10-29 (decisão 5) | — |
| ~~P5~~ | ~~Cards de Movimentações com a Entrada de produção~~ Fechado na Transactions 11 D4: fora dos cards, só no histórico | — |
| ~~P6~~ | ~~Arredondamento das quantidades da OP~~ Fechado em 2026-10-29 (decisão 38) | — |

## 7. Fora do escopo (registrado)

- Lotes e PVPS, validade sanitária, etiquetagem térmica e impressora, PIN de segurança, trava de tolerância de rendimento (documento §5).
- OP de Prato Final do cardápio, reversão física de insumos à despensa, rateio de custos indiretos (documento §1.2).
- OP com várias fichas sob o mesmo código (decisão 2).
- Atalho "Abrir OP do semi-preparado em falta" e produção em cascata (decisão 6).
- Bateladas (decisão 12).
- Cancelamento automático de OP pendente (decisão 18).
- Categorias de perda cadastráveis (decisão 16).
- Mão de obra e perdas do lote no custo da OP (decisão 22).
- "Desfazer conclusão" de OP (decisão 25).
- Selo de rendimento muito acima do previsto (decisão 14, D4).
- Filtros de período, usuário e ficha na Visão Geral de Produção (decisão 32); coluna "Reservado" na Visão Geral de Estoque (decisão 35).
- Contagem de estoque com o reservado (V12): fica para o módulo de contagem.
