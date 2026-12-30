# Acordo — `tech-spec` (fichas técnicas, Fase 2)

_Última atualização: 2026-10-22 · Status: **fechado** (2026-10-21). Specs escritas em lotes de revisão (decisão 34): lote 1 aprovado em 2026-10-21; lotes 2 e 3 aprovados em 2026-10-22. **Revisão do lote 1 (2026-10-21, decisão do usuário):** decisões 26 e 27 corrigidas (filtros simples no padrão das tabelas existentes); P4 fechado. **Revisão do lote 3 (2026-10-22, decisão do usuário):** decisões 29, 30, 39 e 40 confirmadas (40 com cartões no lugar do rádio, sem a UI-08); decisão 41 (nomes dos tipos de insumo: insumo bruto e insumo semi-preparado, também no código); P6 e P7 fechados._

Registra o planejamento do módulo de fichas técnicas: cadastro de Prato Final e Sub-receita, composição (BOM), custeio e painel. As specs citam as decisões pelo número. O funcionamento do módulo está no [documento do módulo](./README.md).

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| `RistoApp — Fase 2 Módulo de Fichas Técnicas.pdf` (arquivo removido; 2026-10-21, 14 páginas) | Plano do time: escopo, conceitos, painel, cadastro, composição e FC, sub-receita como insumo, custeio, modelagem BOM, permissões, impactos no estoque, decisões D1–D9 e pontos em aberto |
| Figma ([`figma/LINKS.md`](./figma/LINKS.md)) | `Visão Geral Fichas Técnicas` (`398-1472`), `Cadastro de Ficha Técnica - Com Dados Financeiros` (`398-493`) e `Cadastro de Sub-produto - Com Dados Financeiros` (`401-2189`). Lidos pelo Figma MCP (`get_metadata` dos três frames, `get_design_context` do painel) e pelos SVGs versionados renderizados no Chromium |
| [`../inventory/SUMMARY.md`](../inventory/SUMMARY.md) e [`../transactions/SUMMARY.md`](../transactions/SUMMARY.md) | O que o estoque e o motor de movimentações já entregam |
| Código | `inventory/database/model.py`, `repository.py` (`get_stock_snapshots`, `list_items`, `list_item_states`), `services/items.py`, `services/movements.py`, `services/packages.py`, `schemas/items.py`, `schemas/categories.py`, `routers/`, `errors.py`, `units.py`, `normalization.py`; `auth/public.py`; `main.py`; `tests/test_architecture.py`; `frontend/src/shared/components/` |

### 1.2. Fatos do sistema que moldaram as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | O `inventory` não tem `public.py`. Entre módulos só se importa o `public.py` do outro, e num sentido só; o teste de arquitetura barra o resto | `rules/backend-architecture.md` §4; `tests/test_architecture.py` |
| F2 | Insumo: nome único por empresa (normalizado, sem acento), unidade base `g`/`ml`/`un` com unidade de exibição da mesma grandeza, mínimo e máximo obrigatórios (`max_stock > min_stock`) | `InventoryItem` |
| F3 | Custo médio móvel é o único critério de custo (ADR-001 do `inventory`). Saldo e custo médio vêm da última linha do livro-razão, lidos em lote por `repository.get_stock_snapshots` | Inventory 09; Transactions 01 |
| F4 | Toda linha do livro-razão entra por `ledger.append`, com o insumo travado. O saldo inicial já existe (`add_initial_balance`). O tipo `production_use` já é aceito | `services/ledger.py`, `services/items.py`, `MovementType` |
| F5 | Conversão de unidades só dentro da grandeza (kg ↔ g, L ↔ ml); entre grandezas, só por fardo | `units.py`; decisão 9 do `inventory` |
| F6 | Papéis `admin`, `stockist`, `cook`. O cozinheiro não vê valores em R$ (`can_view_costs`). Categorias de insumo: escrita só do admin | Decisão 16 do `inventory` |
| F7 | Não há tabela de configurações por empresa, armazenamento de arquivos, fila ou worker, nem biblioteca de XLSX | `backend/pyproject.toml`; `src/core/` |
| F8 | `create_item` faz `commit` dentro do caso de uso; funções de um `public.py` nunca fazem `commit` | `services/items.py`; `auth/public.py` |
| F9 | Respostas sensíveis recebem `Cache-Control: no-store` por prefixo de rota | `main.py` (`NO_STORE_PREFIXES`) |
| F10 | Menu atual: Painel, Estoque, Movimentações, Contagem, Compras, Configurações. O Figma acrescenta "Ficha Técnica" entre Estoque e Movimentações | NAV-01; Figma `398-1472` |
| F11 | Componentes prontos: `BaseTable`, `BasePagination`, `BaseStatCard`, `BaseCombobox`, `BaseDecimalInput`, `BaseSelect`, `BaseDropdownMenu`, `BaseConfirmDialog`, `BaseDialog`, `BaseBadge`, `BaseSegmentedControl`, `BaseTextarea`, `BaseSectionHeader` | `frontend/src/shared/components/` |

### 1.3. Divergências entre o PDF, o Figma e o sistema

| # | Divergência | Decisão |
|---|-------------|---------|
| V1 | Sub-receita: consolidado de R$ 34,10 não fecha com 25,90 + 5,00 + 0,00 = 30,90; a legenda "Insumos + Mão de Obra + Fixos" cita um campo que não existe (também no prato) | 20 |
| V2 | Prato: "Custo por porção" com a legenda "Dividido pelo rendimento", mas o valor é dividido pelas porções | 20 |
| V3 | Preço sugerido R$ 39,90 para 14,23 × 2,80 = 39,84 | 19 |
| V4 | Breadcrumb, botão "Voltar" e subtítulo do cadastro falam em "Gerenciamento de Estoque" / "controle de estoque" | 28 |
| V5 | Mock com ponto decimal ("0.350", "2.80x", "1.48") ao lado de vírgula ("R$ 7,73") | 28 |
| V6 | Sem campo de status nem de código no cadastro; sem seção de estoque inicial, mínimo e máximo na sub-receita | 6, 8 |
| V7 | Sem frame para Filtros Avançados, calendário, exportação, categorias de ficha e separação Insumo bruto / Insumo semi-preparado no estoque | 25, 27, 37 |
| V8 | "Tipo de embalagem" desenhado como select | 24 |
| V9 | PDF: nome e status do insumo semi-preparado "sincronizados nos dois sentidos" e, em outro trecho, "edição bloqueada pela tela de estoque" | 5 |
| V10 | PDF: o custo médio do insumo semi-preparado "só diverge do teórico com produção real". Na prática diverge na primeira mudança de custo de um insumo bruto, porque o saldo inicial congela o teórico do dia | 10 |
| V11 | PDF: preço sugerido = consolidado × markup e lucro = preço − consolidado **por porção**. Com mais de uma porção as duas contas não se encaixam | 17 |
| V12 | **Figma mudou em 2026-10-22** (depois da exportação dos SVGs): no painel, o botão "Nova Ficha Técnica" virou dois, "Categorias" e "+ Ficha técnica" (`420:2`) | 25 (botão de categorias); Tech-spec 06 |
| V13 | **Figma mudou em 2026-10-22:** o seletor "TIPO DE RECEITA" saiu do frame do Prato Final e continua no da Sub-receita | 40 |
| V14 | **Figma mudou em 2026-10-22:** "TEMPO DE PREPARO: hh h : mm m" no cabeçalho do "Modo de Preparo" dos dois frames (`431:23`, `431:48`) | 39, revisa a 29 |

---

## 2. Decisões

### A. Arquitetura

| # | Decisão |
|---|---------|
| 1 | **Módulo novo `recipes`.** Backend em `src/modules/recipes/` (rotas em `/api/v1/recipes`), frontend em `features/recipes/` (rota `/fichas-tecnicas`). Docs e specs ficam em `tech-spec` (precedente: `transactions`). O `recipes` depende do `inventory` só pelo `public.py` novo do estoque (spec do `inventory`); o `inventory` nunca importa o `recipes`. Descartados: código dentro do `inventory` (outro domínio) e nome `tech_spec` no código (menos claro). |
| 2 | **Custo calculado na leitura, nada gravado.** Uma CTE recursiva nas tabelas do `recipes` desce a árvore pela ligação 1:1 sub-receita → insumo e devolve cada folha (insumo bruto) com o multiplicador acumulado do caminho, e cada sub-receita do caminho com a fração usada. O custo médio das folhas vem em lote pelo `public.py` do estoque; a soma é feita em Python. Custo de uma ficha = Σ folhas (quantidade bruta na base × multiplicador × custo médio) + Σ sub-receitas do caminho (extras do lote × fração). Sem motor de recálculo, sem tabela de pendências, sem valor desatualizado: o "recálculo automático" do PDF vem de graça e o estoque não precisa avisar ninguém. A spec do custeio inclui um teste de volume sintético (estimativa: 300 fichas × 10 linhas × 5 níveis em milissegundos). Se medir lento, entra cache depois, sem mudar o contrato. Descartados: recálculo síncrono na movimentação, pendências processadas depois do commit (mais peças para o volume de um restaurante) e marcação de desatualizadas. |
| 3 | **Sub-receita = ficha + insumo.** `inventory_items` ganha `kind` (`raw` · `semi_prepared`). A ficha da sub-receita aponta para o insumo dela (`recipes.inventory_item_id`, FK única, obrigatória só na sub-receita). A composição (`recipe_items`) sempre aponta para um insumo; a árvore desce quando existe uma ficha ligada àquele insumo e termina no insumo bruto. Descartados: tabela separada de insumos semi-preparados (duplica livro-razão e regras) e FK polimórfica na composição. |
| 4 | **Parâmetros fixos no código** (seguem o design, D1 do PDF): selo de saúde Lucrativo < 28% ≤ Equilibrado ≤ 35% < Alerta CMV; barra de margem Crítico < 20% ≤ Regular ≤ 40% < Meta; markup padrão 2,80; profundidade máxima 5. Ficam em `recipes/constants.py`. Selo e faixa são calculados no backend, então virar configuração por empresa depois não muda o contrato. Descartados: tabela de configurações com tela (sem design) e sem tela. |
| 5 | **O estoque não consulta as fichas** (F1, V9). Nome e status do insumo semi-preparado mudam só pela ficha; a API do estoque recusa essas mudanças (`409 SEMI_PREPARED_MANAGED_BY_RECIPE`) e a tela trava os campos com o link "Ver ficha técnica". Excluir um insumo usado numa ficha é barrado pela FK do banco (`ON DELETE RESTRICT`), e o estoque responde `409 ITEM_IN_USE`. Descartados: interface do estoque implementada pelo `recipes` e registrada no `main.py` (inversão de dependência sem necessidade) e juntar os módulos. |

### B. Ciclo de vida da ficha

| # | Decisão |
|---|---------|
| 6 | **Sem rascunho e sem duplicação** (decisão do usuário). Status só **Ativa** ou **Inativa**; a ficha nasce Ativa, nunca é apagada e só é inativada. O tipo (Prato Final ou Sub-receita) não muda depois de criado. Depois de salvar uma inclusão, o pop-up oferece "Cadastrar outra" ou "Voltar ao painel". Menu da linha: "Ver/Editar" e "Inativar" ou "Reativar". **(revisado)** em 2026-12-30 pelo [acordo da revisão](./ACORDO-REVISAO-FICHAS.md) R9 a R12 e R14, aceito pelo usuário: ficha nunca usada pode ser excluída pelo admin, e a ficha pode ser duplicada. Continua sem rascunho e sem troca de tipo. Vale quando as Tech-spec 33, 37 e 38 forem implementadas. |
| 7 | **A sub-receita cria o insumo ao ser salva**, na mesma transação, pelo `public.py` do estoque (consequência da 6). O insumo nasce com o mesmo nome, `kind = semi_prepared`, a unidade de controle escolhida (kg → base g, L → base ml, un → base un), FC padrão 1,00 e na categoria de insumo "Semi-preparados" (decisão 36). |
| 8 | **Estoque inicial, mínimo e máximo na criação da sub-receita**, num card extra "Estoque do insumo semi-preparado" que só aparece no primeiro cadastro (layout proposto na spec da tela, sem frame). Mínimo e máximo obrigatórios (`máximo > mínimo`, F2). Estoque inicial > 0 lança `initial_balance` valorado pelo custo teórico calculado na hora (decisão 21); o operador não digita custo. Depois disso, mínimo, máximo e saldo são geridos na tela de estoque. |
| 9 | **Movimentações do insumo semi-preparado:** Entrada por compra recusada (`409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED`); Saída, Perda, Ajuste e estorno seguem as regras atuais. Fardos e troca de unidade base também são recusadas (`409 SEMI_PREPARED_MANAGED_BY_RECIPE`): o PDF diz que o insumo semi-preparado não tem fardos, e a unidade de controle é escolhida na ficha. Para mudar de unidade, inativa-se a sub-receita e cadastra-se outra. |
| 10 | **Custo teórico × custo médio** (V10). A ficha que usa uma sub-receita sempre usa o **custo teórico** dela (calculado na leitura, decisão 2). O estoque continua no **custo médio** do livro-razão (valor do estoque, perdas, ajustes), pela regra única da ADR-001. O detalhe do insumo semi-preparado mostra os dois: "Custo médio" e "Custo teórico da ficha" (o teórico vem da API do `recipes`, lido pela tela). Na fase seguinte, cada ordem de produção dá entrada pelo teórico do dia e o médio passa a acompanhá-lo. **(revisado)** em 2026-10-29 pelo [acordo do `production`](../production/ACORDO.md), decisão 21: a OP dá entrada pelo **custo real** (insumos baixados pelo custo médio ÷ rendimento real) e grava o teórico só para comparação. Descartados: valorar o estoque pelo teórico (não fecha com o livro) e lançar reavaliações no livro. |
| 11 | **Unidade da linha da composição:** só unidades da mesma grandeza do insumo (kg ↔ g, L ↔ ml, un), sem fardo (decisão do usuário). A ficha guarda o valor digitado, a unidade e o valor convertido para a base, como o livro-razão. |
| 12 | **Bruta, líquida e FC.** Bruta e líquida são digitadas com até 3 casas, na unidade da linha, e são a fonte. O FC é derivado (bruta ÷ líquida), guardado com 4 casas e exibido com 2. Se o operador digita o FC (até 2 casas), a líquida é calculada (bruta ÷ FC, 3 casas, meio para cima) e gravada. Bruta > 0; líquida > 0 e ≤ bruta (FC ≥ 1; o contrário é recusado no campo). Ao escolher o insumo, o FC vem do FC padrão dele. O custo e a futura baixa usam sempre a bruta. |
| 13 | **Nome único** entre as fichas da empresa (normalizado como no estoque: sem acento, sem diferenciar maiúsculas, espaços colapsados). O nome da sub-receita também é único entre os insumos (o estoque recusa). |
| 14 | **Código `REC-NNN`** por empresa: um contador para Pratos e Sub-receitas, nunca reaproveitado, no mínimo 3 dígitos (`REC-001`, …, `REC-1000`). Gerado na criação, na mesma transação. |
| 15 | **Regras da árvore** (PDF): insumo repetido na mesma ficha recusado (o operador ajusta a linha existente); ao menos uma linha; referência circular recusada com o caminho na mensagem ("Molho A → Base B → Molho A"); profundidade máxima de 5 níveis de sub-receitas aninhadas (decisão 4), contando os níveis acima e abaixo da ficha editada. Só insumos ativos entram numa linha nova; um insumo inativado depois mantém a ficha válida, com aviso na linha. |
| 16 | **Inativar uma sub-receita usada por fichas Ativas** pede confirmação e lista as fichas afetadas. Inativar ou reativar a sub-receita inativa ou reativa o insumo dela, na mesma transação, pelo `public.py` do estoque. Renomear a sub-receita renomeia o insumo. |

### C. Custeio e dados financeiros

| # | Decisão |
|---|---------|
| 17 | **Custos extras do Prato Final são da ficha inteira** (V11). Por porção = ÷ nº de porções. Preço sugerido = (consolidado ÷ porções) × markup. Lucro líquido unitário = preço no cardápio − consolidado ÷ porções. Margem = lucro ÷ preço. |
| 18 | **CMV% = custo dos insumos por porção ÷ preço no cardápio × 100.** A coluna "Custo porção (CMV)" do painel mostra o custo dos insumos por porção. O consolidado (insumos + mão de obra + gastos + taxas) fica para lucro, margem e preço sugerido. Para a ficha que usa uma sub-receita, o custo da sub-receita (teórico, com a mão de obra e as perdas do lote dela) entra no custo dos insumos. Descartado: consolidado no CMV (mistura custo de comida com mão de obra e taxas; as faixas de 28–35% são de *food cost*). |
| 19 | **Preço sugerido sem arredondamento**: 2 casas, meio para cima (R$ 39,84 no exemplo do design) (decisão do usuário). |
| 20 | **Correções do financeiro do design** (V1, V2). Sub-receita: consolidado = insumos + mão de obra do lote + perdas. Legendas: "Insumos + Mão de obra + Perdas" (sub-receita), "Insumos + Mão de obra + Gastos + Taxas" (prato) e "Dividido pelas porções" (custo por porção do prato). Sub-receita: custo porção = insumos ÷ porções, com o apoio "R$ X / kg (lote Y kg)" = insumos ÷ rendimento; custo total por kg (L, un) = consolidado ÷ rendimento; custo por dose = consolidado ÷ nº de doses. |
| 21 | **Custo que a sub-receita repassa** = consolidado ÷ rendimento, por unidade base (decisão 2). Insumo sem custo médio (nunca teve entrada com custo) entra com custo zero e a linha ganha aviso. |
| 22 | **Campos financeiros do Prato Final:** preço no cardápio obrigatório e > 0 (consequência da 6: sem rascunho, todo prato é Ativo); markup obrigatório e > 0, preenchido com 2,80 (decisão 4) numa ficha nova; mão de obra, gastos adicionais e outras taxas ≥ 0, padrão 0. Sub-receita: mão de obra do lote e perdas ≥ 0, padrão 0; sem preço, markup, lucro, margem nem selo. |

### D. Telas e permissões

| # | Decisão |
|---|---------|
| 23 | **Sem foto nesta fase** (decisão do usuário). O card "Foto do Prato" sai e "Dados da Ficha" ocupa a largura toda, como no frame da sub-receita. |
| 24 | **Tipo de embalagem** (V8): texto livre (até 80 caracteres), com sugestões dos valores já usados nas fichas da empresa. O custo da embalagem continua em "Gastos adicionais". |
| 25 | **Categorias de ficha** (D8 do PDF): cadastro novo, separado das categorias de insumo. Tela de gestão no mesmo padrão da tela de Categorias de Insumo, só para o admin; "+ Nova categoria" no select do cadastro; categorias sugeridas: Entradas, Pratos Principais, Massas, Sobremesas, Bebidas, "Bases, Molhos & Caldos". |
| 26 | **Lista do painel** **(corrigido)** pelo usuário em 2026-10-21 (antes: ativas e inativas sem filtro de status): uma lista única com Pratos e Sub-receitas, ativas primeiro e depois por nome; o filtro de status começa em "Todos os status", como na Visão Geral de Estoque (Inventory 05, revisão 3). A sub-receita mostra "—" em preço de venda e CMV% e o selo "SUB-RECEITA" na coluna de status; a inativa mostra o selo "INATIVA" e fica sem cor, como no estoque. Rodapé "EXIBINDO 1–5 DE 38 RECEITAS". |
| 27 | **Filtros simples no padrão das tabelas já implementadas** **(corrigido)** pelo usuário em 2026-10-21 (antes: só busca). Barra igual à da Visão Geral de Estoque e da Equipe: busca com X, selects que aplicam na hora e ficam destacados quando em uso, filtros guardados na URL e a página volta para 1 ao filtrar. Filtros: **busca** única por nome da receita, categoria ou ingrediente (insumo em qualquer nível da árvore); **Categoria** ("Todas as categorias"); **Tipo** ("Todos os tipos" · Prato Final · Sub-receita); **Status** ("Todos os status" · Ativas · Inativas); **Saúde financeira** ("Todas" · Lucrativo · Equilibrado · Alerta CMV; só aparece para quem vê valores, decisão 31), o equivalente ao filtro de nível do estoque. Ficam fora o que é avançado: painel "Filtros Avançados", faixa de CMV%, calendário de período, filtros rápidos de engenharia de cardápio, ordenação configurável, exportação e atalhos de teclado (decisão do usuário). Os botões "Filtros Avançados" e calendário do Figma dão lugar aos selects. |
| 28 | **Textos e números** (V4, V5): breadcrumb "Início › Fichas Técnicas", botão "Voltar para Fichas Técnicas", subtítulo "Preencha as informações técnicas da receita."; vírgula decimal em toda a tela, como o resto do app. |
| 29 | **Validade fica fora** (não está no design, D1 do PDF). **(revisado)** em 2026-10-22: o tempo de preparo apareceu no Figma (V14) e passa para a decisão 39. |
| 30 | **Menu:** item entre Estoque e Movimentações, rota `/fichas-tecnicas`, para todos os papéis. **(revisado)** em 2026-10-22: o texto do item é "Fichas Técnicas", igual ao breadcrumb, porque o app usa um só `meta.title` para os dois (Tech-spec 05 D1); o Figma escreve "Ficha Técnica" no menu. |
| 31 | **Permissões** (PDF): ver painel e fichas: todos; o cozinheiro sem valores em R$, CMV%, lucro, margem e selo de saúde (`null` na API). Cadastrar, editar, inativar e reativar fichas: admin e estoquista. Gerir categorias de ficha: só admin. Toda leitura e escrita filtrada pela empresa; uma ficha só usa insumos da própria empresa. |
| 32 | **Cards do painel:** "Total de receitas" = fichas Ativas (Pratos + Sub-receitas); "CMV médio do cardápio" = média do CMV% dos Pratos Finais Ativos; "Lucro médio operacional" = média do lucro líquido unitário dos Pratos Finais Ativos, em R$ por porção. Os cards consideram a empresa inteira e não seguem a busca. Cozinheiro: CMV e lucro `null`. |

### E. Processo

| # | Decisão |
|---|---------|
| 33 | **Sem auditoria própria no `recipes` nesta fase.** O PDF não pede histórico das fichas; as tabelas guardam `created_by` (`AuditMixin`) e `created_at`/`updated_at`. As escritas no insumo semi-preparado feitas pelo `public.py` do estoque continuam auditadas pelo `inventory`. **(revisado)** em 2026-12-30 pelo [acordo da revisão](./ACORDO-REVISAO-FICHAS.md) R13: a ficha ganha histórico próprio, na [Tech-spec 32](../../specs/tech-spec/completed/SPEC-32-RECIPE-HISTORY-TECH-SPEC.md). |
| 34 | **Specs em três lotes de revisão** (decisão do usuário): (1) estoque e base do backend; (2) ficha, árvore, custeio e painel no backend; (3) telas. Uma branch para a série (`feat/tech-spec`), um commit por spec concluída e um PR para a `develop` no fim (`AGENT.md` §7). |

### F. Impactos no estoque

| # | Decisão |
|---|---------|
| 35 | **FC padrão por insumo** (`correction_factor`, padrão 1,00, até 2 casas, ≥ 1,00 e ≤ 99,99), no cadastro, na edição e no detalhe do insumo, auditado como os outros campos. |
| 36 | **Categoria de insumo "Semi-preparados"**: criada sob demanda pelo `public.py` do estoque no primeiro cadastro de sub-receita da empresa (busca pelo nome normalizado; se estiver inativa, é reativada, com auditoria). Não é especial depois disso: o admin pode renomeá-la, e o insumo pode trocar de categoria pela tela de estoque. |
| 37 | **Separação Insumo bruto / Insumo semi-preparado no estoque:** filtro `kind` na lista e no resumo do estoque (os cards de valor e "abaixo do mínimo" respeitam a seleção). Na tela, um seletor "Todos · Insumo bruto · Insumo semi-preparado" na Visão Geral (layout na spec da tela, sem frame). |
| 38 | **Cadastro de insumo pela tela de estoque cria sempre insumo bruto.** O `kind` não é aceito no `POST /items`; só o `public.py` cria insumo semi-preparado. |

### G. Mudanças do Figma de 2026-10-22 e nomes dos tipos de insumo (revisão do lote 3, fechado em 2026-10-22)

| # | Decisão |
|---|---------|
| 39 | **Tempo de preparo entra** (V14, D1 do PDF: vale o design): horas (0–99) e minutos (0–59) no cabeçalho do "Modo de Preparo", nos dois tipos, opcional. Gravado como `prep_time_minutes` (inteiro de 0 a 5999) na ficha: revisão 1 das Tech-specs 02 e 03. Sem efeito em custo. |
| 40 | **"Tipo de receita" só na inclusão, em cartões** (V13; cartões **(corrigido)** pelo usuário, no lugar do rádio do Figma): dois `BaseOptionCard` (o mesmo componente dos tipos da "Nova Movimentação") numa linha própria no topo de "Dados da Ficha", em `/fichas-tecnicas/nova` (padrão "Prato Final"); somem na edição, porque o tipo não muda (decisão 6). Sem componente base novo (a UI-08 saiu da série). |
| 41 | **Nomes dos tipos de insumo** (decisão do usuário): **Insumo bruto** (antes "Matéria-prima") e **Insumo semi-preparado** (antes "Sub-produção"/"sub-produto"), nas telas, nas mensagens da API e no código: `kind` `raw` · `semi_prepared`; funções, classes e códigos de erro com `semi_prepared` / `SemiPrepared` / `SEMI_PREPARED`; categoria padrão "Semi-preparados". Os textos do Figma da sub-receita mudam junto ("NOME DO INSUMO SEMI-PREPARADO *", "Dados Financeiros do Insumo Semi-preparado"). "Sub-receita" continua sendo o nome do tipo de ficha. |

---

## 3. Consequências

- **Telas novas:** Painel de Fichas Técnicas, Cadastro/Edição de Prato Final, Cadastro/Edição de Sub-receita, Categorias de Ficha. Menu ganha "Ficha Técnica".
- **Telas do estoque que mudam:** Visão Geral (seletor de tipo, cards seguindo o tipo), cadastro e detalhe do insumo (FC padrão), detalhe do insumo semi-preparado (nome e status travados, sem fardos nem troca de base, "Custo teórico da ficha", link "Ver ficha técnica"), modal de movimentação (Entrada indisponível para insumo semi-preparado).
- **Dados:** `inventory_items` ganha `kind` e `correction_factor`; tabelas novas do `recipes`: categorias, fichas, composição, passos do modo de preparo e contador de código. Nenhum custo gravado nas fichas (decisão 2).
- **Livro-razão:** só o saldo inicial da sub-receita nasce de uma ficha (decisão 8). Nenhuma baixa por venda nesta fase.

## 4. Endpoints e códigos de erro

### 4.1. `inventory` (prefixo `/api/v1/inventory`)

| Mudança | Spec |
|---------|------|
| `ItemOut` e `ItemListOut` ganham `kind` e `correction_factor`; `POST /items` e `PATCH /items/{item_id}` aceitam `correction_factor` | Inventory 11 |
| `GET /items?kind=` e `GET /items/summary?kind=` | Inventory 11 |
| `PATCH /items/{item_id}` (nome), `PATCH /items/{item_id}/status`, `POST /items/{item_id}/base-unit-change`, `POST /items/{item_id}/packages` → `409 SEMI_PREPARED_MANAGED_BY_RECIPE` para insumo semi-preparado | Inventory 12 |
| `POST /movements` Entrada de insumo semi-preparado → `409 SEMI_PREPARED_PURCHASE_NOT_ALLOWED` | Inventory 12 |
| `DELETE /items/{item_id}` de insumo usado numa ficha → `409 ITEM_IN_USE` | Inventory 12 |

### 4.2. `recipes` (prefixo `/api/v1/recipes`, `Cache-Control: no-store`)

| Método e rota | Papéis | Spec |
|---------------|--------|------|
| `GET /categories`, `GET /categories/options` | todos | Tech-spec 01 |
| `POST /categories`, `POST /categories/suggested`, `PATCH /categories/{category_id}`, `PATCH /categories/{category_id}/status`, `DELETE /categories/{category_id}` | admin | Tech-spec 01 |
| `POST /recipes`, `PATCH /recipes/{recipe_id}`, `PATCH /recipes/{recipe_id}/status` | admin, estoquista | Tech-spec 03 |
| `GET /recipes/{recipe_id}` | todos | Tech-spec 03 |
| `POST /recipes/costing` (prévia dos custos, P1), `GET /recipes/{recipe_id}/usages`, `GET /recipes/serving-containers` | admin, estoquista | Tech-spec 03 |
| `GET /recipes` (`search`, `category_id`, `recipe_type`, `status`, `health`, paginação; decisão 27), `GET /recipes/summary` | todos (`health` só para quem vê valores) | Tech-spec 04 |
| `GET /recipes/by-item/{item_id}` (ficha e custo teórico de um insumo semi-preparado, para o detalhe do estoque) | todos | Tech-spec 04 |

O recurso "ficha" se chama `recipes` dentro do módulo `recipes`: o caminho completo é `/api/v1/recipes/recipes/...` (`rules/api-contract.md` §1, como `/api/v1/inventory/items`).

### 4.3. Códigos de erro previstos

| Código | Status | Quando |
|--------|--------|--------|
| `SEMI_PREPARED_MANAGED_BY_RECIPE` | 409 | Nome, status, fardos ou unidade base de insumo semi-preparado pela API do estoque |
| `SEMI_PREPARED_PURCHASE_NOT_ALLOWED` | 409 | Entrada por compra de insumo semi-preparado |
| `ITEM_IN_USE` | 409 | Excluir insumo usado numa ficha |
| `CATEGORY_NOT_FOUND`, `CATEGORY_ALREADY_EXISTS`, `CATEGORY_LIMIT_REACHED`, `CATEGORY_IN_USE`, `CATEGORY_INACTIVE` | 404 · 409 · 409 · 409 · 422 | Categorias de ficha (mesmos códigos das categorias de insumo, em rotas próprias) |
| `RECIPE_NOT_FOUND`, `RECIPE_ALREADY_EXISTS`, `ITEM_ALREADY_EXISTS`, `COMPOSITION_ITEM_NOT_FOUND`, `COMPOSITION_ITEM_INACTIVE`, `DUPLICATE_ITEM`, `UNIT_NOT_ALLOWED`, `NET_QUANTITY_ZERO`, `THEORETICAL_COST_REQUIRED`, `FIELD_NOT_APPLICABLE` | 404 · 409 · 409 · 422… | Ficha técnica (Tech-spec 03 §4.9) |
| `CIRCULAR_REFERENCE`, `MAX_DEPTH_EXCEEDED` | 422 | Regras da árvore (Tech-spec 02 §6.7) |
| `FORBIDDEN_ROLE` | 403 | Cozinheiro com o filtro de saúde (Tech-spec 04 §4.4) |

## 5. Mapeamento das specs

A série cruza módulos: as specs do estoque ficam em `specs/inventory/`, as do módulo novo em `specs/tech-spec/`. Ordem e passos no [roteiro](../../specs/tech-spec/ROTEIRO-IMPLEMENTACAO.md).

| Lote | Ordem | Spec | Camada | Conteúdo | Depende de |
|------|-------|------|--------|----------|------------|
| 1 | 1 | Inventory 11 | Backend | `kind` e `correction_factor` no insumo; filtros `kind` na lista e no resumo | Inventory 09, Transactions 01 |
| 1 | 2 | Inventory 12 | Backend | `inventory/public.py`; criação e sincronização do insumo semi-preparado; travas do insumo semi-preparado; `ITEM_IN_USE` | Inventory 11 |
| 1 | 3 | Tech-spec 01 | Backend | Módulo `recipes` e categorias de ficha | Inventory 12 (normalização de nomes pelo contrato público) |
| 2 | 4 | Tech-spec 02 | Backend | Modelo da ficha e da composição, regras da árvore (ciclo, profundidade) e motor de custeio na leitura | Inventory 12, Tech-spec 01 |
| 2 | 5 | Tech-spec 03 | Backend | Cadastro, edição e status da ficha; sub-receita como insumo (saldo inicial, sincronização); código `REC-` | Tech-spec 02 |
| 2 | 6 | Tech-spec 04 | Backend | Lista com busca e filtros (categoria, tipo, status, saúde), cards do painel e custo teórico por insumo | Tech-spec 03 |
| 3 | 7 | Inventory 13 | Frontend | Telas do estoque: tipo, FC padrão, insumo semi-preparado travado, custo teórico e link | Inventory 12, Tech-spec 04 |
| 3 | 8 | Tech-spec 05 | Frontend | Menu, rota e tela de Categorias de Ficha | Tech-spec 01 |
| 3 | 9 | Tech-spec 06 | Frontend | Painel de Fichas Técnicas | Tech-spec 04, Tech-spec 05 |
| 3 | 10 | Tech-spec 07 | Frontend | Formulário da ficha (estrutura comum) e Prato Final | Tech-spec 03, 06 |
| 3 | 11 | Tech-spec 08 | Frontend | Cadastro e edição da Sub-receita | Tech-spec 07 |

Nenhum componente base novo: o "Tipo de receita" usa o `BaseOptionCardGroup` (decisão 40). A lista de passos, a barra de margem e o campo de tempo ficam como componentes da feature `recipes` (Tech-spec 07), porque têm regra do domínio.

## 6. Pontos pendentes

| # | Ponto | Onde fecha |
|---|-------|------------|
| ~~P1~~ | ~~Valores ao vivo na tela de cadastro.~~ Proposto na Tech-spec 03 D1: prévia no backend (`POST /recipes/costing`) | Tech-spec 03 (confirmado com o lote 2 em 2026-10-22) |
| ~~P2~~ | ~~Estoque inicial com custo teórico zero.~~ Proposto na Tech-spec 03 D2: recusado (`THEORETICAL_COST_REQUIRED`); salvar sem estoque e lançar um Ajuste depois | Tech-spec 03 (confirmado com o lote 2 em 2026-10-22) |
| ~~P3~~ | ~~Layouts sem frame.~~ Propostos no lote 3: card de estoque (Tech-spec 08 §9.2), Categorias de Ficha (Tech-spec 05 §3), seletor de tipo no estoque (Inventory 13 §3) | Revisão do lote 3 |
| ~~P4~~ | ~~Decisões novas a confirmar na revisão do lote 1.~~ Fechado em 2026-10-21: troca de unidade base e fardos recusadas no insumo semi-preparado (9) e resumo do estoque só com `kind` (Inventory 11 D4) aceitos; lista sem filtros substituída pelos filtros simples (26 e 27, corrigidas) | — |
| ~~P6~~ | ~~Decisões 39 e 40.~~ Confirmadas em 2026-10-22 (40 com cartões) | — |
| ~~P7~~ | ~~Textos de tela propostos sem frame.~~ Aprovados com o lote 3 em 2026-10-22 | — |
| ~~P5~~ | ~~Saúde financeira como filtro exige calcular o custo de todas as fichas da empresa antes de paginar (decisão 2 calcula na leitura). Cabe no volume estimado.~~ Fechado na Tech-spec 04 D3: custo de todas só quando o filtro vem; o caso 27 mede | Tech-spec 04 |

## 7. Fora do escopo (registrado)

- Baixa de estoque por venda (explosão da árvore), ordem de produção, Índice de Cocção, versionamento de fichas com histórico de custo, integração com PDV, relatórios de CMV real × teórico (fases seguintes, PDF).
- Rascunho e duplicação de fichas (decisão 6).
- Foto do prato (decisão 23).
- Painel "Filtros Avançados", faixa de CMV%, calendário de período, filtros rápidos de engenharia de cardápio, ordenação configurável, exportação CSV/XLSX e atalhos de teclado (decisão 27). Os filtros simples (categoria, tipo, status, saúde) ficam.
- Validade após produção (decisão 29). O tempo de preparo entra se a decisão 39 for confirmada.
- Configuração por empresa das faixas de saúde e de margem, do markup padrão (inclusive por categoria) e da profundidade máxima (decisão 4).
- Unidade por fardo nas linhas da composição (decisão 11).
- Auditoria das fichas (decisão 33).
