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
