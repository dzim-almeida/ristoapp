# Acordo — `inventory` (Fase 1: cadastro de insumos e livro-razão)

_Última atualização: 2026-10-13 ([ADR-001](./adr/ADR-001-CUSTO-MEDIO-UNICO.md): decisões 4, 16, 21 e 23 revisadas) · Status: **fechado** (2026-10-07). As nove specs da §5 estão aprovadas e em backlog; implementação pelo [roteiro](../../specs/inventory/ROTEIRO-IMPLEMENTACAO.md)._

Registra as decisões do planejamento da fase 1 do `inventory`. Serve para retomar o trabalho sem reler a conversa. As specs citam as decisões pelo número.

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| [`README.md`](./README.md) | Plano do time (RFC) da fase 1: categorias, cadastro, unidades e fardos, valoração, livro-razão, ciclo de vida, auditoria, modelo de dados e pontos em aberto |
| [`OBJECTIVE.md`](./OBJECTIVE.md) | Os sete objetivos da fase 1 com critérios de aceite |
| Figma ([`figma/LINKS.md`](./figma/LINKS.md)) | `Visão Geral de Estoque (Light)` (`259-2`) e `Cadastro de Insumo (Light)` (`277-1352`), lidos pelo Figma MCP |
| `@/rules/` | `backend-architecture`, `api-contract` (com as decisões pendentes da §9), `frontend-architecture` |
| `@/docs/{auth,nav,components}/SUMMARY.md`, acordo do `team` | Estado atual e contratos públicos |
| Spec 08 (`auth`) §5, §7 e §8 | Isolamento por tenant, matriz de permissões sugerida, RLS como defesa futura |
| Código | `core/database/base.py`, `core/schemas.py`, `auth/public.py`, `auth/dependencies.py`, `.env.example`, rotas do frontend (`inventory`, `movements`, `settings`), `shared/components/` |

### 1.2. Fatos do sistema que moldaram as decisões

| # | Fato | Fonte |
|---|------|-------|
| F1 | Chave primária é **UUID** (`UUIDPrimaryKeyMixin`); tabela de negócio usa `TenantMixin` (`company_id`, FK `RESTRICT`) e `AuditMixin` (`created_by`). O SQL do plano usa `BIGSERIAL`, `restaurante_id` e `usuario_id` | `core/database/base.py`; Spec 08 §5.1 |
| F2 | Código 100% em inglês: tabelas, colunas e valores de enum do plano (`movimentacoes_estoque`, `SALDO_INICIAL`) precisam de nomes em inglês; só o texto de tela fica em PT-BR | `AGENT.md` §7 |
| F3 | A aplicação e o Alembic usam **o mesmo papel do banco** (`DATABASE_URL` e `DATABASE_URL_MIGRATIONS` só diferem no pooler). Bloquear `UPDATE`/`DELETE` por permissão exigiria um papel novo; o caminho viável é trigger | `backend/.env.example`; plano §9 |
| F4 | O `SecurityContext` vem só do JWT (`user_id`, `company_id`, `role`, `name`); papéis `admin`, `stockist`, `cook`; `require_roles` já existe | Spec 08 §4; `auth/dependencies.py` |
| F5 | Matriz sugerida: consultar insumos (todos); cadastrar e editar (admin, stockist); estornos (só admin). "Precisa ser validada antes de virar regra" | Spec 08 §7 |
| F6 | Entre módulos só pelo `public.py`, em direção única: `inventory → auth` pode, `auth → inventory` não. Criar categorias sugeridas no cadastro da empresa (feito pelo `auth`) quebraria a direção | `backend-architecture` §4 |
| F7 | O histórico de auditoria mostra "quem": o nome do usuário atual está no `SecurityContext`, mas o de outros usuários exige guardar o nome no registro ou uma função nova no `public.py` do `auth` (spec do `auth`) | `auth/public.py` |
| F8 | Decisões pendentes da regra de API, a serem fechadas no primeiro caso: decimal no JSON (proposta: string), parâmetro de ordenação (`sort=-campo`), lista sem paginação para selects | `api-contract` §9 |
| F9 | Ainda não há `Numeric` no código nem extensão do Postgres instalada. O Postgres local é `postgres:16-alpine` (inclui `pg_trgm`); o Neon também oferece `pg_trgm` | `docker-compose.yml`; busca no código |
| F10 | Testes de banco usam `db_session` com rollback por teste; testes de concorrência fazem `commit` e limpam depois. Um trigger que bloqueia `DELETE` afeta essa limpeza | Skill `tdd` §5.1; `tests/conftest.py` |
| F11 | Frontend: a rota `/estoque` já existe (`InventoryView` provisória, NAV-01); `/movimentacoes` é outra feature; `/configuracoes` é só para admin | `features/{inventory,movements,settings}/route.ts` |
| F12 | Componentes disponíveis: `BaseTable`, `BasePagination`, `BaseSelect`, `BaseStatCard`, `BaseOptionCardGroup`, `BaseDialog`, `BaseConfirmDialog`, `BaseDrawer`, `BaseBadge`, `BaseInput` (com slot à direita para sufixo). Não existem área de texto nem abas | `shared/components/` |
| F13 | A branch `feat/inventory` já existe e sai da `develop` | `git merge-base` |

### 1.3. Divergências entre o plano e o Figma

| # | Plano | Figma | Onde decidir |
|---|-------|-------|--------------|
| V1 | Não tem SKU | Campo "SKU / código interno" no cadastro e coluna "ID / código" na lista | Lote 1 |
| V2 | Unidade base `g`, `ml` ou `un` | "Unidade de medida: Quilograma (kg)"; a seção de fardos mostra "Gramas (g)" | Lote 2 |
| V3 | Média ponderada (histórico inteiro, com pergunta aberta sobre período) | "Média dos últimos 3 meses" | Lote 1 |
| V4 | Custo inicial como valor total **ou** preço por unidade | Um campo "Preço inicial" | Lote 2 |
| V5 | Mínimo e máximo sem uso definido (pergunta 4) | Selos IDEAL / BAIXO / CRÍTICO e alerta "abaixo de 10% do mínimo". O exemplo do tomate (1,5 kg com mínimo de 5 kg = 30%) aparece como CRÍTICO | Lote 2 |
| V6 | Lista com saldo, valor em R$, regra e status ativo/inativo | Lista com código, preço médio por kg, saldo, mínimo e nível; sem valor por item nem status ativo/inativo | Lote 4 |
| V7 | Categorias em tela própria, histórico, aviso de nome parecido, "+ Nova categoria", pop-up "cadastrar outro", troca de unidade base | Sem frame para nenhum desses | Lote 4 |
| V8 | — | Sobras prováveis: busca "itens ou lotes", impressora, "Exportar relatório", "Filtros avançados", calendário, tendências (+5,2%), notificação push | Lote 4 |

---

## 2. Decisões

### A. Arquitetura e modelo de dados (lote 1, fechado em 2026-10-07)

| # | Decisão |
|---|---------|
| 1 | **Modelo do plano no padrão do projeto.** Tabelas `inventory_categories`, `inventory_items`, `inventory_item_packages`, `stock_movements` e `inventory_audit_logs`; chave UUID, `company_id` e `created_by` pelos mixins (F1); nomes em inglês (F2). Tipos de lançamento: `INITIAL_BALANCE`, `REVERSAL`, `PURCHASE`, `PRODUCTION_USE`, `WASTE`, `STOCK_ADJUSTMENT` (equivalem a `SALDO_INICIAL`, `ESTORNO`, `ENTRADA`, `SAIDA_PRODUCAO`, `PERDA`, `AJUSTE_INVENTARIO` do plano). Enums como `VARCHAR` + `CHECK` com nome, nunca `ENUM` do Postgres (acrescentar valor é simples e o downgrade não sofre, skill `migration` §3). Rotas em `/api/v1/inventory/...` (`items`, `categories`). |
| 2 | **A auditoria é do `inventory`**: `inventory_audit_logs` com coluna `entity_type` (insumo, categoria, fardo). Se outro módulo precisar de auditoria, a tabela é promovida por ADR. |
| 3 | **Imutabilidade por trigger** (F3). `stock_movements`: `UPDATE` sempre bloqueado; `DELETE` só passa quando o insumo dono do lançamento já não existe, o que só ocorre no cascade da exclusão de insumo recém-criado (plano §7). `inventory_audit_logs`: `UPDATE` e `DELETE` sempre bloqueados. Limitação aceita: como a aplicação é dona das tabelas, o trigger protege contra bug e acidente, não contra quem tem a credencial; um papel de banco separado fica como defesa futura (como o RLS, Spec 08 §8). O comportamento do cascade é conferido com teste descartável antes da spec. |
| 4 | **Custo médio móvel** substitui a "média ponderada" do plano (histórico inteiro) e a "média dos últimos 3 meses" do Figma (V3; responde à pergunta 1 do plano). A cada entrada com custo: novo custo = (saldo × custo atual + valor da entrada) ÷ (saldo + quantidade da entrada). Cada lançamento guarda o custo médio após ele, calculado com a linha do insumo travada (`FOR UPDATE`). Na fase 1 isso é uma coluna a mais; o motor transacional usa sem migração. Na tela, o rótulo é "Custo médio". A regra "Última compra" continua como alternativa por insumo. **Revisada em 2026-10-13 ([ADR-001](./adr/ADR-001-CUSTO-MEDIO-UNICO.md)):** o custo médio móvel é o único critério de valoração; "Última compra" deixa de ser regra e vira informação de todo insumo (último `initial_balance` ou `purchase` não estornado), sem efeito em nenhum valor. |
| 5 | **SKU / código interno opcional** (V1): único por empresa quando preenchido, sem diferenciar maiúsculas, incluído na busca. Sem geração automática. |

### B. Orientações do usuário (2026-10-07)

| # | Decisão |
|---|---------|
| 6 | **A interface aceita kg, g, L, ml e un**; o banco grava sempre na unidade base (`g`, `ml`, `un`) (V2). Detalhes no lote 2. |
| 7 | **Nível de estoque em várias faixas**, mesmo que o exemplo do Figma (alerta a 10% do mínimo) mude (V5). Faixas no lote 2. |
| 8 | **Telas sem Figma são desenhadas pelo agente** (V7), com os componentes e tokens existentes e no estilo dos frames atuais; a spec de cada tela descreve o layout. |

### C. Regras de negócio (lote 2, fechado em 2026-10-07)

| # | Decisão |
|---|---------|
| 9 | **Unidade de medida = base + exibição** (detalha a 6). O select oferece kg, g, L, ml e un. kg e g gravam base `g`; L e ml, base `ml`; un, base `un`. A escolha fica em `display_unit`: mínimo, máximo, estoque inicial e saldo da lista são digitados e exibidos nela ("45,5 kg" na tela, 45.500 g no banco). Trocar kg ↔ g ou L ↔ ml é só exibição e vale sempre; trocar de grandeza é a troca de unidade base (decisão 12). O fator do fardo é digitado em qualquer unidade da mesma grandeza ("Lata contém 1,2 kg" = 1.200 g). |
| 10 | **Custo inicial e arredondamento** (V4). A tela alterna "Valor total" e "Preço por {unidade}"; a API recebe exatamente um dos dois. O valor total é gravado com 2 casas, arredondando a metade para cima; o custo por unidade base é derivado com 8 casas. Quantidades e fatores são digitados com até 3 casas; a base guarda 4. |
| 11 | **Faixas de nível de estoque** (detalha a 7; responde à pergunta 4 do plano). Calculadas na leitura, nunca gravadas: SEM ESTOQUE (saldo ≤ 0), CRÍTICO (saldo ≤ 50% do mínimo), BAIXO (saldo < mínimo), IDEAL (mínimo ≤ saldo ≤ máximo), EXCESSO (saldo > máximo). Limite de 50% fixo na fase 1; o texto "10% do estoque mínimo" do Figma sai. Mínimo e máximo obrigatórios, máximo > mínimo, formulário começa vazio. A lista filtra por faixa. Notificação push fora do escopo. |
| 12 | **Estorno, "recém-criado" e troca de unidade base.** Recém-criado = todos os lançamentos do insumo são `INITIAL_BALANCE` ou `REVERSAL`. O estorno grava quantidade e valor negativos e aponta o original (`reversal_of_id`); lançamento estornado nunca é "última compra". A troca de unidade base roda numa transação, com o insumo travado: estorna o saldo inicial vigente, grava o novo, apaga os fardos antigas sem uso, inativa as usadas e grava as novas informadas. **Nota (2026-12-23):** a troca de unidade base saiu; ver as decisões 23 a 43 do [acordo da unidade e do custo](./ACORDO-UNIDADE-E-CUSTO.md). |
| 13 | **Categorias criadas em tela, por usuário logado** (com ressalva do usuário). Nada é criado junto com a empresa (F6). A tela de categorias e o select vazio oferecem "Usar categorias sugeridas", um `POST` que cria as 6 do plano e ignora as que já existem pelo nome normalizado. A tela de categorias tem **cadastrar, editar e excluir** (além de inativar e reativar). Quem pode: decisão 16. |
| 14 | **Nome parecido.** Normalização no Python (sem acento, minúsculas, espaços colapsados) em `normalized_name`, único por empresa, inativos incluídos. Similaridade por `pg_trgm` sobre `normalized_name`, até 5 resultados, inativos incluídos com aviso para reativar. O limite de similaridade é calibrado com teste descartável ("Mussarela" × "Muçarela") antes da spec. |
| 15 | **Dispositivo.** `device_id` nasce vazio em `stock_movements` e `inventory_audit_logs` e não é preenchido na fase 1; o motor transacional define o conteúdo. |

### D. Permissões e contrato da API (lote 3, fechado em 2026-10-07)

| # | Decisão |
|---|---------|
| 16 | **Matriz de permissões** (responde à pergunta 6 do plano; valida a Spec 08 §7 para a fase 1). Ver insumos, categorias, saldo, nível e histórico: todos. Ver valores em R$ (custo médio, valor do estoque, custo inicial, card "Valor total"): admin e stockist; para o cook a API devolve esses campos como `null` e a tela os esconde. Cadastrar, editar, inativar e reativar insumos e fardos, excluir insumo recém-criado e trocar a unidade base: admin e stockist. ~~Trocar a regra de valoração: **só admin**.~~ (removido em 2026-10-13, [ADR-001](./adr/ADR-001-CUSTO-MEDIO-UNICO.md): não há mais regra a trocar) Categorias (cadastrar, editar, inativar, reativar, excluir, usar sugeridas): **só admin**; o atalho "+ Nova categoria" do formulário aparece só para ele. Excluir categoria só sem insumos vinculados (plano §2); com vínculo, a tela oferece "Inativar" e explica o motivo. |
| 17 | **Rotas e códigos de erro** conforme a §4. Nomes finais fechados em cada spec. O livro-razão não tem rota de leitura na fase 1. |
| 18 | **Fecha a `api-contract` §9.** Decimais como string nos dois sentidos (`"45500.0000"`). Ordenação `sort=campo` / `sort=-campo`, com campos aceitos num enum por rota. Lista sem paginação (`SuccessResponse[list[T]]`) só com limite garantido na spec (opções de categoria: até 200). A primeira spec de backend move as três para o corpo da regra. |
| 19 | **Nome no histórico gravado no registro** (`actor_name`, do `SecurityContext`), F7. Mostra o nome da época, sem mudar o `auth`. |
| 20 | **Concorrência.** Toda operação que depende do estado do livro-razão ou dos fardos trava a linha do insumo (`FOR UPDATE`): exclusão, troca de unidade base, exclusão de fardo, saldo inicial. Nome, SKU e fardo duplicados caem na constraint, cujo nome vira o `409` correspondente (padrão do `auth`). Teste de concorrência real entre exclusão e troca de unidade base do mesmo insumo. |

### E. Frontend (lote 4, fechado em 2026-10-07)

| # | Decisão |
|---|---------|
| 21 | **Lista e cards da Visão geral** (V6, com ajuste do usuário). Colunas: Código · Insumo · Categoria · Saldo · Mínimo · Valor em estoque (com "Custo médio: R$ 45,83 / kg" em segunda linha, **abaixo do valor**) · Nível · ações. A regra de valoração fica só no detalhe (revisado em 2026-10-13, [ADR-001](./adr/ADR-001-CUSTO-MEDIO-UNICO.md): a regra deixa de existir; o detalhe mostra a última compra como informação). Ativos por padrão (revisado em 2026-10-08, Inventory 05 Revisão 3: a lista começa em "Todos os status"); com o filtro de status, inativos aparecem atenuados com selo "Inativo". Para o cook somem o valor e o custo médio (decisão 16). Cards: Valor total em estoque (escondido para o cook), Insumos ativos, **Abaixo do mínimo** (Sem estoque + Crítico + Baixo) e Categorias ativas; sem tendências. **Clicar em "Abaixo do mínimo"** (revisado em 2026-10-08, Inventory 05 Revisão 3: o card deixou de ser botão; o filtro e a ordem ficam na opção "Abaixo do mínimo" do seletor de nível) filtra a lista por esses três níveis e ordena do mais crítico para o menos: Sem estoque → Crítico → Baixo; dentro do nível, menor saldo ÷ mínimo primeiro; empate por nome. O card fica marcado enquanto o filtro vale, e clicar de novo desfaz. A API ganha o valor `below_minimum` no filtro `stock_level` e `sort=stock_level` (gravidade). |
| 22 | **Rotas e telas.** `/estoque` (Visão geral, troca a `InventoryView` provisória; todos), `/estoque/insumos/novo` (cadastro do Figma; admin e stockist), `/estoque/insumos/:itemId` (detalhe e edição: formulário em modo edição, seção "Histórico de alterações" e menu de ações; o cook só lê), `/estoque/categorias` (tabela, diálogo de cadastro e edição, confirmações, "Usar categorias sugeridas"; só admin, aberta por um botão "Categorias" na Visão geral visível só para ele). O "+ Nova categoria" do formulário abre um diálogo, sem sair do cadastro. Categorias ficam fora de Configurações, que hoje redireciona direto para a Equipe. |
| 23 | **Formulário de cadastro.** Figma com ajustes: aviso de nome parecido abaixo do nome (debounce de 300 ms); unidade de medida kg, g, L, ml, un com sufixos que acompanham; "Custo inicial" com alternador "Valor total" / "Preço por {unidade}", obrigatório quando o estoque inicial > 0; ~~cartões "Custo médio" (padrão) e "Última compra";~~ (removidos em 2026-10-13, [ADR-001](./adr/ADR-001-CUSTO-MEDIO-UNICO.md)); texto do alerta explica as faixas ("Crítico com saldo até 50% do mínimo; Baixo abaixo do mínimo"; **revisado em 2026-10-08:** o alerta virou a régua dos 5 níveis com os números do insumo, Inventory 07 Revisão 5); fardos como no Figma (lixeira sem uso, "Em uso" + "Inativar" com uso); ao salvar, "Insumo cadastrado. Deseja cadastrar outro?" ("Sim" limpa tudo, "Não" volta à lista). ~~**O estoquista escolhe a regra no cadastro**; só a troca posterior é do admin (decisão 16).~~ (removido em 2026-10-13, [ADR-001](./adr/ADR-001-CUSTO-MEDIO-UNICO.md)) |
| 24 | **Componentes novos e números.** Spec UI-05 com `BaseTextarea`, `BaseDecimalInput` (pt-BR, casas configuráveis, sufixo de unidade ou R$, sobre o `vue-currency-input` já instalado e sem uso, valor emitido como string) e `BaseSegmentedControl`, mais `shared/utils/decimal.ts` (formatação pt-BR e conta exata com inteiros escalados, só para a prévia "= 1.200 g no estoque"). O frontend envia a quantidade na unidade digitada (`{"quantity": "1.5", "unit": "kg"}`); a API converte e devolve saldo, mínimo, máximo e custo médio também na unidade de exibição. Nenhuma dependência nova. |
| 25 | **Sobras do Figma e textos** (V8). Saem: busca "itens ou lotes", impressora, "Exportar relatório", calendário, tendências e notificação push. "Filtros avançados" vira filtros visíveis na barra (Categoria, Status, Nível). Subtítulo: "Saldo, valor e nível de estoque dos insumos do restaurante." H1 "Visão Geral de Estoque"; breadcrumb pelo `meta` ("Estoque"); sobretítulo "Módulo de suprimentos" mantido. |
| 26 | **A lista segue o padrão da tela de Equipe** (ressalva do usuário; vale sobre o Figma da tabela). Cabeçalho com h1, subtítulo e botão de ação; linha de `BaseStatCard`; um cartão com a barra de filtros (busca com selo "Filtro ativo", `BaseSelect`s, contagem "Exibindo N ..." anunciada), `BaseTable` sem borda própria, linha atenuada para inativo, menu `⋮` por linha (`BaseDropdownMenu`), estados vazios com "Limpar filtros" e "Tentar novamente", `BasePagination` no rodapé; filtros na URL com `router.replace` e busca com debounce; confirmações com `BaseConfirmDialog`; aviso pós-ação por `history.state`. Referência: `features/team/views/TeamView.vue` e componentes (Team 04). Vale também para a tabela de categorias. O `BaseStatCard` ganha variante clicável (botão com `aria-pressed`) na UI-05 para o card "Abaixo do mínimo". |

---

## 3. Consequências

### 3.1. Diferenças em relação ao plano do time (`README.md`)

O plano é do time; o agente só propõe mudanças nele (§6). Até lá, valem as decisões abaixo onde divergem:

| Plano | Acordo |
|-------|--------|
| §5 "Média ponderada" pela soma de todas as entradas com custo | Custo médio móvel, guardado em cada lançamento (4) |
| §9 `BIGSERIAL`, `restaurante_id`, `usuario_id`, nomes em PT | UUID, `company_id`, `created_by`, nomes em inglês (1) |
| §9 bloqueio por "permissão ou trigger" | Trigger, com a limitação registrada (3) |
| §3 sem SKU | SKU opcional (5) |
| §4 unidade base escolhida direto (g, ml, un) | Unidade de medida kg, g, L, ml, un = base + exibição (9) |
| §10 perguntas 1, 4 e 6 | Respondidas pelas decisões 4, 11 e 16 |
| §7 "recém-criado" = só o saldo inicial | Só `INITIAL_BALANCE` e `REVERSAL` (12), para sobreviver à troca de unidade |

### 3.2. Divergências com o Figma resolvidas

V1 (5), V2 (9), V3 (4), V4 (10), V5 (11), V6 (21, 26), V7 (8, 22), V8 (25). A tabela da Visão geral segue a tela de Equipe, não o frame (26).

### 3.3. Efeitos fora do módulo

- `@/rules/api-contract.md` §9: as três decisões pendentes saem dali e entram no corpo da regra (18), nas Specs 01 e 02.
- `AGENT.md` §1 e `@/specs/README.md`: o `inventory` passa a "Em especificação" e ganha índice.
- Componentes: UI-05 (24, 26). O `auth` e a `nav` não mudam.

---

## 4. Endpoints e códigos de erro

Prefixo `/api/v1/inventory`. Rotas fixas antes das rotas com `{id}` (`api-contract` §1.4). Papéis conforme a decisão 16.

### 4.1. Categorias (só admin escreve)

| Método | Rota | Resumo |
|--------|------|--------|
| `GET` | `/categories` | Lista paginada (`search`, `status`) |
| `GET` | `/categories/options` | Ativas, sem paginação (até 200), para o select |
| `POST` | `/categories` | Cadastra |
| `POST` | `/categories/suggested` | Cria as 6 sugeridas, ignorando as existentes (decisão 13) |
| `PATCH` | `/categories/{category_id}` | Renomeia |
| `PATCH` | `/categories/{category_id}/status` | Inativa ou reativa |
| `DELETE` | `/categories/{category_id}` | Exclui categoria sem insumos |

### 4.2. Insumos

| Método | Rota | Resumo |
|--------|------|--------|
| `GET` | `/items` | Lista paginada (`search` em nome e SKU, `category_id`, `status`, `stock_level` com o valor extra `below_minimum`, `sort` com `stock_level` por gravidade, decisão 21) |
| `GET` | `/items/summary` | Números dos cards |
| `GET` | `/items/similar` | Até 5 nomes parecidos (`name`), decisão 14 |
| `POST` | `/items` | Cadastra com saldo inicial e fardos, numa transação |
| `GET` | `/items/{item_id}` | Detalhe |
| `PATCH` | `/items/{item_id}` | Dados cadastrais (nome, SKU, categoria, descrição, mínimo, máximo, unidade de exibição na mesma grandeza) |
| `PATCH` | `/items/{item_id}/valuation-method` | Troca a regra (só admin) |
| `PATCH` | `/items/{item_id}/status` | Inativa ou reativa |
| `POST` | `/items/{item_id}/base-unit-change` | Troca a unidade base (só recém-criado, decisão 12) |
| `DELETE` | `/items/{item_id}` | Exclui insumo recém-criado |
| `GET` | `/items/{item_id}/history` | Auditoria paginada, mais recente primeiro |

### 4.3. Fardos

| Método | Rota | Resumo |
|--------|------|--------|
| `POST` | `/items/{item_id}/packages` | Cadastra |
| `PATCH` | `/items/{item_id}/packages/{package_id}` | Nome e fator (vale para lançamentos futuros) |
| `PATCH` | `/items/{item_id}/packages/{package_id}/status` | Inativa ou reativa |
| `DELETE` | `/items/{item_id}/packages/{package_id}` | Exclui fardo sem uso |

### 4.4. Códigos de erro

| Status | Códigos |
|--------|---------|
| `404` | `CATEGORY_NOT_FOUND`, `ITEM_NOT_FOUND`, `PACKAGE_NOT_FOUND` (inclui registro de outra empresa) |
| `409` | `CATEGORY_ALREADY_EXISTS`, `CATEGORY_IN_USE`, `ITEM_ALREADY_EXISTS`, `SKU_ALREADY_EXISTS`, `ITEM_NOT_NEWLY_CREATED`, `ITEM_INACTIVE`, `PACKAGE_ALREADY_EXISTS`, `PACKAGE_IN_USE` |
| `422` (com `field`) | `CATEGORY_INACTIVE`, `INITIAL_COST_REQUIRED`, `UNIT_NOT_ALLOWED`; mínimo ≥ máximo é `VALIDATION_ERROR` do schema |
| `403` | `FORBIDDEN_ROLE` (já existe no `auth`) |

Acrescentados nas specs, com aprovação do usuário: `CATEGORY_LIMIT_REACHED` (Inventory 01) e `PACKAGE_LIMIT_REACHED` (Inventory 04), ambos `409`. A lista completa e as mensagens ficam em cada spec.

---

## 5. Mapeamento das specs

Uma branch para a série (`feat/inventory`), um commit por spec concluída e um PR para a `develop` no fim (`AGENT.md` §7). Specs escritas e aprovadas **uma por vez**. Ordem de implementação no [roteiro](../../specs/inventory/ROTEIRO-IMPLEMENTACAO.md).

| Ordem | Arquivo | Camada | Conteúdo | Decisões | Depende de |
|-------|---------|--------|----------|----------|------------|
| 1 | `inventory/SPEC-01-STRUCTURE-CATEGORIES-INVENTORY.md` | Backend | Estrutura do módulo, normalização de nome, `inventory_categories` e `inventory_audit_logs` (trigger da auditoria), rotas §4.1, ordenação e lista sem paginação na regra | 1, 2, 3, 13, 16, 17, 18, 19 | Auth 08 |
| 2 | `inventory/SPEC-02-ITEMS-LEDGER-INVENTORY.md` | Backend | `inventory_items`, `inventory_item_packages`, `stock_movements` (trigger, `pg_trgm`), conversão de unidades, custo médio móvel, `POST /items`, `GET /items/{item_id}`, `/items/similar`, valores `null` para o cook, decimais na regra | 1, 3, 4, 5, 9, 10, 12, 14, 15, 16, 18, 20 | 01 |
| 3 | `inventory/SPEC-03-LIST-SUMMARY-INVENTORY.md` | Backend | `GET /items` (saldo, valor, faixas, filtros, `below_minimum`, ordenação por gravidade) e `GET /items/summary` | 11, 16, 21 | 02 |
| 4 | `inventory/SPEC-04-ITEM-LIFECYCLE-INVENTORY.md` | Backend | Edição, regra (admin), status, troca de unidade base, exclusão, fardos §4.3, histórico, teste de concorrência | 3, 12, 16, 19, 20 | 02 |
| 5 | `components/SPEC-05-FORM-INPUTS-UI.md` | Frontend | `BaseTextarea`, `BaseDecimalInput`, `BaseSegmentedControl`, `BaseStatCard` clicável, `shared/utils/decimal.ts` | 24, 26 | UI-01 a 04 |
| 6 | `inventory/SPEC-05-FRONT-OVERVIEW-INVENTORY.md` | Frontend | `/estoque`: cards, filtros, tabela no padrão Equipe, paginação, cook sem valores; inativar e reativar pela lista (os botões "Categorias" e "Novo Insumo" entram nas 06 e 07) | 16, 21, 25, 26 | 01, 03, 04 (status), UI-05 |
| 7 | `inventory/SPEC-06-FRONT-CATEGORIES-INVENTORY.md` | Frontend | `/estoque/categorias` e diálogo de categoria reutilizável | 13, 16, 22, 26 | 01, 02 (`item_count`, `CATEGORY_IN_USE`; Inventory 01 §8), 05, UI-05 |
| 8 | `inventory/SPEC-07-FRONT-ADD-ITEM-INVENTORY.md` | Frontend | `/estoque/insumos/novo` | 9, 10, 11, 14, 22, 23, 24 | 02, 06, UI-05 |
| 9 | `inventory/SPEC-08-FRONT-ITEM-DETAIL-INVENTORY.md` | Frontend | `/estoque/insumos/:itemId` | 12, 16, 19, 22 | 04, 07 |

Testes descartáveis no scratchpad antes de entregar a spec correspondente: trigger da auditoria (01); cascade pelo trigger do livro-razão e limite do `pg_trgm` com "Mussarela" × "Muçarela" (02).

Verificação final ponta a ponta (skill `verify`), detalhada no roteiro: categorias sugeridas; cadastro de "Milho em conserva" (Lata 1,2 kg, 10 latas por R$ 129,00 → 12 kg, R$ 129,00, R$ 10,75/kg); aviso de nome parecido; níveis, filtro "Abaixo do mínimo" e ordenação; exclusão e troca de unidade de recém-criado; histórico; estoquista sem categorias e sem troca de regra; cook sem valores; segunda empresa sem acesso.

---

## 6. Pontos pendentes

Os lotes 1 a 5 foram fechados em 2026-10-07 (o 5 aprovou a §5, o roteiro e o commit dos documentos ao fim do planejamento).

### 6.1. Confirmações menores (fechadas na própria spec, se não houver objeção)

- Nomes finais de colunas, schemas e códigos de erro (§4 é a base).
- Layout das telas sem Figma (decisão 8), descrito em cada spec de frontend.
- **Proposta de revisão do plano do time** (`README.md`) para refletir a §3.1. O agente só propõe; o time decide.

### 6.2. Histórico da pauta

| Lote | Tema | Situação |
|------|------|----------|
| ~~1~~ | ~~Arquitetura e modelo de dados~~ | Fechado em 2026-10-07: decisões 1 a 5 |
| ~~2~~ | ~~Regras de negócio~~ | Fechado em 2026-10-07: decisões 9 a 15 |
| ~~3~~ | ~~Permissões e contrato da API~~ | Fechado em 2026-10-07: decisões 16 a 20 |
| ~~4~~ | ~~Frontend~~ | Fechado em 2026-10-07: decisões 21 a 26 |
| ~~5~~ | ~~Fechamento~~ | Fechado em 2026-10-07: §5 |

---

## 7. Fora do escopo (registrado)

Do plano (§1) e do `OBJECTIVE.md`:

- Fornecedores e vínculo insumo × fornecedor.
- Interface do motor transacional: modal de movimentação rápida, saídas manuais, cards e histórico filtrável.
- Lotes, compras e notas fiscais.
- Produtos de venda, fichas técnicas, inventário, perdas e relatórios gerenciais.

Do acordo:

- Notificação push e alertas fora da lista de insumos (11, 25).
- Limite da faixa Crítico configurável por empresa ou por insumo (11: fixo em 50%).
- Papel de banco separado para a imutabilidade e RLS (3; Spec 08 §8).
- Preenchimento de `device_id` (15).
- Tendências nos cards, "Exportar relatório" e busca de lotes (21, 25).
- Tela do livro-razão e rota de leitura dos lançamentos (17): motor transacional.
- Categorias em Configurações com índice de páginas (22).
- Estoque inicial a custo zero (bonificação): o custo inicial é sempre maior que zero (Inventory 02 D5). Fica junto com fornecedores, fora da fase (usuário, 2026-10-07).
