# Roteiro de implementação — Compras, Onda 3 (`purchasing`)

_Criado em 2026-12-19; perguntas Q-F1 a Q-F3 respondidas no mesmo dia. **Aprovado pelo usuário em 2026-12-19.** Specs de backend Purchasing 10 a 13 (revisadas depois do design, Revisão 1) e Inventory 55 Rev. 3; specs de frontend Purchasing 14 a 19 aprovadas uma a uma em 2026-12-19 (com os desenhos mínimos "proposta, a aprovar")._

> **Decisões do usuário (2026-12-19):** (1) a recorrência virou **Lista de compra**, que não gera rascunho nem expira (decisão 1 do design); (2) a lista guarda só os insumos e "Fazer compra" abre a Nova compra com a quantidade zerada (decisão 2); (3) última compra com quantidade: **estender o `inventory`** (Inventory 55 Rev. 3); (4) quantidade zerada **só na tela** (decisão leve 1); (5) Fornecedores no menu Compras, com redirecionamento (decisão 8); (6) tudo na branch `feat/purchasing`.

Diz **em que ordem** implementar as onze specs, **qual módulo** cada uma ativa na skill `doc`, **o que o frontend espera do backend** (gate) e **o que conferir**. Em conflito, o roteiro vale para a ordem e a spec para o conteúdo. Caminhos `@/` são relativos a `.agent/`.

## 1. Como usar

Cada sessão segue o `AGENT.md` §3 e a skill `doc` por spec. A série atravessa dois módulos: `inventory` (B0) e `purchasing` (o resto). **Uma spec ativa por vez** em `@/specs/active/`; com sessões paralelas na mesma branch, antes de cada push `git fetch` + `git merge --no-edit FETCH_HEAD` (nunca força). Ao retomar, siga o primeiro passo da sua camada que ainda não está em `completed/`.

Leitura obrigatória: [`ACORDO.md`](../../docs/purchasing/ACORDO.md); [`figma/LINKS.md`](../../docs/purchasing/figma/LINKS.md) (seção "Onda 3": frames, decisões 1 a 8 do design, textos aprovados, o que ficou sem frame); [`figma/REVISOES-ONDA-3.md`](../../docs/purchasing/figma/REVISOES-ONDA-3.md) (vocabulário "lista de compra", o que o design mudou, decisões leves); [`learn/`](../../docs/purchasing/learn/README.md); [`./README.md`](./README.md).

## 2. Passos

Dependências: B0 → B1 → B2, B3; B4 independente (pode ir em paralelo); F1 → F2 → F3, F4; F1 + F2 → F5; F1 → F6. Gate: F1 (listas) espera B1 e B2; F2 e F3 esperam B1 (com a Rev. 2); F4 espera B1 e B2; F5 espera B3 (e B2 para a origem na linha); F6 espera B4. A parte de **Fornecedores** do F1 não tem gate.

| # | Spec | Módulo (skill `doc`) | Camada | Depende de | Skills |
|---|------|----------------------|--------|------------|--------|
| B0 | [Inventory 55 Rev. 3](../inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) — `LastPurchase.quantity_base` | `inventory` | Backend | Onda 2 | `tdd` |
| B1 | [Purchasing 10](./completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) — listas e a migração da Onda 3 | `purchasing` | Backend + migração | B0 | `tdd`, `migration` |
| B2 | [Purchasing 11](./completed/SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md) — origem da compra | `purchasing` | Backend | B1 | `tdd` |
| B3 | [Purchasing 12](./completed/SPEC-12-OVERVIEW-PURCHASING.md) — filtros e cartões | `purchasing` | Backend | B1 (índices), B2 | `tdd` |
| B4 | [Purchasing 13](./completed/SPEC-13-PRICE-ANALYSIS-PURCHASING.md) — Análise de preços (Rev. 1) | `purchasing` | Backend | Onda 2 | `tdd` |
| F1 | [Purchasing 14](./completed/SPEC-14-FRONT-WAVE3-BASE-SUPPLIERS-PURCHASING.md) — base e Fornecedores no menu Compras | `purchasing` | Frontend | Gate B1 e B2 (só listas) | `tdd` |
| F2 | [Purchasing 15](./completed/SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) — Listas: lista e detalhe | `purchasing` | Frontend | F1, Gate B1 (Rev. 2) | `tdd`, `design` |
| F3 | [Purchasing 16](./completed/SPEC-16-FRONT-PURCHASE-LIST-FORM-PURCHASING.md) — Nova e Editar lista | `purchasing` | Frontend | F2, Gate B1 | `tdd`, `design` |
| F4 | [Purchasing 17](./completed/SPEC-17-FRONT-PURCHASE-FROM-LIST-PURCHASING.md) — compra a partir da lista | `purchasing` | Frontend | F2, Gate B1 e B2 | `tdd`, `design` |
| F5 | [Purchasing 18](./completed/SPEC-18-FRONT-OVERVIEW-PURCHASING.md) — Visão Geral | `purchasing` | Frontend | F1, F2, Gate B3 | `tdd`, `design` |
| F6 | [Purchasing 19](./completed/SPEC-19-FRONT-PRICE-ANALYSIS-PURCHASING.md) — Análise de preços | `purchasing` | Frontend | F1, Gate B4 | `tdd`, `design` |

Todas terminam com `code-review` (§3 da skill) e a §7 da skill `doc`; F3 e F4 podem trocar de ordem; F6 pode ir em paralelo a F2–F5. Perguntas respondidas: **Q-F1 B**, **Q-F2 A**, **Q-F3** sem legenda nem atalho. A **Revisão 2 da Purchasing 10** (Q-F1 B: casos 56 a 63) é implementada no B1, sem migração nova.

- **B0:** só acrescenta `quantity_base` ao `LastPurchase`; sem migração; conferir quem lê o dataclass (`purchase_reads`). Pronto: casos da Rev. 3 e suítes do `inventory` e `purchasing` verdes.
- **B1:** a **migração única da Onda 3** (tabelas da lista, origem na compra, índices da Visão Geral); encadear no head, revisar o autogenerate (`CHECK`s e índices parciais), `downgrade` só com confirmação (`AGENT.md` §6.2) e provado por diff de schema (`_shared/2026-12-04`); calendário copiado da Contagem; avisar o frontend (destrava F1 listas, F2, F3). Pronto: 63 casos e `alembic check` limpo.
- **B2:** `source_list_id` no `POST`, `source_list` nas leituras; trava da lista na mesma ordem da exclusão (`_shared/2026-12-12`); avisar (destrava F4 e a origem do F5). Pronto: 14 casos.
- **B3:** filtros num só `_list_filter`; cartões numa consulta; fuso de São Paulo comparando instantes (`_shared/2026-12-16`); avisar (destrava F5). Pronto: 30 casos.
- **B4:** só as cópias da compra; três consultas fixas; identidade do resto da diferença exata na compra e em cada Pedido; avisar (destrava F6). Pronto: 31 casos.
- **F1:** mexe fora da feature (previsto): `router.ts`, `navigation.ts` (sai `SUPPLIERS_ROUTE_NAME`), `InventoryView` (sai o botão) e os testes que citam `/estoque/fornecedores`; `source_list` obrigatório (nullable) nos schemas; fixtures da Onda 2 ganham `source_list: null`. Pronto: 17 casos, endereços antigos redirecionam e `check_harness.py` limpo.
- **F2:** colunas "Última compra" e "Fornecedores" e o bloco do resumo pela Rev. 2 da 10; rotas aninhadas `listas` › `:listId` › `''`; dias da semana copiados da Contagem. Pronto: 34 casos e verificação contra os frames `2149:2372` e `2149:2485`.
- **F3:** `PurchaseItemSearchField` ganha props de texto (regressão da 06, caso 26); prévia do calendário na tela (Q-F2 A), com os casos do backend repetidos. Pronto: 40 casos e verificação contra o frame `2149:2600` (Nova lista pelo desenho aprovado).
- **F4:** reaproveita o editor da 06; a linha em branco "0 {unidade}" e o rodapé "N com quantidade zerada" valem para **todo** rascunho (nota na 06); testar regressão da Nova compra em branco e da Sugestão. Pronto: 21 casos e verificação contra o frame `2161:2818`.
- **F5:** estende `PurchasesView`, `PurchaseFilters`, `PurchasesTable` (05) e reaproveita `CancelPurchaseDialog` e `usePurchaseActions` (09). Pronto: 30 casos e verificação contra `2149:2261`.
- **F6:** nenhuma soma de valores na tela; textos pelas parcelas da 13 (identidade §6.3). Pronto: 27 casos e verificação contra `2149:2717`.

## 3. Gate entre as sessões

| Frontend | Espera do backend | Antes do gate |
|----------|-------------------|---------------|
| F1 | Fornecedores: nada. Listas e origem: **Purchasing 10 e 11** | API simulada; pilha real das listas "não verificada" |
| F2, F3 | **Purchasing 10** (com a Inventory 55 Rev. 3) | Idem |
| F4 | **Purchasing 10 e 11** | Idem |
| F5 | **Purchasing 12** e a 11 (origem na linha) | Idem |
| F6 | **Purchasing 13** (com a Rev. 1) | Idem |

Procedimento (skill `series`, `sessoes-paralelas.md` §3): `git fetch origin feat/purchasing`; conferir a spec em `.agent/specs/purchasing/completed/` no `origin`; `git merge --no-edit FETCH_HEAD`, preservando as duas partes dos docs; ler o **contrato real** e comparar com a spec de frontend (`code` e `field` de `PURCHASE_LIST_*`, `item_ids.{i}`, `source_list_id`, `date_to`; `next_dates`, `due_today`, `problem`, `supplier_source`, `source_list`, os três valores do resto da diferença; decimais em texto; datas `YYYY-MM-DD`); divergência: **parar e perguntar**. O backend avisa só B1 a B4: `<Spec NN> concluída; commit <hash> em origin/feat/purchasing`.

## 4. Branches e entrega

Tudo na `feat/purchasing` (usuário), sem `--force` nem rebase. Um commit por spec (inglês, Conventional Commits); **um único PR para a `develop`** no fim, a pedido. Docs compartilhados: cada sessão **acrescenta**, sem reordenar. Backend e frontend vão juntos para produção: a tela das listas depende da migração da 10 e a Visão Geral dos cartões da 12.

## 5. Verificação final (skill `verify`, backend e frontend locais, 1280 e 390 px)

1. Favorito antigo `/estoque/fornecedores`: vai para `/compras/fornecedores` ("Início › Compras › Fornecedores"); a Visão Geral de Estoque sem o botão. 2. Compras: "Listas de compra", "Fornecedores", "Nova compra" e quatro cartões sem legenda nem atalho. 3. "Nova lista": nome, semanal (seg, qua, sáb), dois insumos (um inativado depois em Estoque): detalhe com "Próxima compra: …"; após inativar o insumo, "Insumo inativo: não entra na compra"; após a primeira compra, a linha da lista mostra última compra e fornecedores. 4. Editar: muda para mensal, inclui um insumo, salva; duas abas: a segunda recebe o conflito com "Recarregar e descartar minhas alterações". 5. "Fazer compra": Nova compra com nome da lista, "0 kg", "N com quantidade zerada", "Criada a partir da lista … · ainda não salva", insumo inativo de fora. 6. Salvar com 0: "Informe a quantidade."; preenchendo, `CP-NNNN · da lista …` também na Visão Geral. 7. Período do mês e um fornecedor: lista filtrada, URL com `de`, `ate`, `fornecedor`, recarregar mantém. 8. Menu ⋯: descarta rascunho; "Cancelar compra" desabilitado numa Recebendo; cancela uma Feita. 9. Recebe e conclui com um insumo sem referência e um que não veio; "Análise de preços" pelo ⋯: alternador já na Análise, resumo, barra e "O resto da diferença …" com as duas parcelas, um cartão por Pedido. 10. Excluir a lista usada: a compra segue "da lista {nome}". 11. Inativar uma lista: sai do "Para hoje", selo "Inativa". 12. Cozinheiro em `/compras/listas` e `/compras/fornecedores`: "sem permissão". Falha de ambiente = "não verificado, com o motivo"; bloqueio de critério: perguntar (`AGENT.md` §7).

## 6. Fechamento e fora do roteiro

Depois de B4 e F6 em `completed/`: integrar, suítes completas, revisão do diff (`code-review` §3), verificação da §5, docs (`SUMMARY.md` e `CHANGELOG.md` de `purchasing`, `inventory`, `nav`; `AGENT.md` §1 e `CODEMAP.md`), aprendizados e, a pedido, o PR. **Fora:** geração de rascunho pela lista, "Expirado", lembretes e notificações (**saíram**, decisão 1 do design); histórico de compras por lista, ordenação e exportação (decisão 4; specs §2); subitens na barra lateral (Purchasing 14 D2). Pedido fora disso é escopo novo: parar e perguntar.
