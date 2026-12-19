# Revisões das specs pedidas pelo design da Onda 3 — `purchasing` (Listas de compra, Visão Geral e Análise de preços)

_2026-12-19 · Status: **aplicado** nas specs de backend como "Revisão 1" (Purchasing 10 a 13) e em nota nas specs concluídas Inventory 55 (Revisão 3), Purchasing 02 e Purchasing 05. O usuário aprovou a mudança de comportamento no design (decisões 1 a 8 do [`LINKS.md`](./LINKS.md)) e **respondeu à pergunta da última compra: estender o `inventory`** (2026-12-19). As decisões leves do §4 aguardam a confirmação em bloco._

Base: frames aprovados em [`LINKS.md`](./LINKS.md) (grupo "1 · Visão Geral e Listas de compra — Onda 3" e "Compra 07"), a tabela "Divergências em relação às specs aprovadas" do mesmo arquivo e o [aprendizado](../learn/2026-12-19-wave3-design-follows-implemented-system.md) da sessão de design.

Legenda: **[Usuário]** decisão do usuário. **[Design]** o que os frames aprovados pedem. **[Decisão leve]** proposta desta sessão, aceita pela recomendação até o usuário dizer o contrário.

---

## 1. A mudança de nome e de comportamento: recorrência vira "Lista de compra"

**[Usuário]** (decisão 1 do design) "A recorrência não gera rascunho: vira Lista de compra." Uma lista salva com os insumos e um calendário só indicativo; "Fazer compra" abre a Nova compra já montada, e nada é gravado até salvar. Sem geração ao abrir Compras, sem "Expirado".

| Antes (specs aprovadas em 2026-12-19) | Agora |
|----------------------------------------|-------|
| Recorrência com calendário que **gera** rascunho (Purchasing 10 e 11) | **Lista de compra** com calendário **indicativo**: nada é gerado, nada expira |
| Itens com quantidade, unidade ou embalagem e fornecedor (Q1 A) | Itens só com o **insumo** (a quantidade é informada na hora da compra) |
| `status` `active` / `paused`; `next_occurrence_on` gravado | `status` `active` / `inactive`; as próximas datas são **calculadas na leitura** |
| `POST /recurrences/generate`, status `expired`, `PURCHASE_EXPIRED` | **Saem** |
| Compra gerada guarda `recurrence_id`, `recurrence_name`, `occurrence_on`, `expired_at` | A compra guarda só a **origem**: `source_list_id` e `source_list_name` |

Tradução de vocabulário (código em inglês, tela em PT-BR):

| Tela (PT-BR) | Código |
|--------------|--------|
| Lista de compra, Listas de compra | `purchase list`, `/purchase-lists`, tabelas `purchase_lists` e `purchase_list_items` |
| Ativa / Inativa | `active` / `inactive` |
| "Para hoje", "Próxima compra: hoje, sáb 19/12 · depois seg 21/12" | `due_today`, `next_dates` (até 2 datas) |
| "da lista {nome}" | `source_list` (`id`, `name`) na compra |
| Erros | `RECURRENCE_*` viram `PURCHASE_LIST_*` (`PURCHASE_LIST_NOT_FOUND`, `_NAME_TAKEN`, `_CHANGED`, `_LIMIT_REACHED`, `_STARTS_IN_PAST`) |

A spec 10 mudou de nome (`SPEC-10-PURCHASE-LISTS-PURCHASING.md`) e a 11 também (`SPEC-11-PURCHASE-FROM-LIST-PURCHASING.md`): a 11 deixa de gerar rascunho e passa a cuidar da **origem da compra**.

---

## 2. Resumo por spec

| Spec | Muda? | O quê |
|------|-------|-------|
| Purchasing 10 | **Sim (reescrita)** | Lista de compra: cadastro, calendário indicativo (`next_dates`, `due_today`), situação Ativa/Inativa, só insumos; a leitura traz fornecedor sugerido, última compra, preço de referência e `problem`; migração sem `expired`, sem `occurrence_on`; a Purchasing 01 não muda |
| Purchasing 11 | **Sim (reescrita)** | Sai a geração e o "Expirado". Entra a **origem da compra** (`source_list` no `POST /purchases` e nas leituras) |
| Purchasing 12 | **Sim (ajuste)** | Sai `status=expired`; o card de rascunhos não precisa excluir o expirado; a linha da lista traz `source_list` |
| Purchasing 13 | **Sim (ajuste)** | Três valores novos nos totais (`quantity_effect`, `without_reference_paid`, `not_received_estimated`) e `estimated_total` por linha, para o texto do "resto da diferença" |
| Inventory 55 (concluída) | **Sim (Revisão 3)** | `LastPurchase` ganha `quantity_base` (a quantidade da última Entrada) |
| Purchasing 02 (concluída) | Nota | `PurchaseOut`, `PurchaseListOut` e `CreatePurchaseRequest` ganham a origem (Purchasing 11); a pergunta da quantidade zerada fica como está |
| Purchasing 05 (frontend, concluída) | Nota | Menu ⋯ por linha, os botões do cabeçalho e os cartões ficam para a spec de frontend da Onda 3 |
| Purchasing 01 (concluída) | **Sem mudança** | Sem `expired`, o `CHECK` de status e o teste do caso 06 continuam como estão |

---

## 3. O que o design aprovado muda (divergências do `LINKS.md`, agora aplicadas)

| Desenho | Spec antes | Aplicado em |
|---------|-----------|-------------|
| Lista só com insumos; por insumo: fornecedor, última compra (quantidade e data) e preço de referência | Itens com quantidade, unidade ou embalagem e fornecedor (Q1 A) | Purchasing 10 §5 e §6.9 |
| Fornecedor = o da **última compra**; sem histórico, o vinculado de menor preço (decisão 11) | Fornecedor escolhido na linha | Purchasing 10 §6.9 (D6) |
| "Fornecedor inativo: entra sem fornecedor", "Insumo inativo: não entra na compra" | `problem` (`item_inactive`, `package_unavailable`, `supplier_unavailable`) | Purchasing 10 `PurchaseListLineProblem` (sem `package_unavailable`: a lista não guarda embalagem) |
| Última compra com **quantidade** e data | `LastPurchase` sem quantidade | **Inventory 55 Revisão 3** (resposta do usuário) |
| Calendário indicativo, selo "Para hoje", "Próxima compra: hoje, sáb 19/12 · depois seg 21/12" | `next_occurrence_on` gravado e usado na geração | Purchasing 10 §6.4 (`next_dates`, `due_today`) |
| Situação Ativa/Inativa no lugar de pausar | `PATCH .../status` com `paused` | Purchasing 10 §4.5 |
| Lista sem histórico de compras; o detalhe mostra só a última compra **do insumo** | `last_purchase` da recorrência (a compra gerada) | Sai; a origem fica na compra (Purchasing 11) |
| "CP-0047 · da lista {nome}" na lista e na compra; "Criada a partir da lista {nome} · ainda não salva" | `recurrence` na compra | Purchasing 11 `source_list` |
| Nova compra a partir da lista com quantidade zerada | `quantity > 0` na linha | **Só na tela** (a): salvar e "Fazer compra" pedem para trocar o 0; o `CHECK` fica. Já é o comportamento da Purchasing 06 (D8, caso 17) |
| Cartões da Visão Geral, filtros de período e fornecedor, botões "Listas de compra" e "Fornecedores" | Purchasing 12 (cards, filtros, "Recorrências") | Purchasing 12, só o nome do atalho e o fim do "Expirado" |
| Menu ⋯ por linha (Abrir compra, Receber entrega, Cancelar compra) | Purchasing 05: "sem menu ⋮ na linha" | Nota na Purchasing 05; a spec de frontend da Onda 3 desenha por situação |
| Análise de preços: estimado, pago, diferença, barra, texto "Os preços subiram R$ X (+Y%) nos N insumos comparados" e o resto da diferença | `price_impact` e `price_impact_percent` | Purchasing 13: o texto do preço usa o que já existe; o do **resto** pede os três valores novos |
| Fornecedores no menu Compras | Sem backend | Só frontend (rota, menu e redirecionamento) |

---

## 4. Decisões leves (aceitas pela recomendação; o usuário confirma em bloco)

1. **Quantidade zerada: opção (a), só na tela.** O `CHECK` `ck_purchase_items_quantity_positive` fica; a Nova compra a partir da lista monta as linhas com `''` (em branco, "0" no texto do frame) e a Purchasing 06 já bloqueia salvar e "Fazer compra" até preencher.
2. **Renomear por completo** para "lista de compra" (rotas, tabelas, erros, arquivos), como a Onda 2 fez com "Compra" e "Pedido". As specs 10 e 11 mudam de nome de arquivo.
3. **Nenhuma rota "itens da lista para a compra".** O detalhe da lista já traz, por insumo, tudo o que a linha da Nova compra precisa (`item`, `category`, `balance`, `packages`, fornecedor sugerido, referência, última compra); a tela monta a linha como monta a de uma busca de insumo.
4. **A origem só nasce na criação.** `source_list_id` vai no `POST /purchases`; o `PATCH` não o muda. Excluir a lista limpa o `source_list_id` e a compra fica com o nome copiado.
5. **A lista aceita ser origem mesmo Inativa** (a API não recusa; "Fazer compra" em lista inativa é regra de tela).
6. **"Para hoje" é só calendário:** `due_today` é verdadeiro quando hoje é uma data da lista e a lista está Ativa. Não olha se já houve compra hoje.
7. **Fuso e limites mantidos:** `America/Sao_Paulo`, até 50 listas por empresa, até 100 insumos por lista, nome único, `starts_on` não pode ser no passado.
8. **Sem lista de compras feitas por lista.** O desenho mostra só a última compra **do insumo**; a "última compra da lista" (`last_purchase` da recorrência) sai.
9. **Sem frame (estados):** erros e estados da seção "Sem frame" do `LINKS.md` ficam para a spec de frontend, com o desenho mínimo aprovado antes.

---

## 5. Ainda sem frame (a spec de frontend descreve o desenho mínimo e o usuário aprova antes)

Os da seção "Sem frame" do [`LINKS.md`](./LINKS.md): Nova lista, diálogos (excluir lista, sair sem salvar, inativar lista), estados de carregando, vazio, busca sem resultado, erro, sem permissão, nome repetido, limite de listas, data no passado, alteração por outra pessoa e insumo repetido; cartões da Visão Geral com erro, zeros no começo do mês e período inválido; Análise com redução de preço, sem nada recebido e `PURCHASE_NOT_COMPLETED`; menu ⋯ por situação; Fornecedores no menu Compras; celular.

## 6. O que falta da fase 4 (depois da aprovação destas revisões)

Specs de frontend da Onda 3 (com o Inventário do Figma), o índice e o `ROTEIRO-IMPLEMENTACAO-ONDA-3.md` (skill `series` §6, itens 3 a 6). Não escritos nesta rodada.
