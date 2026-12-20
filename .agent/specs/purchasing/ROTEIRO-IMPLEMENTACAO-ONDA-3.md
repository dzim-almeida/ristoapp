# Roteiro de implementação — Compras, Onda 3 (`purchasing`)

_Criado em 2026-12-19; perguntas Q-F1 a Q-F3 respondidas no mesmo dia. **Aprovado pelo usuário em 2026-12-19.** Specs de backend Purchasing 10 a 13 aprovadas e revisadas depois do design (Revisão 1) e a Inventory 55 Revisão 3; specs de frontend Purchasing 14 a 19 **aprovadas uma a uma em 2026-12-19** (com os desenhos mínimos "proposta, a aprovar" que trazem), ainda em backlog de implementação._

> **Decisões do usuário que moldam este roteiro (2026-12-19):** (1) a recorrência virou **Lista de compra**, que não gera rascunho nem expira (decisão 1 do design); (2) a lista guarda só os insumos e "Fazer compra" abre a Nova compra com a quantidade zerada (decisão 2); (3) última compra com quantidade: **estender o `inventory`** (Inventory 55 Revisão 3); (4) quantidade zerada **só na tela** (decisão leve 1); (5) Fornecedores no menu Compras, com redirecionamento (decisão 8); (6) tudo na branch `feat/purchasing`.

Este roteiro diz **em que ordem** implementar as onze specs da Onda 3, **qual módulo** cada uma ativa na skill `doc`, **o que o frontend espera do backend** (gate) e **o que conferir** antes de passar adiante. O que fazer está nas specs; em conflito, vale o roteiro para a ordem e a spec para o conteúdo.

> Caminhos com `@/` são relativos a `.agent/`, como no `AGENT.md`.

---

## 1. Como usar

1. Cada sessão segue o `AGENT.md` §3 e a skill `doc` para **cada** spec: ler os docs do módulo, ativar, implementar, revisar (`code-review`, formato da §3), concluir, documentar.
2. A série atravessa **dois módulos** na skill `doc`: `inventory` (B0) e `purchasing` (o resto). A coluna "Módulo" da §3 diz qual usar.
3. **Uma spec ativa por vez** em `@/specs/active/`. Com backend e frontend em sessões paralelas na mesma branch, cada sessão só ativa a sua e faz `git fetch` + `git merge --no-edit FETCH_HEAD` antes de cada push (nunca força; §5).
4. Ao retomar, abra este arquivo, veja o primeiro passo da sua camada que ainda não está em `completed/` e siga dali.

### 1.1. Leitura obrigatória antes do primeiro passo

| Arquivo | Por quê |
|---------|---------|
| [`@/docs/purchasing/ACORDO.md`](../../docs/purchasing/ACORDO.md) | As decisões que as specs citam |
| [`@/docs/purchasing/figma/LINKS.md`](../../docs/purchasing/figma/LINKS.md), seção "Onda 3" | Frames, decisões 1 a 8 do design, textos aprovados e o que ficou sem frame |
| [`@/docs/purchasing/figma/REVISOES-ONDA-3.md`](../../docs/purchasing/figma/REVISOES-ONDA-3.md) | Vocabulário (lista de compra), o que o design mudou e as decisões leves |
| [`@/docs/purchasing/learn/`](../../docs/purchasing/learn/README.md) | Vocabulário, campos do frame sem campo na API, resposta antes do registro fechar, design da Onda 3 |
| [`./README.md`](./README.md) | Índice, rotas, endpoints e gate da Onda 3 |

---

## 2. Visão geral

```mermaid
flowchart LR
  I55["B0. Inventory 55 Rev. 3<br/>quantidade da última compra"] --> P10
  P10["B1. Purchasing 10<br/>listas + migração"] --> P11["B2. Purchasing 11<br/>origem da compra"]
  P10 --> P12["B3. Purchasing 12<br/>Visão Geral"]
  P13["B4. Purchasing 13<br/>Análise de preços"]
  F14["F1. Purchasing 14<br/>base e Fornecedores"] --> F15["F2. Purchasing 15<br/>listas: lista e detalhe"]
  F15 --> F16["F3. Purchasing 16<br/>Nova e Editar lista"]
  F15 --> F17["F4. Purchasing 17<br/>compra a partir da lista"]
  F14 --> F18["F5. Purchasing 18<br/>Visão Geral"]
  F15 --> F18
  F14 --> F19["F6. Purchasing 19<br/>Análise de preços"]
  P10 -.gate.-> F14
  P11 -.gate.-> F14
  P10 -.gate.-> F15
  P10 -.gate.-> F16
  P11 -.gate.-> F17
  P12 -.gate.-> F18
  P13 -.gate.-> F19
```

As setas pontilhadas são o **gate** (§4). O frontend pode escrever e testar antes do gate com a API simulada; a verificação contra a pilha real espera o backend. A parte de **Fornecedores** do F1 não tem gate (não usa backend novo).

---

## 3. Passos

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| B0 | [Inventory 55 Revisão 3](../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) — `LastPurchase.quantity_base` | `inventory` | Backend | Onda 2 | `tdd` |
| B1 | [Purchasing 10](./completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) — listas de compra e a migração da Onda 3 | `purchasing` | Backend + migração | B0 | `tdd`, `migration` |
| B2 | [Purchasing 11](./completed/SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) — origem da compra | `purchasing` | Backend | B1 | `tdd` |
| B3 | [Purchasing 12](./completed/SPEC-12-OVERVIEW-PURCHASING.md) — filtros e cartões da Visão Geral | `purchasing` | Backend | B1 (índices), B2 (`source_list` na linha) | `tdd` |
| B4 | [Purchasing 13](./completed/SPEC-13-PRICE-ANALYSIS-PURCHASING.md) — Análise de preços (com a Revisão 1) | `purchasing` | Backend | Onda 2 (pode ir em paralelo a B1–B3) | `tdd` |
| F1 | [Purchasing 14](./completed/SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) — base da Onda 3 e Fornecedores no menu Compras | `purchasing` | Frontend | Gate B1 e B2 (só a parte das listas) | `tdd` |
| F2 | [Purchasing 15](./completed/SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) — Listas de compra: lista e detalhe | `purchasing` | Frontend | F1, Gate B1 (com a Revisão 2) | `tdd`, `design` |
| F3 | [Purchasing 16](./completed/SPEC-16-FRONT-PURCHASE-LIST-FORM-PURCHASING.md) — Nova lista e Editar lista | `purchasing` | Frontend | F2, Gate B1 | `tdd`, `design` |
| F4 | [Purchasing 17](./completed/SPEC-17-FRONT-PURCHASE-FROM-LIST-PURCHASING.md) — Nova compra a partir da lista | `purchasing` | Frontend | F2, Gate B1 e B2 | `tdd`, `design` |
| F5 | [Purchasing 18](./completed/SPEC-18-FRONT-OVERVIEW-PURCHASING.md) — Visão Geral | `purchasing` | Frontend | F1, F2 (rota das listas), Gate B3 | `tdd`, `design` |
| F6 | [Purchasing 19](./completed/SPEC-19-FRONT-PRICE-ANALYSIS-PURCHASING.md) — Análise de preços | `purchasing` | Frontend | F1, Gate B4 | `tdd`, `design` |

Todas terminam com a skill `code-review` (formato da §3) e a §7 da skill `doc`. F3 e F4 podem trocar de ordem; F6 pode ir em paralelo a F2–F5.

### 3.0. Antes de começar

- **Specs de frontend e desenhos mínimos aprovados** pelo usuário em 2026-12-19 ("Aprovo cada uma"). Perguntas respondidas em 2026-12-19: **Q-F1 B**, **Q-F2 A**, **Q-F3** sem legenda nem atalho.
- A **Revisão 2 da Purchasing 10** (Q-F1 B: `last_purchase` na lista e no detalhe, `supplier_names` e `suppliers_count` na linha; casos 56 a 63) está escrita: o B1 a implementa junto com o resto da spec (sem migração nova).

### 3.1. B0 — Inventory 55 Revisão 3 (backend)

- Só acrescenta `quantity_base` ao `LastPurchase`; sem migração. Conferir quem mais lê o dataclass (`purchase_reads`) antes de mexer.
- **Pronto quando:** os casos da Revisão 3 passam e a suíte do `inventory` e do `purchasing` continua verde.

### 3.2. B1 — Purchasing 10 (backend + migração)

- A **migração única da Onda 3** (tabelas da lista, origem na compra, índices da Visão Geral). Encadear no head do momento (`uv run alembic heads`), revisar o autogenerate à mão (`CHECK`s e índices parciais), `downgrade` só com confirmação do usuário (`AGENT.md` §6.2) e provado por diff de schema (aprendizado `_shared/2026-12-04`).
- Calendário copiado da Contagem, sem importar o `stock_count`.
- Avisar o frontend ao concluir: destrava F1 (listas), F2 e F3.
- **Pronto quando:** os 63 casos passam (55 mais os 56 a 63 da Revisão 2) e `alembic check` está limpo.

### 3.3. B2 — Purchasing 11 (backend)

- `source_list_id` no `POST`, `source_list` nas leituras; trava da lista na mesma ordem da exclusão (aprendizado `_shared/2026-12-12`).
- **Pronto quando:** os 14 casos passam. Avisar o frontend: destrava F4 (e a origem na linha do F5).

### 3.4. B3 — Purchasing 12 (backend)

- Filtros em um só `_list_filter` (página e total); cartões numa consulta; fuso de São Paulo comparando instantes (aprendizado `_shared/2026-12-16`).
- **Pronto quando:** os 30 casos passam. Avisar o frontend: destrava F5.

### 3.5. B4 — Purchasing 13 (backend)

- Só as cópias da compra; três consultas fixas; a identidade do resto da diferença exata na compra e em cada Pedido.
- **Pronto quando:** os 31 casos passam. Avisar o frontend: destrava F6.

### 3.6. F1 — Purchasing 14: base e Fornecedores (frontend)

- Mexe fora da feature (previsto na spec): `router.ts`, `shared/layout/MainLayout/navigation.ts` (sai `SUPPLIERS_ROUTE_NAME`), `InventoryView` (sai o botão) e os testes que citam `/estoque/fornecedores`.
- `source_list` obrigatório (nullable) nos schemas da compra: as fixtures da Onda 2 ganham `source_list: null`.
- **Pronto quando:** os 17 casos passam, os endereços antigos redirecionam e `check_harness.py` está limpo.

### 3.7. F2 — Purchasing 15: listas (frontend)

- Colunas "Última compra" e "Fornecedores" e o bloco "Última compra" do resumo pela Revisão 2 da Purchasing 10 (Q-F1 B).
- Rotas aninhadas `listas` › `:listId` › `''` (breadcrumb); dias da semana copiados da Contagem.
- **Pronto quando:** os 34 casos passam e a verificação contra os frames `2149:2372` e `2149:2485` está relatada.

### 3.8. F3 — Purchasing 16: Nova e Editar lista (frontend)

- `PurchaseItemSearchField` ganha props de texto (regressão da Purchasing 06 no caso 26).
- Prévia do calendário calculada na tela (Q-F2 A); os casos do calendário repetem os do backend (Purchasing 10, casos 01 a 12).
- **Pronto quando:** os 40 casos passam e a verificação contra o frame `2149:2600` está relatada (a Nova lista, sem frame, pelo desenho aprovado).

### 3.9. F4 — Purchasing 17: compra a partir da lista (frontend)

- Reaproveita o editor da Purchasing 06; muda o texto da linha em branco ("0 {unidade}") e o rodapé ("N com quantidade zerada") para **todo** rascunho (nota na 06).
- Testar a regressão da Nova compra em branco e da Sugestão de Compras.
- **Pronto quando:** os 21 casos passam e a verificação contra o frame `2161:2818` está relatada.

### 3.10. F5 — Purchasing 18: Visão Geral (frontend)

- Estende `PurchasesView`, `PurchaseFilters` e `PurchasesTable` (Purchasing 05); reaproveita `CancelPurchaseDialog` e `usePurchaseActions` (Purchasing 09).
- **Pronto quando:** os 30 casos passam e a verificação contra o frame `2149:2261` está relatada.

### 3.11. F6 — Purchasing 19: Análise de preços (frontend)

- Nenhuma soma de valores na tela; textos pelas parcelas da Purchasing 13 (identidade §6.3).
- **Pronto quando:** os 27 casos passam e a verificação contra o frame `2149:2717` está relatada.

---

## 4. Gate entre as sessões

| Frontend | Espera do backend | Antes do gate |
|----------|-------------------|---------------|
| F1 | Fornecedores: nada. Listas e origem: **Purchasing 10 e 11** (B1, B2) | Implementar e testar com a API simulada; pilha real das listas "não verificada" |
| F2, F3 | **Purchasing 10** (B1), com a Inventory 55 Rev. 3 | Idem |
| F4 | **Purchasing 10 e 11** (B1, B2) | Idem |
| F5 | **Purchasing 12** (B3) e a 11 para a origem na linha | Idem |
| F6 | **Purchasing 13** (B4, com a Revisão 1) | Idem |

Procedimento (skill `series`, `sessoes-paralelas.md` §3):

1. `git fetch origin feat/purchasing`;
2. conferir que a spec do backend está em `.agent/specs/purchasing/completed/` no `origin`;
3. `git merge --no-edit FETCH_HEAD`, resolvendo conflitos de docs **preservando as duas partes**;
4. ler o **contrato real** no código e comparar com a spec de frontend: `code` e `field` dos erros (`PURCHASE_LIST_*`, `item_ids.{i}`, `source_list_id`, `date_to`), nomes dos campos (`next_dates`, `due_today`, `problem`, `supplier_source`, `source_list`, os três valores do resto da diferença), decimais em texto e datas `YYYY-MM-DD`. Divergência: **parar e perguntar**.

O backend avisa por mensagem só as specs que destravam passo (B1, B2, B3, B4): `<Spec NN> concluída; commit <hash> em origin/feat/purchasing`.

---

## 5. Branches e entrega

- **Tudo na `feat/purchasing`** (decisão do usuário). Backend e frontend em sessões paralelas: antes de cada push, `git fetch origin feat/purchasing && git merge --no-edit FETCH_HEAD`; nunca `--force`, nunca rebase.
- Um commit por spec concluída, em inglês, Conventional Commits. **Um único PR para a `develop`** no fim, só quando o usuário pedir.
- Arquivos de docs compartilhados (`CHANGELOG.md`, índices, `CODEMAP.md`, `AGENT.md`): cada sessão **acrescenta** linhas, sem reordenar.
- Backend e frontend vão juntos para produção: a tela das listas depende da migração da Purchasing 10, e a Visão Geral dos cartões da 12.

## 6. Verificação final da série

Depois de B4 e F6, na branch integrada, com backend e frontend locais, em sessão dedicada (skill `verify`), em 1280 e 390 px:

| # | Fluxo | Resultado esperado |
|---|-------|--------------------|
| 1 | Admin abre `/estoque/fornecedores` (favorito antigo) | Vai para `/compras/fornecedores`, "Início › Compras › Fornecedores"; a Visão Geral de Estoque não tem mais o botão |
| 2 | Compras: cabeçalho e cartões | "Listas de compra", "Fornecedores", "Nova compra"; quatro cartões do mês, sem legenda nem atalho |
| 3 | "Listas de compra" → "Nova lista": nome, semanal (seg, qua, sáb), dois insumos (um inativado depois em Estoque) | Detalhe com "Próxima compra: …"; depois de inativar o insumo, o aviso "Insumo inativo: não entra na compra"; depois da primeira compra, a linha da lista com a última compra e os fornecedores |
| 4 | Editar a lista: muda para mensal, inclui um insumo, salva; duas abas no mesmo Editar | Prévia acompanha; a segunda aba recebe o conflito com "Recarregar e descartar minhas alterações" |
| 5 | "Fazer compra" | Nova compra com o nome da lista, quantidade "0 kg", "N com quantidade zerada", "Criada a partir da lista … · ainda não salva"; o insumo inativo ficou de fora |
| 6 | Tenta salvar com 0; preenche e salva | "Informe a quantidade."; depois, `CP-NNNN · da lista …` e a mesma origem na linha da Visão Geral |
| 7 | Visão Geral: período do mês e um fornecedor | Lista filtrada; URL com `de`, `ate`, `fornecedor`; recarregar mantém |
| 8 | Menu ⋯: descarta um rascunho; tenta cancelar uma compra Recebendo; cancela uma Feita | Rascunho some com o aviso; "Cancelar compra" desabilitado com a dica; a Feita vira Cancelada |
| 9 | Recebe e conclui uma compra com um insumo sem referência e um que não veio; "Análise de preços" pelo ⋯ | Alternador já na Análise; resumo, barra e o texto "O resto da diferença …" com as duas parcelas; um cartão por Pedido |
| 10 | Exclui a lista usada na compra | A compra continua "da lista {nome}" |
| 11 | Inativa uma lista | Sai do "Para hoje"; selo "Inativa" na lista |
| 12 | Cozinheiro em `/compras/listas` e `/compras/fornecedores` | "sem permissão" |

Falha de ambiente é "não verificado, com o motivo"; se bloquear um critério, perguntar ao usuário (`AGENT.md` §7).

## 7. Fechamento (depois de B4 e F6 em `completed/`)

Ordem da skill `series` (`sessoes-paralelas.md` §9): integrar, suítes completas dos dois lados, revisão do diff completo no formato da `code-review` §3, verificação da §6, docs (`SUMMARY.md` e `CHANGELOG.md` de `purchasing`, `inventory` e `nav`; `AGENT.md` §1 e `CODEMAP.md`), aprendizados e, só a pedido do usuário, o PR.

## 8. Fora deste roteiro

- Geração de rascunho pela lista, "Expirado", lembretes e notificações: **saíram** (decisão 1 do design).
- Histórico de compras por lista, ordenação e exportação: fora (decisão 4 do design; specs §2).
- Subitens na barra lateral: fora (Purchasing 14 D2).

Se o usuário pedir algo disso durante a série, é escopo novo: pare e pergunte (`AGENT.md` §7).
