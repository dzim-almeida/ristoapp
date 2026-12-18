# Links dos frames no Figma — `purchasing` (Fornecedores)

Arquivo: **RistoApp** (`fileKey` `uQ1EIUdvEy6pG1Uu570cXb`). Frames lidos e escritos pelo Figma MCP (skill `design` §1.1). Sem SVG versionado.

## Fornecedores (página "RistoApp - Board", seção "Fornecedores — Rodada 1 · Lista, Cadastrar e Editar", `2092:1190`)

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

Página "RistoApp - Board", seção **"Pedidos e Recebimento — Onda 2 · aprovado (2026-12-18)"** (`2131:1511`), à direita da seção de Fornecedores. Sessão de design da Onda 2 ([specs](../../../specs/purchasing/README.md); backend da Onda 2: `SPEC-02-ORDERS-DRAFTS`, `SPEC-03-RECOMMENDATIONS` e `SPEC-04-RECEIPTS`; neste texto, "Purchasing 02 a 04" são essas, não as specs de frontend de Fornecedores com os mesmos números). Situação: **aprovado pelo usuário em 2026-12-18**. As telas foram testadas numa página própria ("Pedidos e Recebimento • Testes"), que foi removida depois de mover os frames. Reaproveita a casca `Shell / Sidebar` (`2082:1191`) e `Shell / Topbar` (`2082:1285`) e os padrões de Fornecedores; o modal segue o `BaseDialog`; ícones Lucide.

| Frame | `node-id` | Link |
|-------|-----------|------|
| Pedidos 01 · Novo pedido | `2112:1725` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2112-1725 |
| Pedidos 02 · Receber pedido | `2132:1726` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2132-1726 |
| Pedidos 03 · Confirmar entrega | `2132:1965` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2132-1965 |
| Pedidos 04 · Confirmar entrega · muitos insumos | `2124:1725` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2124-1725 |
| Pedidos 05 · Entrega confirmada · itens abertos | `2126:1740` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2126-1740 |
| Pedidos 06 · Concluir pedido | `2134:1838` | https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2134-1838 |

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
