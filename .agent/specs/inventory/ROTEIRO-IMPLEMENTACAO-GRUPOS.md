# Roteiro de implementação — Grupos de insumos (série `inventory` e `tech-spec`)

_Criado em 2026-12-12. **Situação (2026-12-12): as seis specs estão implementadas (backend 46, 47 e Tech-spec 20; frontend 48, 49 e Tech-spec 21); falta a verificação ponta a ponta do §5 com backend real, que não rodou (sem Python 3.14 no ambiente).** As seis specs da série estão escritas e **aprovadas pelo usuário** (46, 47 e Tech-spec 20 em 2026-12-12; 48, 49 e Tech-spec 21 em 2026-12-12, com a Revisão 1 da Inventory 46 e a Revisão 1 da Tech-spec 20). Implementação conduzida **em uma sessão só, em sequência** (opção C da skill `series`), no Opus 5.5. O funcionamento e as decisões estão no [acordo](../../docs/inventory/ACORDO-GRUPOS.md) e na [ADR-003](../../docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md)._

Este roteiro diz ao agente **em que ordem** implementar a série, **qual módulo** cada passo ativa na skill `doc`, **o que conferir** antes de passar ao próximo e **o que fazer ao fechar**. Ele não substitui as specs: o que fazer está nelas.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Siga o `AGENT.md` §3 e a skill `doc` para **cada** spec: ler os docs do módulo, ativar a spec em `@/specs/active/` (uma por vez), implementar, revisar (skill `code-review`, formato da §3), concluir, documentar.
2. A série atravessa dois módulos (`inventory` e `tech-spec`, código em `recipes`). A coluna "Módulo" da §3 é o que a skill `doc` usa no passo 1.
3. **Ao retomar numa sessão nova**, abra este arquivo e siga do primeiro passo da §3 que ainda não está em `completed/`.
4. **Branch:** `feat/inventory-groups`, a série inteira; **um commit por spec concluída** e **um único PR** para a `develop` no fim (`AGENT.md` §7; o PR só com pedido do usuário).
5. **Escopo:** qualquer código de produção fora de "Arquivos afetados" da spec é divergência: pare e pergunte (`AGENT.md` §7). As specs já aprovaram os pontos que cruzam módulos (Inventory 47 D9: `sales/services/options.py`; Tech-spec 20 D1: contrato do `inventory`).

### 1.1. ADR-003 aceita

A [ADR-003](../../docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md) foi **aceita pelo usuário em 2026-12-12**. As linhas de `inventory` e `tech-spec` do `AGENT.md` §1 já dizem que a série está em implementação (o `CODEMAP.md` é por módulo e não muda). Ao concluir a série, ajuste as duas linhas do `AGENT.md` §1 para "Implementado (até Inventory 49)" e "(até Tech-spec 21)" (§6).

### 1.2. Leitura obrigatória antes do passo 1

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/inventory/ACORDO-GRUPOS.md`](../../docs/inventory/ACORDO-GRUPOS.md) | Decisões numeradas (1 a 25) citadas pelas specs; §3 (mudanças de premissa), §5 (mapeamento) e §6 (pontos do desenho, já resolvidos) |
| [`@/docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md`](../../docs/inventory/adr/ADR-003-GRUPOS-DE-INSUMO.md) | Migração e `downgrade` (§5), limites (§3.2) |
| [`@/docs/inventory/figma/LINKS.md`](../../docs/inventory/figma/LINKS.md) e [`@/docs/tech-spec/figma/LINKS.md`](../../docs/tech-spec/figma/LINKS.md) | Os frames aprovados com `node-id`; as telas se leem por eles (skill `design`) |
| [`@/docs/_shared/learn/README.md`](../../docs/_shared/learn/README.md) e os `learn/` de `inventory` e `tech-spec` | Ambiente (Postgres local, `alembic` do host, nomes de teste únicos) e aprendizados das telas que a série reescreve |
| [`@/skills/environment/SKILL.md`](../../skills/environment/SKILL.md) | Antes da suíte do backend, de validar migração e de verificar no navegador |

---

## 2. Visão geral

```mermaid
flowchart LR
  I46["1. Inventory 46<br/>grupos e vínculos (BE)"] --> I47["2. Inventory 47<br/>grupo obrigatório (BE)"]
  I47 --> T20["3. Tech-spec 20<br/>categorias de ficha por grupo (BE)"]
  I46 --> I48["4. Inventory 48<br/>telas de grupos (FE)"]
  I47 & I48 --> I49["5. Inventory 49<br/>grupo no insumo (FE)"]
  T20 --> T21["6. Tech-spec 21<br/>abas Pratos e Produção (FE)"]
```

Dois ramos que não dependem um do outro: **insumos** (46 → 47 → 48 → 49) e **fichas** (47 → 20 → 21). A ordem da §3 é linear de propósito (uma spec ativa por vez, uma branch). O frontend entra **depois** do backend: a 48 só precisa da 46, mas começar pela 48 antes de a 47 sair deixaria a Visão Geral entre dois contratos.

---

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| 1 | [Inventory 46](./completed/SPEC-46-ITEM-GROUPS-INVENTORY.md) — grupos, vínculos e migração dos dados | `inventory` | Backend | — | `tdd`, `migration` |
| 2 | [Inventory 47](./completed/SPEC-47-ITEM-GROUP-REQUIRED-INVENTORY.md) — grupo obrigatório no insumo, categoria opcional | `inventory` | Backend | 46 | `tdd`, `migration` |
| 3 | [Tech-spec 20](../tech-spec/completed/SPEC-20-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md) — categorias de ficha por grupo, categoria do produzido, resumo por tipo | `tech-spec` | Backend | 47 | `tdd`, `migration` |
| 4 | [Inventory 48](./completed/SPEC-48-FRONT-ITEM-GROUPS-INVENTORY.md) — telas de grupos | `inventory` | Frontend | 46 | `tdd`, `design` |
| 5 | [Inventory 49](./completed/SPEC-49-FRONT-ITEM-GROUP-FIELDS-INVENTORY.md) — grupo no insumo: filtro, coluna, cadastro, edição, importação | `inventory` | Frontend | 47 e 48 | `tdd`, `design` |
| 6 | [Tech-spec 21](../tech-spec/completed/SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md) — abas Pratos e Produção e categorias por grupo | `tech-spec` | Frontend | 20 | `tdd`, `design` |

Todas terminam com a skill `code-review` e a §6 da skill `doc`. Os passos com tela (4, 5 e 6) terminam também com a skill `verify` no fluxo da própria tela (a verificação ponta a ponta de toda a série fica na §5).

### 3.1. Pontos de atenção por passo

**Passo 1 — Inventory 46**
- **Cabeça do Alembic:** `a5ec30c7b330` na hora de escrever (revisão de merge). Confirmar com `uv run alembic heads`; a série traz **quatro** migrações encadeadas: 46, 47, Tech-spec 20 `<rev1>` (cria `recipe_category_groups`) e `<rev2>` (revisão de dados do `inventory`, com `down_revision = <rev1>`). **Nunca editar migração já aplicada.**
- Validar a migração e o `downgrade -1` só em banco local ou de testes, **perguntando antes** de rodar o `downgrade` (`AGENT.md` §6.2). Diga que ele apaga os dados das tabelas que desfaz. Se a permissão recusar, "não verificado" com o motivo.
- Aplicada a Revisão 1 (vincular categoria inativa é permitido: sem `422 CATEGORY_INACTIVE`); o caso 41 da 46 já vale `201`.
- Teste de migração em banco próprio (`TEST_DB=local`).

**Passo 2 — Inventory 47**
- Mexe em muitos testes existentes (§10.0 da spec): `conftest.py` do `inventory` ganha `group_a`/`group_b`; `production`, `sales` e `stock_count` usam os helpers (`insert_group`, `insert_link`). `grep -rn "InventoryItem(" backend/tests` antes de começar.
- **Outro módulo, já aprovado (D9):** `backend/src/modules/sales/services/options.py` trata `category` nulo. Só esse ponto.
- `category_name` de movimentação, lote e etiqueta continua `str` (D5): nenhuma tela dessas muda.
- Scripts `seed_count_and_label.py` e `seed_verification.py` ganham o grupo "Geral"; confira que a verificação do §5 os usa.

**Passo 3 — Tech-spec 20**
- Toca o `inventory` (`semi_prepared.py`, `public.py`, `constants.py`: sai `SEMI_PREPARED_CATEGORY_NAME`) e o `.agent/rules/backend-architecture.md` (contrato com `set_semi_prepared_category`): tudo previsto na spec (D1, aprovada).
- **Revisão 1 (resumo por tipo):** `GET /recipes/summary` com `recipe_type`, `without_shelf_life` e `counts`; casos 54 a 60. É o que a Tech-spec 21 consome: **entregar antes do passo 6**.
- O aparelho da cozinha não muda (`list_recipe_category_options` sem `group` devolve o de hoje).

**Passo 4 — Inventory 48**
- Remove a tela de categorias e seus composables; o botão "Categorias" vira "Grupos" para os três papéis; `/estoque/categorias` sai (sem redirecionamento, D9). Breadcrumb estático ("Grupo").
- **Transitório:** o link "Reativar categoria" de `ImportItemsView` passa a apontar para Grupos; a 49 reescreve o bloco (§11.7 da 48).
- `CategoryFormDialog` e `useSaveCategory` seguem em uso (renomear no detalhe do grupo).
- Lucide `Unlink`: o ícone ainda não foi confirmado; se não existir, escolher outro da biblioteca e registrar na spec.

**Passo 5 — Inventory 49**
- Lê o `?grupo=` e o `?categoria=` dos atalhos "Ver insumos" da 48 (D14 da 48).
- **Cards só pelo grupo** (aprovado): busca, nível, categoria e revenda **não** refazem o resumo, apesar dos frames `2039:1954`, `2039:2321` e `2039:2780`.
- O filtro de grupos usa o padrão do sistema (`BaseSelect` e `BaseFilterBar`); se não der para montar a múltipla escolha com `shared/` como está, é divergência: pare e pergunte, não altere `shared/`.
- Cadastro, edição e importação **sem frame**: seguem a proposta da spec; ajustes saem da verificação no navegador e pedem aprovação (skill `design` §0).
- Remove `CategoryField`, `useSuggestedCategories`, o modo sugestão do `CategoryFormDialog` e `SEMI_PREPARED_CATEGORY_NAME`; `grep` precisa vir limpo.
- Atualiza `IMPORTACAO.md`.

**Passo 6 — Tech-spec 21**
- As abas usam o **`BaseSegmentedControl`** (padrão do sistema, instrução do usuário) por um wrapper local; o frame, com abas sublinhadas, fica como referência visual.
- Aparelho da cozinha sem abas (D7): mantém o select de tipo.
- Telas sem frame: formulário da ficha, "Categorias de Ficha" por aba e importação; mesma regra do passo 5.
- Depende do endpoint de resumo por tipo (passo 3, Revisão 1).

---

## 4. Notas de revisão nas specs concluídas

Cada spec da série manda acrescentar uma nota "Revisão N (YYYY-MM-DD)" nas specs **concluídas** que ela altera. Faça junto com o commit da spec que causa a mudança:

| Quando | Specs concluídas | Nota |
|--------|------------------|------|
| Passo 4 (48) | Inventory 06, 05 e 43 | Tela de categorias substituída pelas de grupos; botão "Grupos"; link da importação |
| Passo 5 (49) | Inventory 05, 07, 08, 13, 25, 26, 41 e 43 | Categoria obrigatória do insumo substituída por grupo obrigatório e categoria opcional; "Usar categorias sugeridas" sai |
| Passo 6 (21) | Tech-spec 05, 06, 07, 08 e 17 | Tela por aba e grupo; a 17: sem criar nem reativar categoria na importação |

---

## 5. Verificação final da série

Depois do passo 6, com a skill `verify` (stack local, contas de teste de cada papel), sem escrever no banco de produção:

1. **Migração:** banco local com insumos e fichas existentes: `upgrade head` cria os grupos a partir das categorias, vincula, preenche `group_id` e `recipe_category_groups`; "Semi-preparados" some se vazia; produzidos no grupo Produção.
2. **Estoque (admin):** criar grupo, renomear, adicionar categoria (nova e existente, inclusive inativa), limite de 10 grupos e de 15 categorias, excluir grupo com e sem insumos, desvincular com e sem insumos; Produção somente leitura.
3. **Visão Geral:** filtro de grupos (um e vários), categoria dependente, cards com "Filtrado", coluna "Grupo", insumo sem categoria, "Produzidos", atalhos "Ver insumos" a partir de um grupo e de uma categoria.
4. **Insumo:** cadastro com grupo (um grupo só vem escolhido), troca de grupo limpa a categoria, edição, produzido travado, histórico.
5. **Importação de insumos:** planilha com "Grupo", linha com grupo inexistente, categoria fora do grupo e categoria inativa; nada cria categoria.
6. **Fichas:** abas Pratos e Produção com contagem, cards por aba (inclusive "Sem validade"), filtro de categoria por grupo, formulário por tipo (troca de tipo), "Categorias de Ficha" por aba (vincular, tirar do grupo com `409`), importação de fichas; a categoria do produzido acompanha a da sub-receita.
7. **Papéis:** estoquista e cozinheiro (leitura de grupos, sem custos nas fichas) e o **aparelho compartilhado** sem mudanças.
8. **Outros módulos:** uma venda, uma contagem, uma produção e um movimento com insumo **sem categoria** (nome do grupo como fallback, Inventory 47 D5 e D9).
9. Compara cada tela com o frame (skill `design`) e confere as larguras de 768 e 390 px nas telas novas.

Suítes completas **uma vez**, depois da última mudança de cada lado: `TEST_DB=local uv run pytest` (backend), `npm run test`, `npx vue-tsc --noEmit -p tsconfig.app.json` e `npm run lint` (frontend). O CI roda de novo no PR.

---

## 6. Fechamento

- [ ] Todas as seis specs em `completed/` do módulo certo; índices (`README.md` de `inventory` e `tech-spec`) com "Concluída".
- [ ] `CHANGELOG.md` de `inventory` e `tech-spec` por spec; `SUMMARY.md` de cada módulo no fim da série.
- [ ] Aprendizados registrados (regra `session-learnings`), em `docs/inventory/learn/` e `docs/tech-spec/learn/`.
- [ ] `AGENT.md` §1 com as linhas de `inventory` e `tech-spec` "Implementado" até a 49 e a 21 (§1.1); README de cada pasta de código tocada atualizado.
- [ ] Notas de revisão da §4 aplicadas.
- [ ] `python3 .agent/tools/check_harness.py` sem achados.
- [ ] Resumo final ao usuário: trilha, o que foi feito e verificado, o que ficou "não verificado" (e por quê), pendências. O PR para a `develop` só se o usuário pedir.
