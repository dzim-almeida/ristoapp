# Acordo — Grupos de insumos e categorias das fichas (`inventory` + `tech-spec`)

_Última atualização: 2026-12-12 · Status: fechado (lotes 1 a 4 e decisões leves confirmadas pelo usuário). Pendências do desenho em §6._

Decisão de arquitetura: [ADR-003](./adr/ADR-003-GRUPOS-DE-INSUMO.md) (aceita em 2026-12-12).

## 1. Contexto

### 1.1. Pedido do usuário

- **Estoque:** todo insumo pertence a um **grupo**; a categoria é opcional. Cada grupo tem as suas categorias, criadas no detalhe do grupo por uma tabela de relação. Até **10 grupos** por empresa e até **15 categorias** por grupo. O filtro da Visão Geral passa a ser por grupo (todos ou específicos) e **muda os valores dos cards**. O botão "Categorias" vira "Grupos" e leva à tela de grupos.
- **Fichas técnicas:** dois grupos fixos e imutáveis, **Pratos** e **Produção**, cada um com até **15 categorias**. A ficha de prato só escolhe categorias de Pratos; a de produção, só as de Produção. Abas entre o header e a tabela separam os dois grupos.
- **Migração:** cada insumo recebe um grupo criado a partir da sua categoria (decisão 6), e o produzido segue a decisão 10.

### 1.2. Fatos do sistema que moldaram as decisões

| Fato | Fonte |
|------|-------|
| `inventory_items.category_id` é `NOT NULL`, FK `RESTRICT` para `inventory_categories` | `backend/src/modules/inventory/database/model.py:136` |
| Limite atual: 200 categorias por empresa (insumo e ficha) | `inventory/constants.py:6`, `recipes/constants.py:6` |
| `recipes.category_id` é `NOT NULL`; os dois grupos já existem como `recipe_type` (`final_dish`, `sub_recipe`) | `recipes/database/model.py:62` e `:95` |
| O contrato público do estoque entrega `category` como texto obrigatório, lido por vendas e gravado como `category_name NOT NULL` no snapshot da contagem | `inventory/services/stock_items.py:62`, `sales/services/options.py:35`, `stock_count/database/model/items.py:85` |
| Já existe "grupo" na contagem (`stock_count_groups`): conceito diferente, só de nome | `stock_count/database/model/groups.py` |
| A importação de insumos exige a coluna "Categoria" | `inventory/services/imports.py:26` |
| O insumo produzido (sub-receita) cai hoje na categoria de sistema "Semi-preparados", criada uma vez por empresa | `inventory/services/semi_prepared.py:68`, `inventory/constants.py:11` |
| A ADR-002 já trocou o vocabulário de tela: "Produzido(s)" (selo e filtro) e "Produção" (tipo da ficha); manteve o nome da categoria "Semi-preparados" por ser dado | [ADR-002](./adr/ADR-002-NOMENCLATURA-DE-INSUMOS-E-FICHAS.md) §2 e §3 |
| A lista `GET /items` filtra por `category_id`, e `GET /items/summary` traz os cards (valor em estoque, insumos ativos, abaixo do mínimo, categorias ativas) | `.agent/docs/inventory/SUMMARY.md` (Inventory 03) |

## 2. Decisões

### Escopo

1. **Contagem e CMV ficam fora desta série.** `stock-count` não é tocado e a opção "Entra no CMV" do grupo **não existe** (sem coluna, sem tela). Registrado em §7.
2. **Limites:** 10 grupos por empresa; 15 categorias por grupo (nos grupos de insumo e em cada grupo de ficha). A empresa garante a paridade dos dados atuais com esses limites. Valem na criação, no serviço; a migração não os aplica.
3. **Ficha:** cada ficha tem **uma categoria obrigatória** (continua `recipes.category_id NOT NULL`), do grupo que corresponde ao tipo dela.
4. **CMV histórico:** adiado junto com a decisão 1.

### Dados

5. **A categoria não sai do insumo.** `inventory_items` ganha `group_id` (obrigatório) e `category_id` passa a ser opcional.
6. **Migração (corrigido).** ~~Categoria vira grupo e sai do insumo.~~ Para cada insumo, a migração cria um grupo com o nome da sua categoria (se já existe um com o mesmo nome normalizado, reaproveita) e atribui o insumo a ele. O insumo **mantém a própria categoria**, mesmo que redundante com o grupo. Cada categoria fica vinculada ao grupo que nasceu dela.
7. **Categoria ↔ grupo no estoque: tabela de relação (N:N).** Nova tabela `inventory_group_categories (group_id, category_id)`; `inventory_categories` continua como está (renomear, inativar). A categoria pode estar em mais de um grupo. Criar a categoria no detalhe do grupo cria e vincula. O insumo só pode ter uma categoria vinculada ao grupo dele (regra no serviço). Desvincular uma categoria usada por insumo do grupo → `409`.
8. **Categoria opcional × contrato público.** O `category` do `inventory/public.py` (`StockItemInfo`) continua texto e, sem categoria, devolve o **nome do grupo**. Nenhum consumidor (vendas, contagem, operacional) muda. O campo `group` no `public.py` fica para quando houver consumidor.
9. **Categorias de ficha ↔ grupos fixos: mesmo padrão.** Tabela `recipe_category_groups (group, category_id)` com `group` fixo em `dish` ou `production`. A categoria pode estar nos dois grupos; cada grupo tem até 15. A ficha só aceita categoria vinculada ao grupo do tipo dela (`final_dish` → `dish`, `sub_recipe` → `production`). A migração vincula cada categoria aos tipos em que ela já é usada (sem duplicar).
10. **Grupo do insumo produzido (corrigido).** O grupo de sistema se chama **Produção** (não "Semi-preparado"), criado sozinho uma vez por empresa, achado pelo nome normalizado. Conta nos 10, mas a criação do sistema ignora o limite. Não pode ser renomeado nem excluído. A **categoria do insumo produzido é a categoria da sub-receita** na ficha técnica: o sincronismo procura em `inventory_categories` uma categoria com o mesmo nome normalizado (cria se não existir), vincula ao grupo Produção e atribui ao insumo. Mudou a categoria da ficha, muda a do insumo. Grupo e categoria do insumo produzido ficam travados para edição direta (`SEMI_PREPARED_MANAGED_BY_RECIPE`, como nome, status e unidade).
11. **Ciclo de vida do grupo: renomear e excluir.** Sem inativar. Só exclui grupo sem insumos (`409 GROUP_IN_USE`, com a contagem). O grupo de sistema Produção não renomeia nem exclui.
12. **Importação de insumos.** "Grupo" obrigatória; "Categoria" opcional e só vale se estiver vinculada ao grupo da linha. Grupo ou categoria inexistente bloqueia a linha ("cadastre antes em Grupos"). A importação não cria grupo nem categoria.
13. **Filtro de grupos muda os cards.** `GET /items` e `GET /items/summary` aceitam `group_id` repetido (qualquer um dos grupos); sem o parâmetro, valem todos os grupos. Os cards (valor em estoque, insumos ativos, abaixo do mínimo e categorias ativas, esta como as categorias ativas vinculadas aos grupos escolhidos) respeitam o filtro de grupo. O contrato aceita lista, o que cobre seleção única e múltipla; **o formato do controle e a forma de os cards mostrarem o recorte saem da sessão de design** (§6).
14. **Texto "Semi-preparados" vira "Produção".** O nome da categoria de sistema e do grupo é **Produção**, mesmo que se confunda com o item de menu e com a aba das fichas. Identificadores (`semi_prepared`, `?tipo=semi-preparado`) e URLs não mudam. O selo e o filtro "Produzido(s)" da ADR-002 ficam como estão, salvo o usuário dizer o contrário (§6).

### Regras de detalhe (decisões leves, confirmadas em bloco)

15. **Papéis:** admin escreve grupos e vínculos de categoria. Estoquista e cozinheiro leem.
16. **Rotas e telas do estoque:** `/estoque/grupos` (lista, com busca e a contagem de insumos) e `/estoque/grupos/:groupId` (detalhe, com as categorias). A rota `/estoque/categorias` sai. No detalhe, "Adicionar categoria" cria e vincula, ou vincula uma existente; renomear e inativar a categoria ficam no detalhe e valem para todos os grupos onde ela está.
17. **Categorias sugeridas do estoque:** o "Usar categorias sugeridas" some junto com a tela antiga.
18. **Cadastro e edição do insumo:** "Grupo" obrigatório e "Categoria" opcional, que só lista as do grupo escolhido. Com um só grupo na empresa, ele vem escolhido. Trocar o grupo é permitido a admin e estoquista; se a categoria atual não está no novo grupo, o formulário a limpa e a API recusa a incoerência (`422 CATEGORY_NOT_IN_GROUP`).
19. **Tabela da Visão Geral:** ganha a coluna "Grupo"; a categoria continua. O seletor de tipo continua.
20. **Fichas técnicas:** abas "Pratos" e "Produção" abaixo do header e acima da tabela, com o estado na URL. Cada aba mostra só as fichas do tipo e só as categorias do grupo. O formulário escolhe as categorias do grupo do tipo da ficha. A tela "Categorias de Ficha" ganha as mesmas abas, cada uma com o limite de 15.
21. **Importação de fichas:** a categoria da planilha só vale se estiver vinculada ao grupo Pratos; fora disso a ficha é bloqueada.
22. **Categoria "Semi-preparados" antiga:** depois da migração, se ficar sem insumos, é excluída; se ainda tiver, continua como está.
23. **Fora das mudanças:** operacional (aparelho da cozinha), vendas e contagem não mudam. A contagem segue montando listas por categoria.
24. **Nome do grupo único por empresa**, comparando sem acento e sem diferença de maiúsculas, como a categoria. Vale também na migração.
25. **Auditoria:** criar, renomear e excluir grupo, e vincular ou desvincular categoria, gravam auditoria como as categorias de hoje. A troca de grupo do insumo entra no histórico dele.

> **Revisão 1 (2026-12-12) — exceção à decisão 8 (Inventory 47 D9, aprovada pelo usuário):** `ItemListOut.category` pode ficar nulo quando o insumo não tem categoria, e a lista de opções de vendas (`sales/services/options.py`) ganha uma linha para tratar o nulo. O `category` do `public.py` continua texto, com o nome do grupo como fallback; só esse ponto de vendas muda.
>
> **Revisão 2 (2026-12-12) — migração e downgrade (Inventory 46, aprovada):** o grupo de sistema é marcado por `is_system` (D1, no lugar de "achado pelo nome" da decisão 10); "Produção" é nome reservado e a categoria de insumo comprado com esse nome vira o grupo "Produção (comprados)" (D2, fecha o risco de §6); categoria sem insumo não ganha grupo (D3); o `downgrade` recusa quando há auditoria de grupo (D6, nota na ADR-003 §5).

> **Revisão 3 (2026-12-30), [ADR-005](./adr/ADR-005-NOMENCLATURA-PREPARO.md) e Inventory 70:** nas decisões 10 e 14, o grupo "Produção" passa a se chamar **"Preparos"**. Os dois nomes ficam reservados.

## 3. Consequências: telas e estados (insumo do design)

**No escopo da sessão de design** (decisão do usuário): ver grupos, criar grupos, filtro na Visão Geral de Estoque e separação estrita dos grupos nas fichas. Frames existentes: Visão Geral de Estoque (`259-2`) e Visão Geral Fichas Técnicas (`398-1472`) são a base.

| Tela | Estados a desenhar |
|------|--------------------|
| **Lista de Grupos** (`/estoque/grupos`) | carregando; lista (nome, nº de categorias, nº de insumos, data); busca; vazia (empresa nova); erro; limite atingido (10/10: "Novo grupo" desabilitado com a explicação); grupo de sistema Produção (marcado, sem renomear nem excluir); somente leitura (estoquista e cozinheiro, sem ações) |
| **Criar e renomear grupo** (diálogo) | vazio; nome duplicado (`409`); limite atingido; salvando; erro |
| **Excluir grupo** (confirmação) | sem insumos (confirma); com insumos (`409 GROUP_IN_USE`: explica e orienta mover os insumos) |
| **Detalhe do grupo** (`/estoque/grupos/:groupId`) | categorias vinculadas; "Adicionar categoria" (criar nova ou vincular existente); desvincular; renomear e inativar a categoria; limite 15/15; categoria em uso no grupo (`409`); grupo Produção (categorias vêm das fichas); somente leitura |
| **Visão Geral de Estoque com grupos** | filtro de grupos ("Todos os grupos" e específicos); **cards recalculados pelo recorte**; como o recorte aparece nos cards; filtro de categoria dependente dos grupos; coluna "Grupo"; vazio com filtro; a sessão deve propor 2 ou 3 formatos para o filtro (decisão 13) |
| **Fichas Técnicas com abas** | abas "Pratos" e "Produção" entre o header e a tabela; filtro de categoria só do grupo da aba; vazio por aba; os cards do painel seguem a aba ativa (proposta, §6) |

**Sem frame** (o frontend segue a UI-01 e os frames existentes): campo "Grupo" e categoria opcional no cadastro e na edição do insumo, importações (insumos e fichas), formulário de ficha com as categorias do grupo, tela "Categorias de Ficha" com abas.

## 4. Endpoints e códigos de erro (rascunho; as specs fecham caminhos e códigos)

**`inventory`** (`/api/v1/inventory`)

| Rota | Quem | Notas |
|------|------|-------|
| `GET /groups`, `GET /groups/options`, `GET /groups/{id}` | todos | lista com `item_count`, `category_count`, `is_system`; detalhe com as categorias vinculadas |
| `POST /groups`, `PATCH /groups/{id}`, `DELETE /groups/{id}` | admin | `GROUP_NAME_ALREADY_EXISTS`, `GROUP_LIMIT_REACHED`, `GROUP_IN_USE`, `GROUP_SYSTEM_LOCKED` |
| `POST /groups/{id}/categories`, `DELETE /groups/{id}/categories/{category_id}` | admin | cria e vincula, ou vincula; `GROUP_CATEGORY_LIMIT_REACHED`, `CATEGORY_IN_USE_IN_GROUP` |
| `POST/PATCH /items` | admin e estoquista | `group_id`; `CATEGORY_NOT_IN_GROUP` (422) |
| `GET /items`, `GET /items/summary` | todos | `group_id` repetido |

**`recipes`** (`/api/v1/recipes`): categorias com `group` (`dish` ou `production`); vincular e desvincular por grupo (admin); `POST/PATCH /recipes` valida a categoria contra o grupo do tipo (`CATEGORY_NOT_IN_RECIPE_GROUP`, 422); `GET /recipes/categories/options` por grupo.

## 5. Mapeamento das specs

Numeração: `inventory` continua em 46 (a última concluída é a 45), `tech-spec` em 20.

| Ordem | Spec | Camada | Conteúdo | Depende de |
|-------|------|--------|----------|------------|
| 1 | Inventory 46 | Backend | Tabelas `inventory_groups` e `inventory_group_categories`; `group_id` nulo no insumo com a migração dos dados (decisões 6, 10 e 22); rotas de grupos e vínculos, limites, auditoria | — |
| 2 | Inventory 47 | Backend | `group_id` obrigatório no insumo e `category_id` opcional; cadastro, edição e importação com grupo; filtro e resumo por grupo; `public.py` com o fallback do `category`; produzido com grupo e categoria travados | 46 |
| 3 | Tech-spec 20 | Backend | `recipe_category_groups` e a migração; regras e limites; categoria da ficha por grupo; importação de fichas; sincronismo da categoria da sub-receita com o insumo produzido | 47 |
| 4 | Inventory 48 | Frontend | Lista de Grupos, criar, renomear, excluir e detalhe do grupo | 46 e design |
| 5 | Inventory 49 | Frontend | Visão Geral com filtro de grupos e cards, coluna "Grupo", cadastro e edição do insumo com grupo, importação | 47, 48 e design |
| 6 | Tech-spec 21 | Frontend | Abas Pratos e Produção, categorias por grupo no formulário e em "Categorias de Ficha" | 20 e design |

Roteiro (`ROTEIRO-IMPLEMENTACAO.md`): **em espera**, só depois da volta do design (skill `series` fase 4).

## 6. Pontos pendentes

- **Desenho:** formato do filtro de grupos (múltiplo, único ou chips); como os cards mostram o recorte; se o detalhe do grupo está no escopo do design (a coordenadora o incluiu, por ser onde a categoria é criada); se os cards do painel das fichas seguem a aba ativa.
- **Texto:** confirmar se "Produção" substitui também o selo e o filtro "Produzido(s)" da ADR-002, ou só o nome da categoria e do grupo (decisão 14). A leitura atual é a segunda.
- **Migração:** uma categoria de insumo comprado chamada "Produção" cai no grupo de sistema e mistura os insumos; tratar na spec Inventory 46. Definir o `downgrade` (grupo volta a categoria).
- **ADR-003** aguarda a aprovação do usuário; depois, atualizar o `AGENT.md` §1 e o `CODEMAP.md`.

## 7. Fora do escopo (registrado)

- Contagem de estoque (`stock-count`), inclusive o texto "semi-preparado" do `MeasureItemCard.vue`, e tudo que dependa de grupo na contagem.
- Opção "Entra no CMV" do grupo e o recálculo do CMV histórico (decisões 1 e 4).
- Campo `group` no `public.py` do estoque (decisão 8).
- Grupo no aparelho operacional e nas vendas.
