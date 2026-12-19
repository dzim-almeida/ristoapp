# Links dos frames no Figma — `purchasing` (Compras e Fornecedores)

Arquivo: **RistoApp** (`fileKey` `uQ1EIUdvEy6pG1Uu570cXb`). Frames lidos e escritos pelo Figma MCP (skill `design` §1.1). Sem SVG versionado.

**Organização (2026-12-19, pedido do usuário):** todas as telas aprovadas de Compras estão na página "RistoApp - Board", seção-mãe **"Compras (purchasing) — telas aprovadas"** (`2163:2260`), em três grupos: "1 · Visão Geral e Listas de compra — Onda 3" (`2163:2261`), "2 · Compra e recebimento — Ondas 2 e 3" (`2131:1511`) e "3 · Fornecedores — Onda 1" (`2092:1190`). Os frames da Onda 2 foram renomeados de "Pedidos 0N" para "Compra 0N" (mesmos `node-id`; o conteúdo não mudou).

## Fornecedores (página "RistoApp - Board", seção "3 · Fornecedores — Onda 1 · aprovado (2026-12-18)", `2092:1190`, antes "Fornecedores — Rodada 1 · Lista, Cadastrar e Editar")

Sessão de design da série de Compras ([acordo](../ACORDO.md), skill `series` fase 3). Backend: [Inventory 52](../../../specs/inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) e [Inventory 53](../../../specs/inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md). Situação: **aprovado (2026-12-18)**. O usuário aprovou a Rodada 1 e encerrou o design sem a Rodada 2: os estados ficam para a implementação (lista abaixo). Ordem do fluxo, da esquerda para a direita: Lista → Cadastrar → Editar.

| Frame | `node-id` | Link |
|-------|-----------|------|
| Fornecedores 01 · Lista de fornecedores | `2083:1190` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2083-1190 |
| Fornecedores 02 · Cadastrar fornecedor | `2085:1297` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2085-1297 |
| Fornecedores 03 · Editar fornecedor | `2085:1535` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2085-1535 |

Componentes locais da casca do layout (não são `Base*`), na página "Fornecedores • Design (2026-12-18)" (`2082:1190`): `Shell / Sidebar` (`2082:1191`, cópia da sidebar do frame antigo) e `Shell / Topbar` (`2082:1285`).

## Decisões da Rodada 0 (usuário, 2026-12-18)

1. Lista sem a segunda tabela "Compras por Fornecedor" (usava "abaixo do ideal" e compra avulsa, fora do MVP) e sem os três cards de totais (sem rota na Inventory 52).
2. Cadastrar é uma página com Dados e Vendedores (o `POST /suppliers` aceita vendedores, não insumos). Insumos e preços entram no Editar, depois de salvar.
3. Editar é um **formulário único** com "Salvar alterações": dados, situação, vendedores, vínculos e preços só gravam no Salvar.
4. Preço do insumo pelo diálogo "Editar preço" (vale até o Salvar).
5. **Impacto no backend:** o Salvar único pede uma rota de gravação única e transacional (tudo ou nada). Hoje as rotas são por ação (Inventory 52 §4 e 53 §4). A coordenadora leva como revisão das specs na fase 4.

## Ajustes da Rodada 1 (usuário, 2026-12-18)

1. Vendedores no padrão das "Embalagens de compra" do insumo (`ItemPackagesList`): rótulo "Vendedores do fornecedor" com o contador "N de 10 vendedores"; cada vendedor é uma linha com borda e os campos Nome do vendedor e Telefone editáveis na própria linha, a escolha "Principal" (rádio) e a lixeira; botão tracejado "Adicionar vendedor" no fim. Vale no Cadastrar e no Editar.
2. Lista: o filtro de situação é o select padrão das tabelas ("Todas as situações", Ativos, Inativos), não um alternador.
3. Insumos do Editar: sem o botão "Vincular insumo". A busca ("Buscar insumo por nome ou SKU para vincular") procura insumos da empresa; escolher um abre o diálogo de preço e o insumo entra na tabela (gravado no Salvar). A busca não filtra mais a tabela de vinculados.

## Divergências intencionais em relação aos frames antigos

Frames antigos (inspiração, não editados): Fornecedores `1544:6887`, Cadastrar `1544:6611`, Editar `1544:6335`.

| Antigo | Novo | Motivo |
|--------|------|--------|
| Breadcrumb "Início › Compras › Fornecedores" | "Início › Estoque › Fornecedores" | Decisão do usuário (2026-12-18): fornecedores no menu Estoque até a Onda 3 (Purchasing 01, Revisão 1) |
| Tabela "Compras por Fornecedor" (abaixo do ideal, compra avulsa) | Removida | Sistema não tem "ideal"; compra avulsa fora do MVP (V2 §11); pedido do usuário |
| Cards Fornecedores ativos / Vendedores / Insumos vinculados | Removidos | Sem rota na Inventory 52; não ajudam a achar o fornecedor |
| Busca "por nome ou SKU", filtro "Todas as categorias", "Todos os status" | Busca "por fornecedor ou vendedor" e select "Todas as situações" | F-05; D6 da Inventory 52; select padrão das tabelas |
| Caixa "Nome do vendedor / WhatsApp" + "Salvar Vendedor" e lista abaixo | Linhas editáveis no padrão das embalagens, rádio "Principal", botão tracejado | Pedido do usuário (Rodada 1) |
| Busca de insumo com resultado destacado e lista "vinculados" separada | Busca que abre o diálogo de preço e adiciona à tabela "Insumos e preços" | Pedido do usuário (Rodada 1) |
| Coluna "Telefone / WhatsApp comercial", situação "Pendente" | Telefone dentro de "Vendedor principal"; situação só Ativo/Inativo | WhatsApp fora do MVP; a spec só tem `is_active` |
| Descrição do fornecedor na linha da lista | Nº de vendedores sob o nome | `SupplierListOut` não traz descrição; traz `vendor_count` |
| Aviso de "nome semelhante" no cadastro | Removido; o `409 SUPPLIER_ALREADY_EXISTS` aparece no campo | Backend recusa só nome igual (Inventory 52 D4) |
| Nota de CNPJ / Inscrição Estadual | Removida | Fora da V2 |
| "Contato principal recebe as listas de pedidos" | "O vendedor principal aparece na lista de fornecedores." | Envio por WhatsApp fora do MVP |
| Insumos sem preço, "ordem de apresentação" | Tabela "Insumos e preços" com preço por unidade de exibição e última atualização | F-03/F-04; ordem fixa por nome (Inventory 53 §4) |
| Insumos no cadastro | Só no Editar | `POST /suppliers` não aceita insumos (decisão 2 da Rodada 0) |

## Textos propostos (aguardam aprovação)

- Lista: subtítulo "Cadastre fornecedores e vendedores e mantenha o preço dos insumos que cada um vende."; "Sem vendedor"; "N vendedores".
- Cadastrar: subtítulo "Informe os dados do fornecedor e os vendedores. Os insumos e os preços são vinculados depois de salvar."; dica "De 2 a 120 caracteres."; aviso "Insumos e preços — Depois de cadastrar, você vincula os insumos que este fornecedor vende e informa o preço de cada um."
- Editar: "Cadastrado em … · Atualizado em …"; dica da situação "Fornecedor inativo não aparece em novos vínculos nem em novas entradas. O histórico continua."; "Preço na unidade de exibição do insumo. Entradas com este fornecedor também atualizam o preço."; origem do preço: Manual, Entrada, Estorno, Unidade alterada; "Sem preço", "Informar preço"; "Nenhuma alteração para salvar".

## Sem frame (descrito apenas; a implementação monta com os padrões do sistema)

Decisão do usuário (2026-12-18): o design para nas três telas acima. Na fase 4, a spec de frontend descreve o desenho mínimo de cada item (skill `series` §6.4).

- **Lista:** carregando, erro com "Tentar novamente" (T-03), lista vazia (empresa sem fornecedores, com "Cadastrar fornecedor"), busca e busca sem resultado (limpar filtros), sem permissão (cozinheiro; mesmo estado "sem permissão" da Contagem).
- **Cadastrar e Editar:** erros de validação no campo (nome obrigatório, 2 a 120 caracteres, `409 SUPPLIER_ALREADY_EXISTS` ativo e inativo, telefone inválido "Telefone inválido. Informe DDD e número."), limite de 10 vendedores (botão tracejado desabilitado), fornecedor sem vendedores, remover o principal (`VENDOR_IS_PRIMARY`: escolher outro antes).
- **Editar:** fornecedor inativo (badge e situação "Inativo"), sem insumos vinculados, busca de insumo aberta (resultados com "Já vinculado"; recusas `ITEM_INACTIVE`, `SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`, `ITEM_SUPPLIER_LIMIT_REACHED`, `SUPPLIER_INACTIVE`), diálogo de preço ao vincular e ao editar (R$ por unidade de exibição, opcional, "Limpar preço"), desvincular, alterações pendentes (barra com contagem e botões ativos), sair sem salvar (confirmar descarte), confirmar inativação, falha ao salvar.
- **Tablet e celular:** seguem o `MainLayout` responsivo; a tabela da lista vira cartões no celular, como as demais listas.

# Pedidos e Recebimento (Onda 2) — leia como "Compras"

> **Nomes (usuário, 2026-12-18, depois da aprovação das telas):** o que os frames chamam de "Pedido" (`PD-NNNN`, "Novo pedido", "Receber pedido", "Cancelar pedido", "Concluir pedido", "Voltar para Pedidos") é a **Compra** (`CP-NNNN`, "Nova compra", "Receber compra", "Cancelar compra", "Concluir compra", "Voltar para Compras"); cada **cartão de fornecedor** é o **Pedido**. Os frames **não foram redesenhados**: servem só de **exemplo e base**, e o **padrão estrito do sistema prevalece** (spec > UI-01 > código existente > frame). Os botões "Concluir compra" e "Cancelar compra" vão **no fim da tela**, no padrão de botões do sistema. Ver [`REVISOES-ONDA-2.md`](./REVISOES-ONDA-2.md) §1.

Página "RistoApp - Board", seção **"2 · Compra e recebimento — Ondas 2 e 3 · aprovado"** (`2131:1511`; antes "Pedidos e Recebimento — Onda 2 · aprovado (2026-12-18)"), dentro da seção-mãe de Compras. Sessão de design da Onda 2 ([specs](../../../specs/purchasing/README.md); backend da Onda 2: `SPEC-02-ORDERS-DRAFTS`, `SPEC-03-RECOMMENDATIONS` e `SPEC-04-RECEIPTS`; neste texto, "Purchasing 02 a 04" são essas, não as specs de frontend de Fornecedores com os mesmos números). Situação: **aprovado pelo usuário em 2026-12-18**. As telas foram testadas numa página própria ("Pedidos e Recebimento • Testes"), que foi removida depois de mover os frames. Reaproveita a casca `Shell / Sidebar` (`2082:1191`) e `Shell / Topbar` (`2082:1285`) e os padrões de Fornecedores; o modal segue o `BaseDialog`; ícones Lucide.

| Frame | `node-id` | Link |
|-------|-----------|------|
| Compra 01 · Nova compra (antes "Pedidos 01 · Novo pedido") | `2112:1725` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2112-1725 |
| Compra 02 · Receber compra | `2132:1726` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2132-1726 |
| Compra 03 · Confirmar entrega | `2132:1965` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2132-1965 |
| Compra 04 · Confirmar entrega · muitos insumos | `2124:1725` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2124-1725 |
| Compra 05 · Entrega confirmada · itens abertos | `2126:1740` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2126-1740 |
| Compra 06 · Concluir compra | `2134:1838` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2134-1838 |

Apagadas a pedido do usuário: as alternativas da Rodada 2 (Novo pedido A e B, Receber pedido A e C, pop-up "Receber entrega") e o "Receber vários".

## Decisões do usuário (2026-12-18)

1. **Só duas telas:** Novo pedido e Receber pedido, mais o modal de confirmação da entrega. Lista de pedidos e os outros pop-ups ficam sem frame.
2. Interface limpa e objetiva: uma informação por coluna, sem textos de ajuda e com no máximo um chip por linha.
3. **Novo pedido (opção C):**
   - As sugestões ficam num cartão próprio acima da tabela do pedido (tabelas separadas). Cada sugestão ocupa uma linha inteira.
   - O título pedido foi "Compras sugeridas". O arquivo mostra "Sugestão de Compras", editado direto no Figma pelo usuário. Confirmar.
   - "Cobertura" e "Dura" saem. A previsão vira **"Acaba em ~N dias"**, com a data prevista ("previsão 19/12"): hoje + estoque estimado ÷ uso por dia (`coverage_days` da Purchasing 03).
   - "Saldo projetado" vira **"Estoque"**. Na linha aberta do pedido, o rótulo é "Previsão de acabar".
   - **Sem quantidade sugerida nem valor estimado** nas sugestões (o usuário: "não temos dados precisos para isso"). O cartão mostra insumo (com SKU e categoria), **estoque** e **uso médio** (por dia) em colunas próprias, a previsão de acabar ou "Abaixo do mínimo" e "Incluir" (o fornecedor saiu do cartão, editado pelo usuário no Figma; ele vem preenchido na linha do pedido). Ao incluir, a linha entra no pedido com a quantidade em branco.
   - Sugestão incluída **sai da lista** de sugestões (não vira "No pedido"); a lista mostra as próximas, em ordem do que acaba primeiro.
4. **Recebimento (opção B):**
   - Um cartão por fornecedor e um cartão **"Sem fornecedor"** para as linhas sem fornecedor.
   - Itens de um mesmo fornecedor só são recebidos **juntos**, pela **"Receber entrega"**.
   - "Receber entrega" abre o cartão em modo de registro:
     - por item, a quantidade (já preenchida com a do pedido), a unidade e o **valor total pago** (a preencher);
     - a caixa de seleção (checkbox) **"Não veio"** por item (o insumo fica pendente para uma próxima entrega; ver a seção "Entrega parcial e Concluir pedido");
     - o total da entrega e os botões "Cancelar" e "Registrar entrega".
   - "Registrar entrega" abre o **modal de confirmação**, no padrão do `BaseDialog` (512 px, ícone e título, fechar, descrição, rodapé cinza com as ações). Ele mostra uma tabela com o resumo dos itens (Insumo, Quantidade, Valor; o que não veio marcado "Não veio") e o total do recebimento na última linha; abaixo, **Data** e **Hora** do recebimento (padrão: agora; saíram do cartão), quem recebe, e "Voltar" ou "Confirmar entrega". Com muitos insumos: contador acima da tabela ("12 insumos · 2 não vieram"); cabeçalho e linha do total fixos e a lista rolando por dentro (cerca de 6 linhas visíveis); os que não vieram no fim; data, hora e botões sempre visíveis.
   - O sistema registra **quem recebeu**. A entrega confirmada vira uma faixa compacta (sem faixa verde nem chips): ícone de confirmado, fornecedor, "Entregue em {data} às {hora} · por {nome}", total e nº de insumos, e "Ver itens". Aberta, mostra Insumo, Recebido e Valor.
   - **Depois de confirmada, a edição é item a item**, pelo menu ⋯ da linha: Corrigir valor e Cancelar recebimento (admin, com senha; Purchasing 04).
   - Fornecedores e insumos já recebidos vão para o **fim** da tela (os cartões e, dentro deles, as linhas).
   - "Selecionar vários" foi descartado.

## Entrega parcial e Concluir pedido (aprovado em 2026-12-18)

Resposta do usuário: o insumo que não veio **pode chegar numa entrega posterior** (opção A). Testado numa página própria e movido para o Board, no lugar dos frames 02 e 03 anteriores (`2113:1939`, `2119:1810`, apagados). O frame 04 passou a dizer "Pendente" e "N ficam pendentes".

- **"Não veio" deixa o insumo pendente** (não cancela, sem motivo). O cartão do fornecedor mostra as entregas confirmadas ("Entrega de {data} às {hora} · por {nome} · N insumos", total, "Ver itens") e, abaixo, os pendentes ("não veio na entrega de {data}"), com "Receber entrega" para a próxima entrega. O modal de confirmação avisa "{insumo} continua pendente e pode vir numa próxima entrega."
- **"Concluir pedido"** (botão no topo, ao lado de "Cancelar pedido", pedido pelo usuário): abre um modal com os pendentes (insumo e fornecedor) e **Motivo** obrigatório; ao concluir, os pendentes são cancelados com esse motivo e o pedido fica Concluído. Sem pendentes, o pedido já conclui sozinho.
- **Para a fase 4:** a rota de entrega só grava os itens recebidos; "Concluir pedido" é ação nova (cancela os pendentes com um motivo e conclui, numa transação); o pedido pode ter várias entregas por fornecedor (exibição agrupada por entrega pede um id de entrega).

## Sem frame (descrito apenas)

- Lista de pedidos (abas ou filtro de status, rascunhos por "atualizado em", busca, paginação).
- Pop-ups: descartar rascunho, cancelar recebimento de item recebido (motivo e senha), corrigir valor (motivo e senha), cancelar pedido (motivo).
- Pedido concluído e cancelado (o Receber pedido em leitura, com o motivo do cancelamento).
- Estados: carregando, erro com "Tentar novamente", sem permissão (cozinheiro), sem base de consumo, nenhuma sugestão, rascunho vazio, busca sem resultado, erros por linha do pedido (`ITEM_INACTIVE`, `SEMI_PREPARED_PURCHASE_NOT_ALLOWED`, `UNIT_NOT_ALLOWED`, `PACKAGE_INACTIVE`, `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE`), `ORDER_CHANGED`, `ORDER_EMPTY`, erros da entrega (valor não informado, `SUPPLIER_INACTIVE` ou desvinculado no recebimento, `RECEIVED_AT_IN_FUTURE`, `INSUFFICIENT_STOCK`), entrega recusada.
- Celular.

## Divergências e pontos para a fase 4 (revisão das specs) — **aplicados em 2026-12-18** (ver [`REVISOES-ONDA-2.md`](./REVISOES-ONDA-2.md); a tabela abaixo é o registro de origem, com as rotas e nomes de antes)

| Desenho | Spec hoje | O que pede |
|---------|-----------|------------|
| Entrega por fornecedor: todos os itens pendentes do fornecedor numa ação, com uma confirmação | `POST /orders/{id}/items/{item}/receive`, um item por vez (Purchasing 04 §4.1) | Rota nova de entrega por fornecedor (ou "sem fornecedor"), **tudo ou nada**, com itens recebidos e itens "não veio" |
| "Itens de um mesmo fornecedor só são recebidos juntos" | Recebimento por item, independente (E-01) | Regra nova: o recebimento item a item sai da tela; a rota por item fica só para correção, ou sai |
| "Não veio" na entrega, sem campo de motivo | `cancel-receipt` de item pendente exige motivo (10 a 500) | Motivo automático ("Não veio na entrega de {data}") ou motivo opcional nesse caso |
| Valor total pago por item (sem a opção por unidade) | `cost`: `total_value` ou `unit_price` | Tela usa só `total_value` |
| Data e hora separadas, padrão agora | `received_at` opcional | Sem mudança (a tela junta os dois campos) |
| Quem recebeu e quando, por entrega | `received_by_name` por recebimento | Sem mudança se a entrega gravar o mesmo autor e horário em todos os itens; agrupar a exibição pela entrega pede um id de entrega (decidir) |
| Vendedor principal e telefone no Novo pedido e no Recebimento | `SupplierRefOut` só tem `id` e `name` | Vendedor principal (nome e telefone) na referência do fornecedor, ou a tela lê o fornecedor (Inventory 52) |
| Sugestões sem quantidade sugerida nem valor estimado; a linha entra no pedido com a quantidade em branco | `suggested_quantity`, `suggested_package`, `estimated_total` (Purchasing 03 §5) | Esses campos saem da resposta (ou a tela os ignora); revisar D5 e D6 da Purchasing 03 |
| "Estoque", "Acaba em ~N dias", "previsão {data}" | `projected_balance`, `coverage_days`, `generated_at` | Só texto de tela; a data sai de `generated_at` + `coverage_days` |
| Cartão "Sem fornecedor" no recebimento | `supplier` nulo na linha | Sem mudança |

Divergências em relação aos frames antigos: saem ideal, "crítico", estratégia Abastecer/Esvaziar/Ideal, "Adicionar todos", filtros das recomendações, vendedor por linha (só exibição), responsável pelo recebimento escolhido à mão (agora é quem registra), "Salvar progresso", o pop-up de pendências e a "diferença financeira" (Análise de preços, Onda 3).

### Textos propostos (aprovados com as telas em 2026-12-18)

"Compras sugeridas" (ou "Sugestão de Compras", como está no arquivo), "Acaba em ~N dias", "previsão {dd/mm}", "Abaixo do mínimo", "mínimo N", "estoque", "uso médio", "N kg/dia", "Incluir", "Ver todas as N", "Previsão de acabar", "Uso por dia", "Sem fornecedor", "Sem preço", "N sem preço, fora do total", "Total estimado", "Descartar rascunho", "Salvar rascunho", "Fazer pedido", "Alterações não salvas"; "N de M insumos recebidos", "N entregas a receber", "Estimado no pedido", "Recebido até agora", "Receber entrega", "Registrando entrega", "Quantidade recebida", "Valor total pago", "Não veio", "Não veio nesta entrega", "Data", "Hora", "Total da entrega", "Registrar entrega", "Aguardando", "Entregue", "Entregue em {data} às {hora} · por {nome}", "N insumo(s)", "Ver itens", "Ocultar itens", "Corrigir valor", "Cancelar recebimento", "Insumos do pedido sem fornecedor definido", "Confirmar entrega", "Confira a entrega de {fornecedor} antes de lançar no estoque.", "Total do recebimento", "Data do recebimento", "Hora", "Recebido por {nome}", "Voltar".

# Onda 3 — Listas de compra, Visão Geral e Análise de preços

Página "RistoApp - Board", seção-mãe "Compras (purchasing) — telas aprovadas" (`2163:2260`). Sessão de design da Onda 3 (skill `series`, fase 3), depois das specs de backend [Purchasing 10](../../../specs/purchasing/completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) a [13](../../../specs/purchasing/completed/SPEC-13-PRICE-ANALYSIS-PURCHASING.md). Situação: **aprovado pelo usuário em 2026-12-19**, sem rodada de estados. As telas foram testadas numa página própria ("Compras Onda 3 • Testes (2026-12-19)"), removida depois de mover os frames para o Board.

**Padrão visual:** os frames 01 a 05 seguem o sistema **implementado** (pedido do usuário, 2026-12-19), não os frames antigos: tokens de `frontend/src/shared/assets/style.css` (fundo `#f8f9fa`, `--rs-*`), `BaseCard` (16 px, `px-7 py-6`, `shadow-card`), `BaseSectionHeader` (ícone de 32 px, título de 14 px), `BaseBadge` (6 px, 11 px, com borda; tons `neutral`, `info`, `success`, `danger`, `amber`, `brand`), `BaseTable` (linha de 64 px, cabeçalho `surface-muted`), `BaseSegmentedControl` no tom `brand`, `BaseSelect highlighted`, `BaseChipGroup`, `BaseStatCard`, `BaseTableFooter` e o `AppHeader` de 64 px. Casca: a sidebar `Shell / Sidebar` (`2082:1191`) e um topbar novo, desenhado no frame (não é o `Shell / Topbar`). O frame "Listas de compra 04" é a cópia do "Compra 01 · Nova compra" aprovado (`2112:1725`), a pedido do usuário, e mantém o desenho daquela tela.

### Grupo "1 · Visão Geral e Listas de compra — Onda 3" (`2163:2261`)

| Frame | `node-id` | Link |
|-------|-----------|------|
| Visão Geral 01 · Compras | `2149:2261` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2149-2261 |
| Listas de compra 01 · Listas | `2149:2372` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2149-2372 |
| Listas de compra 02 · Detalhe da lista | `2149:2485` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2149-2485 |
| Listas de compra 03 · Editar lista | `2149:2600` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2149-2600 |
| Listas de compra 04 · Nova compra a partir da lista | `2161:2818` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2161-2818 |

### Grupo "2 · Compra e recebimento" (`2131:1511`), acrescentado

| Frame | `node-id` | Link |
|-------|-----------|------|
| Compra 07 · Análise de preços (compra Concluída) | `2149:2717` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2149-2717 |

A primeira versão (seção "Compras — Onda 3 · Rodada 1", `2138:1725`) foi apagada a pedido do usuário em 2026-12-19.

## Decisões do usuário (2026-12-19)

1. **A recorrência não gera rascunho: vira "Lista de compra".** Uma lista salva com os insumos e um calendário só indicativo ("Próxima compra", selo "Para hoje" na lista). "Fazer compra" abre a **Nova compra** já montada; nada é gravado até salvar ou fazer a compra. Sem geração ao abrir Compras, sem "Expirado", sem aviso da geração.
2. **A lista guarda só os insumos** (sem quantidade, sem fornecedor gravado). Na Nova compra a partir da lista, cada insumo entra com o **fornecedor da última compra** (sem histórico, o vinculado de menor preço: a regra da decisão 11) e a **quantidade zerada** ("0 kg"), a preencher. A tela da lista mostra, por insumo, o fornecedor, a última compra (quantidade e data) e o preço de referência.
3. Nome **"Listas de compra"**; abrir uma lista mostra o **detalhe** (com "Editar lista" e "Fazer compra"); editar abre o formulário (Dados, Quando comprar, Insumos). Situação Ativa/Inativa no lugar de pausar.
4. Sem histórico de compras por lista: o detalhe mostra só a **última compra**.
5. **Lista de listas sem botões:** o nome abre a lista; sem "Fazer compra" nem ⋯ na linha.
6. **Visão Geral:** a lista `/compras` existente ganha os 4 cartões (`BaseStatCard`; "Aguardando recebimento" e "Rascunhos abertos" com atalho), os filtros de período e fornecedor, os botões "Listas de compra" e "Fornecedores" no cabeçalho e o **menu ⋯ de ações por linha** ("Abrir compra", "Receber entrega", "Cancelar compra"; o frame mostra o menu de uma compra Feita). O usuário reordenou no arquivo os cartões e pôs as abas acima deles; o frame vale como está.
7. **Análise de preços** como alternador "Entregas · Análise de preços" no topo da compra Concluída. O resumo tem Estimado, Pago e Diferença, uma **barra** estimado × pago (a parte paga a mais em vermelho) e um **texto explicativo** no lugar de "Efeito do preço": "Os preços subiram R$ 2,70 (+1,3%) nos 5 insumos comparados." e, abaixo, de onde vem o resto da diferença (insumo sem referência e o que não veio). Um cartão por Pedido, com o rodapé "Os preços subiram R$ 2,10 (+3,0%) neste Pedido".
8. **Fornecedores no menu Compras** (aprovado antes): rotas `/compras/fornecedores…`, com redirecionamento das antigas; o botão sai da Visão Geral de Estoque.

## Divergências em relação às specs aprovadas (para a fase 4, a coordenadora) — **aplicadas em 2026-12-19** (ver [`REVISOES-ONDA-3.md`](./REVISOES-ONDA-3.md); a tabela é o registro de origem)

| Spec | Hoje | O desenho pede |
|------|------|----------------|
| [Purchasing 10](../../../specs/purchasing/completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) | Recorrência com calendário que gera, `status` ativo/pausado, `next_occurrence_on` usado na geração, itens com quantidade, unidade ou embalagem e fornecedor (Q1 A) | "Lista de compra": nome, descrição, calendário **indicativo**, situação Ativa/Inativa e **só os insumos**. A leitura devolve, por insumo, o fornecedor sugerido (última compra; sem histórico, o de menor preço vinculado), a última compra (quantidade, unidade e data) e o preço de referência. `problem`: insumo inativo e fornecedor da última compra inativo ou desvinculado. Sem `estimated_total` (não há quantidade). Rever `RECURRENCE_*`, limites e a migração (sem `recurrence_id`/`occurrence_on`/`expired_at` na compra, se a origem virar só `source_list`) |
| [Purchasing 11](../../../specs/purchasing/completed/SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) | Geração em `POST /recurrences/generate`, status `expired`, `PURCHASE_EXPIRED` | **Sai.** No lugar: montar a Nova compra a partir da lista (só na tela, ou uma leitura "itens da lista para a compra"). A compra guarda a origem para "CP-0047 · da lista {nome}" e "Criada a partir da lista {nome}" |
| [Purchasing 12](../../../specs/purchasing/completed/SPEC-12-OVERVIEW-PURCHASING.md) | `status=expired` na lista | Sai o filtro "Expirados"; o resto fica |
| Purchasing 02 (rascunho, Onda 2) | `ck_purchase_items_quantity_positive`: linha com quantidade > 0 | **Pergunta:** a Nova compra a partir da lista vem com **quantidade 0**. (a) Só na tela: salvar e "Fazer compra" pedem para trocar o 0 antes de gravar; (b) o rascunho aceita 0 (migração no `CHECK`) e só "Fazer compra" exige > 0 |
| [Purchasing 05](../../../specs/purchasing/completed/SPEC-05-FRONT-PURCHASES-LIST-PURCHASING.md) (frontend) | "Sem menu ⋮ na linha" | Menu ⋯ com Abrir, Receber entrega (Feita) e Cancelar compra; os outros itens por situação ficam para a spec de frontend |
| [Purchasing 13](../../../specs/purchasing/completed/SPEC-13-PRICE-ANALYSIS-PURCHASING.md) | Resposta com `price_impact` e `price_impact_percent` | Sem mudança de campo; a tela escreve "Os preços subiram/baixaram R$ X (Y%)". O texto do resto da diferença usa as linhas sem referência e as canceladas (já na resposta) |

## Textos propostos (aprovados com as telas)

"Listas de compra", "Guarde os insumos que você compra sempre e monte a compra a partir da lista.", "Nova lista", "Para hoje", "Próxima compra: hoje, sáb 19/12 · depois seg 21/12", "Última compra", "da última compra", "menor preço vinculado", "Sem compras ainda", "Fornecedor inativo: entra sem fornecedor", "Insumo inativo: não entra na compra", "A quantidade de cada insumo é informada na hora da compra.", "Quando comprar", "Começa em", "Excluir lista", "Salvar lista", "Criada a partir da lista {nome} · ainda não salva", "N com quantidade zerada", "CP-0047 · da lista {nome}", "dezembro de 2026", "entregas recebidas em dezembro", "Ver compras feitas", "Ver rascunhos", "Abrir compra", "Receber entrega", "Estimado na compra", "preço de referência no Feito", "soma das entregas recebidas", "pago − estimado", "Pago a mais", "Pago R$ X · N% do estimado", "Os preços subiram R$ X (+Y%) nos N insumos comparados.", "O resto da diferença (R$ X) não é preço: …", "Os preços subiram R$ X (+Y%) neste Pedido", "Valor corrigido", "Sem referência", "Não veio", "fora dos totais".

## Sem frame (descrito apenas; a implementação monta com os padrões do sistema)

- **Nova lista:** o Editar lista sem a linha "Atualizada por…" e com "Começa em" hoje.
- **Diálogos:** excluir lista ("as compras feitas com ela continuam"), sair sem salvar, inativar lista.
- **Estados:** carregando, vazio ("Nova lista"), busca sem resultado, erro com "Tentar novamente", sem permissão (cozinheiro), nome repetido, limite de listas, data no passado, alteração por outra pessoa, insumo repetido; cartões da Visão Geral com erro sem travar a lista, zeros no começo do mês, período inválido; Análise com redução de preço ("Os preços baixaram…", barra com o pago menor que o estimado), sem nada recebido, `PURCHASE_NOT_COMPLETED`.
- **Menu ⋯ por situação:** Rascunho (Abrir, Descartar), Concluída (Abrir, Análise de preços), Cancelada (Abrir).
- **Fornecedores no menu Compras:** só rota, menu e redirecionamento.
- **Celular.**

## Divergências em relação aos frames antigos

Frames antigos (inspiração, não editados): Visão Geral `1544:2021` e `1811:3513`, Avulsas `1544:2548`, Recorrentes `1544:2832`, Nova Compra Recorrente `1580:1190`, Detalhes da Rotina `1544:4566` e `1806:1919`, Análise de Preços `1808:2104`. Saíram: abas Avulsas/Recorrentes, faixa "aguardando recebimento", tabela "Insumos que precisam de reposição" (ideal e crítico), "Todos os responsáveis", ordenação, "Histórico de cancelamentos", coluna "Valor registrado"; cartões de totais das listas, responsável, destinatário, lembrete, horário, canais, vendedor e observação por insumo, "Situação inicial", histórico de pedidos da lista; na Análise, o detalhe expandido (estoque, mínimo, ideal, custo médio, vendedor, observações), busca, ordenação, paginação e "impacto das quantidades".
