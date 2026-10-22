# Roteiro de implementação — Fichas Técnicas (`tech-spec`)

_Criado em 2026-10-21, ao fechar o [acordo](../../docs/tech-spec/ACORDO.md). As specs são escritas em três lotes de revisão (decisão 34): o lote 1 (passos 1 a 3) foi escrito e aprovado em 2026-10-21; o lote 2 (passos 4 a 6), em 2026-10-22; o lote 3 (passos 7 a 12) foi escrito em 2026-10-22 e aguarda revisão._

Este roteiro diz ao agente **em que ordem** escrever e implementar as specs da série, **qual módulo** cada uma ativa na skill `doc` e **o que conferir** antes de passar para a próxima. O que fazer está nas specs.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Siga o `AGENT.md` §3 e a skill `doc` para **cada** spec: ler os docs do módulo, ativar, implementar, revisar, concluir, documentar.
2. A série atravessa os módulos `inventory`, `tech-spec` (código em `recipes`) e, se uma tela pedir componente novo, `components`. A coluna "Módulo" da §3 é o que a skill `doc` usa no passo 1.
3. **Uma spec ativa por vez.** Ao retomar numa sessão nova, abra este arquivo e siga do primeiro passo que não está em `completed/`.
4. **Branch única:** `feat/tech-spec`. Um commit por spec concluída, um PR para a `develop` no fim (`AGENT.md` §7; acordo, decisão 34).

### 1.1. Leitura obrigatória antes do passo 1

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/tech-spec/ACORDO.md`](../../docs/tech-spec/ACORDO.md) | Decisões numeradas (1 a 38) citadas pelas specs |
| [`@/docs/tech-spec/README.md`](../../docs/tech-spec/README.md) | Conceitos (custo teórico × custo médio, CMV%) e modelo de dados |
| [`@/docs/inventory/SUMMARY.md`](../../docs/inventory/SUMMARY.md) | Contrato interno do estoque que o `public.py` vai expor (`lock_item`, `get_stock_snapshots`, `add_initial_balance`, auditoria) |

---

## 2. Visão geral

```mermaid
flowchart LR
  I11["1. Inventory 11"] --> I12["2. Inventory 12"]
  I12 --> T01["3. Tech-spec 01"]
  I12 & T01 --> T02["4. Tech-spec 02"]
  T02 --> T03["5. Tech-spec 03"]
  T03 --> T04["6. Tech-spec 04"]
  UI08["7. UI-08"] --> T07
  I12 & T04 --> I13["8. Inventory 13"]
  T01 --> T05["9. Tech-spec 05"]
  T04 & T05 --> T06["10. Tech-spec 06"]
  T03 & T06 --> T07["11. Tech-spec 07"]
  T07 --> T08["12. Tech-spec 08"]
```

---

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| 1 | [Inventory 11](../inventory/SPEC-11-ITEM-KIND-CORRECTION-FACTOR-INVENTORY.md) — tipo e FC padrão | `inventory` | Backend | Inventory 09, Transactions 01 | `tdd`, `migration` |
| 2 | [Inventory 12](../inventory/SPEC-12-PUBLIC-CONTRACT-SUB-PRODUCT-INVENTORY.md) — contrato público e sub-produto | `inventory` | Backend | Inventory 11 | `tdd` |
| 3 | [Tech-spec 01](./SPEC-01-MODULE-CATEGORIES-TECH-SPEC.md) — módulo `recipes` e categorias | `tech-spec` | Backend | Inventory 12 | `tdd`, `migration` |
| 4 | [Tech-spec 02](./SPEC-02-RECIPE-TREE-COSTING-TECH-SPEC.md) — ficha, árvore e custeio | `tech-spec` | Backend | Inventory 12, Tech-spec 01 | `tdd`, `migration` |
| 5 | [Tech-spec 03](./SPEC-03-RECIPE-CRUD-SUB-RECIPE-TECH-SPEC.md) — cadastro, edição e sub-receita | `tech-spec` | Backend | Tech-spec 02 | `tdd`, `migration` |
| 6 | [Tech-spec 04](./SPEC-04-RECIPE-LIST-SUMMARY-TECH-SPEC.md) — lista e painel | `tech-spec` | Backend | Tech-spec 03 | `tdd` |
| 7 | [UI-08](../components/SPEC-08-BASE-RADIO-GROUP-UI.md) — `BaseRadioGroup` | `components` | Frontend | UI-01, UI-02 | `tdd`, `design` |
| 8 | [Inventory 13](../inventory/SPEC-13-FRONT-SUB-PRODUCT-INVENTORY.md) — telas do estoque | `inventory` | Frontend | Inventory 12, Tech-spec 04 | `tdd`, `design` |
| 9 | [Tech-spec 05](./SPEC-05-FRONT-MENU-CATEGORIES-TECH-SPEC.md) — menu e categorias (tela) | `tech-spec` | Frontend | Tech-spec 01 | `tdd`, `design` |
| 10 | [Tech-spec 06](./SPEC-06-FRONT-DASHBOARD-TECH-SPEC.md) — painel (tela) | `tech-spec` | Frontend | Tech-spec 04, 05 | `tdd`, `design` |
| 11 | [Tech-spec 07](./SPEC-07-FRONT-FINAL-DISH-FORM-TECH-SPEC.md) — formulário e Prato Final (tela) | `tech-spec` | Frontend | Tech-spec 03, 06, UI-08 | `tdd`, `design` |
| 12 | [Tech-spec 08](./SPEC-08-FRONT-SUB-RECIPE-FORM-TECH-SPEC.md) — Sub-receita (tela) | `tech-spec` | Frontend | Tech-spec 07 | `tdd`, `design` |

Todas terminam com a skill `code-review` e a §6 da skill `doc`. Os passos com tela terminam também com a skill `verify` no fluxo da própria tela.

### 3.1. Inventory 11 — tipo e FC padrão (backend)

- Migração com `upgrade` → `downgrade -1` (pede confirmação) → `upgrade` no banco local; ler antes os aprendizados do `alembic` ([`_shared/learn`](../../docs/_shared/learn/README.md)).
- O resumo do estoque passa a recusar parâmetros que não sejam `kind` (D4 da spec): confirmar na revisão do lote 1.
- **Pronto quando:** os 15 casos passam, `alembic check` limpo e os testes existentes listados na §6.6 da spec foram ajustados (não removidos).

### 3.2. Inventory 12 — contrato público e sub-produto (backend)

- Nenhuma função do `public.py` faz `commit`; o caso 02 confere que a transação continua aberta.
- A exclusão com `ITEM_IN_USE` é testada com uma tabela temporária (caso 17), porque as FKs do `recipes` só nascem no passo 4.
- Atualizar `rules/backend-architecture.md` §4 com o contrato do `inventory` (§8 da spec).
- **Pronto quando:** os 20 casos passam (18 + 2 da revisão 1), o teste de arquitetura confere o contrato e a suíte completa do backend está verde.

### 3.3. Tech-spec 01 — módulo `recipes` e categorias (backend)

- Primeiro módulo de negócio que importa outro além do `auth`: o teste de arquitetura precisa continuar verde.
- `alembic/env.py` importa o model novo; sem isso, o `autogenerate` propõe apagar a tabela.
- **Pronto quando:** os 24 casos passam, `alembic check` limpo e as respostas de `/api/v1/recipes` saem com `Cache-Control: no-store`.

### 3.4. Tech-spec 02 — ficha, árvore e custeio (backend)

- Sem rota de ficha: a entrega é testada nos serviços (custeio, ciclo, profundidade) e nas categorias (`recipe_count`, `CATEGORY_IN_USE`).
- Os exemplos numéricos da §10 da spec (Molho Pomodoro, Pizza, Risoto do PDF) são a referência de todas as specs seguintes; conferir as contas à mão antes de escrever os testes.
- O número de consultas de `compute_costs` não pode crescer com a árvore (caso 23); o teste de volume (caso 32) roda no banco local.
- **Pronto quando:** os 35 casos passam, `alembic check` limpo e a suíte completa do backend está verde.

### 3.5. Tech-spec 03 — cadastro, edição e sub-receita (backend)

- **Confirmar com o usuário antes de implementar:** D1 (prévia no backend) e D2 (estoque inicial recusado com custo teórico zero).
- Corpo discriminado no padrão do `POST /movements` (tag fora do caminho do erro).
- Testes com `commit` real precisam apagar as fichas antes dos insumos (`purge_recipes`, §6.8 da spec).
- **Pronto quando:** os 51 casos passam, incluindo os dois de concorrência, e a suíte completa do backend está verde.

### 3.6. Tech-spec 04 — lista e painel (backend)

- Busca por ingrediente só pelo contrato do estoque (`search_item_ids`) e pelo `where_used`.
- **Pronto quando:** os 27 casos passam, incluindo o de volume com o filtro de saúde, e a suíte completa do backend está verde.

### 3.7. UI-08 — `BaseRadioGroup` (components)

- Pode subir antes de qualquer passo do lote 3; só a Tech-spec 07 depende dele.
- **Pronto quando:** os 7 casos passam e a story está sem violações do axe.

### 3.8. Inventory 13 — telas do estoque (frontend)

- Fixtures de item ganham `kind` e `correction_factor` (o schema passa a exigir); toca também a feature `movements` (modal).
- **Pronto quando:** os 21 casos passam, `vue-tsc` e `lint` verdes.

### 3.9 a 3.12. Tech-specs 05 a 08 — telas das fichas (frontend)

- **Confirmar com o usuário antes do passo 11:** decisões 39 (tempo de preparo, muda o backend: revisão das Tech-specs 02 e 03) e 40 (tipo só na inclusão), nascidas das mudanças do Figma de 2026-10-22 (acordo, P6).
- As telas têm frame (painel e cadastros): conferência lado a lado a 1280 px pela skill `design` §3. Categorias de Ficha e o card de estoque da sub-receita não têm frame (layouts propostos).
- **Pronto quando:** os casos de cada spec passam (12, 16, 24 e 11), `vue-tsc` e `lint` verdes; no fim do passo 12, a verificação final da §4.

---

## 4. Verificação final ponta a ponta

Roda ao concluir o passo 12, com a skill `verify`. Fluxos previstos (detalhados no lote 3):

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| V1 | Admin cria as categorias sugeridas de ficha | Seis categorias, na ordem do acordo |
| V2 | Cadastro da Sub-receita "Molho Pomodoro" com estoque inicial | Insumo de sub-produção criado, saldo inicial no livro pelo custo teórico, visível no estoque com nome e status travados |
| V3 | Cadastro do Prato Final usando o molho | Custo, preço sugerido, lucro, margem e CMV% conforme o acordo (decisões 17 a 21) |
| V4 | Compra de tomate mais caro | O custo do prato muda na hora (decisão 2); o custo médio do molho no estoque não muda (decisão 10) |
| V5 | Ciclo e profundidade | Linha recusada com o caminho na mensagem |
| V6 | Cozinheiro abre o painel e uma ficha | Sem R$, CMV, lucro, margem e selo |
| V7 | Inativar a sub-receita usada pelo prato | Confirmação com a ficha afetada; insumo inativado junto |
| V8 | Busca por um ingrediente da sub-receita e filtros de categoria, tipo, status e saúde | O prato que usa o ingrediente aparece pela busca; cada select filtra, fica destacado e vai para a URL (padrão da Visão Geral de Estoque) |

---

## 5. Branches e entrega

- Branch `feat/tech-spec` (já existe).
- Um commit por spec concluída, em inglês, Conventional Commits.
- PR único para a `develop` ao concluir o passo 12 e a verificação final.
