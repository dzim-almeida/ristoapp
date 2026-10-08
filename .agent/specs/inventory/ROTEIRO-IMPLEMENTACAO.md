# Roteiro de implementação — Estoque (`inventory`), fase 1

_Criado em 2026-10-07. As nove specs abaixo foram aprovadas pelo usuário (2026-10-07) e implementadas em 2026-10-08, com a verificação final do §4 feita (resultado no [`CHANGELOG`](../../docs/inventory/CHANGELOG.md))._

Este roteiro diz ao agente **em que ordem** implementar as nove specs da fase 1, **qual módulo** cada uma ativa na skill `doc` e **o que conferir** antes de passar para a próxima. O que fazer está nas specs.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Siga o `AGENT.md` §3 e a skill `doc` para **cada** spec: ler os docs do módulo, ativar, implementar, revisar, concluir, documentar.
2. A série atravessa dois módulos (`inventory` e `components`). A coluna "Módulo" da §3 é o que a skill `doc` usa no passo 1.
3. **Uma spec ativa por vez.** Ao retomar numa sessão nova, abra este arquivo e siga do primeiro passo que não está em `completed/`.
4. **Branch única:** `feat/inventory` (já sai da `develop`). Um commit por spec concluída, um PR para a `develop` no fim (`AGENT.md` §7).

### 1.1. Leitura obrigatória antes do passo 1

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/inventory/ACORDO.md`](../../docs/inventory/ACORDO.md) | Decisões numeradas (1 a 26) citadas pelas specs; §3.1 lista onde o acordo substitui o plano do time |
| [`@/docs/inventory/OBJECTIVE.md`](../../docs/inventory/OBJECTIVE.md) | Critérios de aceite da fase, conferidos na verificação final |

---

## 2. Visão geral

```mermaid
flowchart LR
  I01["1. Inventory 01<br/>estrutura e categorias"] --> I02["2. Inventory 02<br/>insumos e livro-razão"]
  I02 --> I03["3. Inventory 03<br/>lista e resumo"]
  I02 --> I04["4. Inventory 04<br/>ciclo de vida"]
  UI05["5. UI-05<br/>campos de formulário"] --> I05
  I03 & I04 --> I05["6. Inventory 05<br/>visão geral"]
  I02 & I05 --> I06["7. Inventory 06<br/>categorias"]
  UI05 --> I06
  I06 --> I07["8. Inventory 07<br/>cadastro"]
  I04 & I07 --> I08["9. Inventory 08<br/>detalhe"]
```

A UI-05 não depende do backend e pode subir antes, se o usuário pedir.

---

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| 1 | [Inventory 01](./completed/SPEC-01-STRUCTURE-CATEGORIES-INVENTORY.md) — estrutura e categorias | `inventory` | Backend | Auth 08 | `tdd`, `migration` |
| 2 | [Inventory 02](./completed/SPEC-02-ITEMS-LEDGER-INVENTORY.md) — insumos e livro-razão | `inventory` | Backend | Inventory 01 | `tdd`, `migration` |
| 3 | [Inventory 03](./completed/SPEC-03-LIST-SUMMARY-INVENTORY.md) — lista e resumo | `inventory` | Backend | Inventory 02 | `tdd` |
| 4 | [Inventory 04](./completed/SPEC-04-ITEM-LIFECYCLE-INVENTORY.md) — ciclo de vida | `inventory` | Backend | Inventory 02 | `tdd` |
| 5 | [UI-05](../components/completed/SPEC-05-FORM-INPUTS-UI.md) — campos de formulário | `components` | Frontend | UI-01 a UI-04 | `tdd`, `design` |
| 6 | [Inventory 05](./completed/SPEC-05-FRONT-OVERVIEW-INVENTORY.md) — visão geral | `inventory` | Frontend | Inventory 01, 03, 04, UI-05 | `tdd`, `design` |
| 7 | [Inventory 06](./completed/SPEC-06-FRONT-CATEGORIES-INVENTORY.md) — categorias | `inventory` | Frontend | Inventory 01, 02, 05, UI-05 | `tdd`, `design` |
| 8 | [Inventory 07](./completed/SPEC-07-FRONT-ADD-ITEM-INVENTORY.md) — cadastro | `inventory` | Frontend | Inventory 02, 06, UI-05 | `tdd`, `design` |
| 9 | [Inventory 08](./completed/SPEC-08-FRONT-ITEM-DETAIL-INVENTORY.md) — detalhe | `inventory` | Frontend | Inventory 04, 07 | `tdd`, `design` |

Todas terminam com a skill `code-review` e a §6 da skill `doc`. Os passos com tela terminam também com a skill `verify` no fluxo da própria tela.

### 3.1. Inventory 01 — estrutura e categorias (backend)

- **Antes de começar:** aplicar as revisões 1 e 2 que já estão no topo da spec (exceção do trigger é `ProgrammingError`; colunas `item_id` e `entity_name` no log). Elas valem sobre o texto do corpo.
- **Migração primeiro** (skill `migration`): registrar o model no `env.py` **antes** do autogenerate, senão ele não vê as tabelas. Função e triggers entram à mão (o autogenerate não os enxerga). Validar `upgrade` → `downgrade -1` (pede confirmação) → `upgrade` e `alembic check` no banco local.
- Testes que esperam erro do banco usam `db_session.begin_nested()`: sem isso, a falha aborta a transação do teste.
- Aplicar a mudança na regra `@/rules/api-contract.md` (§6.10 da spec). A aprovação da spec vale como aprovação da regra.
- **Pronto quando:** os 49 casos passam, `alembic check` não acusa diferença e a suíte completa (sem `TEST_DB`) está verde.

### 3.2. Inventory 02 — insumos e livro-razão (backend)

- **Revisão 1 no topo:** `item_id` e `entity_name` na auditoria do cadastro.
- **Pastas novas:** `schema.py` → `schemas/` e `router.py` → `routers/` com `git mv`, antes de qualquer outra mudança, para o histórico do Git seguir os arquivos.
- **Migração:** `CREATE EXTENSION pg_trgm` à mão, triggers do livro-razão à mão, `entry_number` como `Identity`. Conferir no banco local que o cascade apaga lançamentos e embalagens (caso 23).
- **Decimais:** o `DecimalText` entra no `core` com teste próprio. A regra `api-contract` muda nesta spec (§6.12).
- Ao concluir, aplicar a nota de revisão na Inventory 01 (`item_count` e `CATEGORY_IN_USE`, §8 da spec).
- **Pronto quando:** os 65 casos passam (incluindo o 18 revisado de categorias), `alembic check` limpo e a suíte completa **sem `TEST_DB`** verde (é ela que prova o `pg_trgm` no Neon).

### 3.3. Inventory 03 — lista e resumo (backend)

- O nível em SQL tem de bater com a função Python: o caso 22 é a garantia, não pule.
- O valor do resumo soma ativos **e inativos** com saldo; as contagens só os ativos (escolha do usuário).
- **Pronto quando:** os 28 casos passam e a suíte completa está verde.

### 3.4. Inventory 04 — ciclo de vida (backend)

- O caso 22 (`is_newly_created`) e os casos 28 e 49 da Inventory 02 mudam juntos.
- **Concorrência:** sessões reais e `purge_company` na limpeza; o caso 63 é a prova de que o teste falha **sem** a trava, feita uma vez e não deixada na suíte (skill `tdd` §5.1). Rodar o arquivo de concorrência várias vezes antes de concluir.
- **Pronto quando:** os casos 01 a 62 passam e a suíte completa está verde; o banco de testes não fica com dados das empresas criadas pelos testes com `commit`.

### 3.5. UI-05 — campos de formulário (components)

- **Revisões 1 e 2 no topo:** zeros à direita e `compareDecimal`.
- O `BaseDecimalInput` precisa do caso 12 (texto sobrevive a re-render sem foco). Nos testes, focar o campo antes de digitar.
- Setas do `BaseSegmentedControl` e o card pressionado: conferir nas stories, no navegador.
- **Pronto quando:** os 33 casos passam, axe sem violações nas stories novas, `vue-tsc` e `lint` verdes.

### 3.6. Inventory 05 — visão geral (frontend)

- A rota `estoque` vira rota-mãe com `redirect`: conferir sidebar, breadcrumb e aba (casos 12 e 13).
- Os botões do cabeçalho ficam vazios nesta spec: entram nas 06 e 07.
- **Pronto quando:** os 44 casos passam, story com admin e cozinheiro sem violações de axe, e a verificação no navegador do §13 da spec.

### 3.7. Inventory 06 — categorias (frontend)

- O `CategoryFormDialog` e o `useSuggestedCategories` são reaproveitados pela 07: manter a API deles como está na spec.
- **Pronto quando:** os 34 casos passam e a verificação no navegador (sugeridas numa empresa nova, nome repetido, exclusão com e sem insumos) está feita.

### 3.8. Inventory 07 — cadastro (frontend)

- Aplicar a revisão 2 da UI-05 se ainda não estiver implementada (`compareDecimal`).
- Lista de embalagens com `mode: 'array'` do TanStack Form (conferido em 1.33.5: `pushFieldValue`, `removeFieldValue`, `reset`).
- O exemplo do Milho é o teste de ponta a ponta da tela: prévias "= 1.200 g" e "= 12.000 g" e o mesmo resultado da API.
- **Pronto quando:** os 45 casos passam e a verificação no navegador com admin e estoquista está feita.

### 3.9. Inventory 08 — detalhe (frontend)

- Extrair o `StockRangeFields` do `ItemStockSection` sem mudar o comportamento do cadastro (casos 25 a 28 da 07 continuam verdes).
- Aplicar as notas de revisão nas Inventory 05 e 07 (§12 da spec).
- **Pronto quando:** os 43 casos passam; depois, a verificação final da §4.

---

## 4. Verificação final ponta a ponta (skill `verify`)

Com a stack local no ar, depois do passo 9. Contas de teste: admin, estoquista e cozinheiro da empresa A e um admin da empresa B (skill `verify`).

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Admin abre Categorias numa empresa sem categorias e usa "Usar categorias sugeridas" | As 6 sugeridas aparecem; usar de novo não duplica |
| V2 | Admin cadastra "Milho em conserva" (base g, exibição kg), embalagem "Lata" com 1,2 kg, estoque inicial 10 latas, valor total R$ 129,00 | Saldo 12 kg, valor R$ 129,00, custo médio R$ 10,75/kg na lista |
| V3 | Começar a digitar "Muçarela" com "Mussarela" cadastrada | Aviso de nome parecido; "mussarela" idêntico bloqueia |
| V4 | Lista com insumos em cada faixa; clicar em "Abaixo do mínimo" | Só Sem estoque, Crítico e Baixo, do mais crítico para o menos; clicar de novo desfaz |
| V5 | Excluir um insumo recém-criado; trocar a unidade base de outro | Exclusão some da lista; troca reflete a nova unidade; os dois aparecem no histórico (o excluído, no log) |
| V6 | Estoquista | Sem botão "Categorias", sem "+ Nova categoria", sem troca de regra; cadastra insumo escolhendo a regra |
| V7 | Cozinheiro | Vê lista e detalhe sem valores em R$ e sem o card de valor; não vê "Novo insumo" |
| V8 | Admin da empresa B | Não vê nada da empresa A, nem por URL direta (`404`) |
| V9 | Critérios de aceite do [`OBJECTIVE.md`](../../docs/inventory/OBJECTIVE.md) | Os sete atendidos |

---

## 5. Branches e entrega

- Tudo na `feat/inventory`. Um commit por spec concluída, em inglês e no Conventional Commits (`feat(inventory): ...`, `feat(components): ...`), só quando o usuário pedir.
- PR único para a `develop` no fim da série (`gh pr create --base develop`).
- Os documentos do planejamento (acordo, specs, índice e roteiro) entram num commit próprio antes do passo 1, com autorização do usuário (acordo, lote 5).
