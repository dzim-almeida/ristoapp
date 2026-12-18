# Revisões das specs pedidas pelo design — `purchasing` (Fornecedores)

_2026-12-18 · Status: **aprovado pelo usuário (2026-12-18)**: Q1 a Q4 na recomendação A e as 8 propostas leves em bloco (§5). **Aplicado como Revisão 1** nas [Inventory 52](../../../specs/inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) e [53](../../../specs/inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) em 2026-12-18 (skill `series` §6, passo 2); a 54 não muda._

Base: frames aprovados em [`LINKS.md`](./LINKS.md) (Fornecedores 01 Lista `2083:1190`, 02 Cadastrar `2085:1297`, 03 Editar `2085:1535`; conferidos pelo Figma MCP nesta sessão, só leitura), [acordo](../ACORDO.md) decisões 3, 7, 8 e 9, [V2](../VISAO-FUNCIONALIDADES-V2.md) §1 e as specs aprovadas [Inventory 52](../../../specs/inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md), [53](../../../specs/inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) e [54](../../../specs/inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md).

Legenda: **[Usuário]** decisão do usuário já tomada (Rodada 0 e 1 do design). **[Proposta]** proposta desta sessão, que só vale depois do ok. **[Pergunta]** fica para o lote do §5.

---

## 1. Resumo

| Spec | Muda? | O quê |
|------|-------|-------|
| Inventory 52 | **Sim** | Rota única de gravação do Editar (`PATCH /suppliers/{supplier_id}` ampliado), token de concorrência, `updated_at` do fornecedor passa a refletir vendedores e vínculos, destino das rotas de vendedor e de situação |
| Inventory 53 | **Sim** | Bloco `items` da gravação única (vincular, corrigir preço, desvincular em lote), ordem de trava para vários insumos, busca de insumo para vincular, `search` da lista de vínculos |
| Inventory 54 | **Sem mudança** | O desenho confirma a regra (dica "Entradas com este fornecedor também atualizam o preço"; fornecedor inativo fora de novas entradas). Só um cuidado de implementação já coberto: a Entrada não mexe no `updated_at` do fornecedor (§2.4) |

O que o desenho **confirma sem mudança**: lista (busca por fornecedor ou vendedor, select "Todas as situações", vendedor principal com telefone, nº de vendedores, nº de insumos, paginação) = `GET /suppliers` e `SupplierListOut` da 52; Cadastrar (Dados + Vendedores, sem insumos) = `POST /suppliers` da 52; "Cadastrado em · Atualizado em" = `created_at`/`updated_at` do `SupplierOut`; origem do preço (Manual, Entrada, Estorno, Unidade alterada) = `SupplierPriceSource` da 53; diálogo de preço em R$ por unidade de exibição, opcional, "Limpar preço" = `price` da 53 com `null`; sem tela de histórico de preço = D9 da 53 segue.

---

## 2. Inventory 52 — Fornecedores e vendedores

### 2.1. O que o desenho muda

**[Usuário]** O Editar é um **formulário único** com "Salvar alterações" e "Descartar alterações": dados, situação, vendedores, vínculos e preços só gravam no Salvar, **tudo ou nada** (LINKS, Rodada 0, decisões 3 a 5). Hoje a 52 grava por ação: `PATCH /suppliers/{id}`, `PATCH /status`, quatro rotas de vendedor (§4 da 52), cada uma com `commit` próprio (§6.4).

**[Usuário]** Vendedores em linhas editáveis com rádio "Principal" e botão tracejado, até 10 (LINKS, Rodada 1, ajuste 1). No Cadastrar isso já cabe no `POST /suppliers` (`vendors` com `is_primary`).

### 2.2. Rota única de gravação — **[Proposta]**

`PATCH /api/v1/inventory/suppliers/{supplier_id}` passa a ser a gravação do Editar. Motivo da forma: `api-contract.md` §2 ("não usamos `PUT`; alteração é sempre `PATCH`") e o precedente `PATCH /recipes/{recipe_id}`, em que `items` e `steps` enviados substituem a composição (Tech-spec 03 §4.6). `InventoryWriterContext` (admin e estoquista; cozinheiro `403 FORBIDDEN_ROLE`). Sucesso `200 SuccessResponse[SupplierOut]`.

Corpo (`UpdateSupplierRequest`, substitui o da 52 §5):

```json
{
  "expected_updated_at": "2026-12-15T14:03:11.204Z",
  "name": "Distribuidora Alvorada",
  "description": "Laticínios e frios. Entregas de segunda a sexta até as 10h.",
  "is_active": true,
  "vendors": [
    { "id": "8b0e…", "name": "Mariana Souza", "phone": "11912345678", "is_primary": true },
    { "name": "Renata Faria", "phone": "11974560011", "is_primary": false }
  ],
  "items": {
    "link":      [ { "item_id": "3c2a…", "price": "38.9000" } ],
    "set_price": [ { "item_id": "91fd…", "price": "24.5000" }, { "item_id": "a7e0…", "price": null } ],
    "unlink":    [ "5d44…" ]
  }
}
```

Exemplos fictícios. Semântica de cada bloco:

| Bloco | Ausente | Enviado |
|-------|---------|---------|
| `expected_updated_at` | `422` (obrigatório; ver Q1) | Igual ao `updated_at` atual do fornecedor, ou `409 SUPPLIER_CHANGED` |
| `name`, `description` | Não muda | Como a 52 hoje (`name: null` → `422`; `description: null` limpa) |
| `is_active` | Não muda | Grava a situação (absorve o `PATCH /status`; mesmo valor não muda nada) |
| `vendors` | Vendedores não mudam | **Lista completa** (até 10), como o `items` da ficha: linha **com `id`** atualiza aquele vendedor; **sem `id`** cria; vendedor atual **cujo `id` não veio** é removido (exclusão física, D8 da 52). `[]` remove todos |
| `items` | Vínculos não mudam | **Diferença**, não lista completa: a tabela do Editar é paginada ("Mostrando 1–6 de 12 insumos" no frame 03), então a tela não tem todos os vínculos. `link` vincula (com preço opcional), `set_price` corrige ou limpa, `unlink` desvincula. Detalhe no §3.2 |

Regras do corpo (validação Pydantic, `422 VALIDATION_ERROR` com o caminho em `field`, como o `core/errors.py` já monta: `vendors.1.phone`, `items.link.0.price`):
- `vendors`: até 10; no máximo um `is_primary=true`; `id` repetido na lista recusado. Com vendedores e nenhum principal, o **primeiro** vira principal (a mesma regra do cadastro, 52 §6.2.1).
- `items`: cada `item_id` aparece **uma vez** somando as três listas; até **100 operações** por gravação (`SUPPLIER_SAVE_ITEM_CHANGES_MAX = 100`, o mesmo teto do `page_size`), para a transação e as travas terem limite.
- Corpo sem nenhuma mudança efetiva (só o `expected_updated_at`, ou tudo igual ao gravado): `200`, nada gravado, `updated_at` igual. A tela já desabilita o botão ("Nenhuma alteração para salvar"), isto é só a defesa.

Processamento (uma transação; qualquer erro desfaz tudo):
1. Fornecedor do path sem trava: `404 SUPPLIER_NOT_FOUND`.
2. **Trava os insumos** de `items` (as três listas), **ordenados por `id`**, com `FOR UPDATE` e `populate_existing` (uma função nova de trava em lote ao lado de `lock_item`). A ordem por `id` evita impasse entre duas gravações; insumo antes do fornecedor mantém a ordem da 53 §6.2.5 (insumo → fornecedor → vínculo), a mesma da Entrada, e evita o impasse com ela.
3. **Trava o fornecedor** com `FOR NO KEY UPDATE` + `populate_existing` (52 §6.2.7) e confere `expected_updated_at` → `409 SUPPLIER_CHANGED`.
4. Dados e situação (`409 SUPPLIER_ALREADY_EXISTS`, `field=name`).
5. Vendedores: `id` que não é deste fornecedor (ou de outra empresa) → `404 VENDOR_NOT_FOUND`, `field=vendors.{i}.id`. Ordem de escrita: remove os que saíram, `clear_primary`, `flush`, atualiza e cria (o índice parcial nunca vê dois principais, 52 §6.4).
6. Vínculos (§3.2), avaliados contra a **situação final** do fornecedor nesta gravação: inativar e vincular na mesma gravação → `409 SUPPLIER_INACTIVE`; reativar e vincular → aceito.
7. Se algo mudou em 4 a 6: `updated_at` do fornecedor = agora (explícito; ver §2.4). `commit`. Devolve o `SupplierOut` relido.

Erros de negócio param no **primeiro** e trazem o caminho da linha em `field` (o corpo de erro tem um `field` só, `api-contract.md` §5.1). Novos ou com `field` novo:

| Código | Status | `field` | Mensagem (texto de tela, aguarda aprovação) |
|--------|--------|---------|------------|
| `SUPPLIER_CHANGED` (novo) | `409` | — | "Este fornecedor foi alterado por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças." |
| `VENDOR_NOT_FOUND` | `404` | `vendors.{i}.id` | A da 52 |
| `SUPPLIER_ALREADY_EXISTS` | `409` | `name` | As da 52 |
| Erros do vínculo | ver §3.2 | `items.{bloco}.{i}.item_id` | As da 53 |

`VENDOR_LIMIT_REACHED` e `VENDOR_IS_PRIMARY` **não saem** desta rota: o limite vira `422` do corpo (a lista é completa) e o principal é sempre um quando há vendedores. A tela trata "remover o principal" sozinha (LINKS, sem frame: escolher outro antes).

Logs só com ids e contagens (vendedores criados, atualizados e removidos; vínculos por bloco), nunca nome nem telefone.

### 2.3. Destino das rotas por ação — **[Pergunta Q2]**

Com a gravação única, as rotas de vendedor (`POST /vendors`, `PATCH /vendors/{vendor_id}`, `POST .../primary`, `DELETE .../vendors/{vendor_id}`) e o `PATCH /status` **não têm mais tela** que as use, exceto se o menu ⋮ da lista inativar direto (Q3). Recomendação: removê-las da 52 antes de implementar (YAGNI; ainda não há código). Impacto: `services/suppliers.py` perde `add_vendor`, `update_vendor`, `make_primary`, `remove_vendor` (e `set_supplier_status`, se Q3 = A); erros `VENDOR_LIMIT_REACHED` e `VENDOR_IS_PRIMARY` saem do `errors.py`; casos 10, 11 e 18 a 27 viram casos da gravação única (§2.5); caso 29 vira concorrência da gravação.

### 2.4. `updated_at` do fornecedor — **[Proposta]**

Hoje a 52 só muda `updated_at` quando a linha de `suppliers` muda (`TimestampMixin`); vendedor e vínculo não tocam nela. Para o "Atualizado em" do frame 03 e o token de concorrência valerem, toda gravação da rota única que muda **qualquer** bloco grava `suppliers.updated_at = now`. A Entrada (Inventory 54) e a correção de preço pelo detalhe do insumo (rotas da 53 por par) **não** mudam o `updated_at` do fornecedor: preço de vínculo não é edição do cadastro, e o preço segue "o último valor vence" (decisão 9). Consequência aceita: uma Entrada entre abrir e salvar o Editar não gera `409`; se a tela corrigir à mão o mesmo preço, o valor da tela vence e as duas mudanças ficam no histórico.

### 2.5. Casos de teste a acrescentar (resumo para a Revisão)

Gravação única: só dados; só situação; vendedores criar + atualizar + remover numa gravação; trocar o principal; `[]` remove todos; nenhum principal → o primeiro; dois principais, 11 vendedores, `id` repetido → `422` com caminho; `id` de outro fornecedor ou empresa → `404 VENDOR_NOT_FOUND` com `field=vendors.{i}.id`; `expected_updated_at` velho → `409 SUPPLIER_CHANGED`; corpo sem mudança → `200` e `updated_at` igual; **tudo ou nada**: nome válido + `link` inválido → nada gravado (nome, vendedores e vínculos como antes); isolamento (fornecedor da empresa B → `404`); cozinheiro `403`. Concorrência (`committed_company`): duas gravações com o mesmo `expected_updated_at` → um `200` e um `409 SUPPLIER_CHANGED`; gravação com `items` ao mesmo tempo que uma Entrada do mesmo insumo com o fornecedor → sem `DeadlockDetected`.

---

## 3. Inventory 53 — Vínculo, preço e histórico

### 3.1. O que o desenho muda

**[Usuário]** Insumos do Editar sem botão "Vincular": a busca ("Buscar insumo por nome ou SKU para vincular") procura insumos **da empresa**; escolher um abre o diálogo "Editar preço" e o insumo entra na tabela "Insumos e preços", gravado só no Salvar. A busca **não filtra mais** a tabela de vinculados (LINKS, Rodada 1, ajuste 3).

### 3.2. Bloco `items` da gravação única — **[Proposta]**

Regras de cada operação = as da 53 por par (§6.2), aplicadas dentro da transação do §2.2, com os insumos já travados:

| Operação | Regra | Erros (`field` = `items.{bloco}.{i}.item_id`) |
|----------|-------|--------|
| `link` `{item_id, price?}` | 53 §6.2.1: insumo da empresa, bruto, ativo; fornecedor ativo (na situação final); par sem vínculo; insumo com menos de 20 fornecedores. Com `price`, nasce com preço e histórico `manual` | `404 ITEM_NOT_FOUND`, `409 ITEM_INACTIVE`, `409 SEMI_PREPARED_SUPPLIER_NOT_ALLOWED`, `409 SUPPLIER_ITEM_ALREADY_LINKED`, `409 ITEM_SUPPLIER_LIMIT_REACHED`, `409 SUPPLIER_INACTIVE` (este com `field=is_active` quando a própria gravação inativa) |
| `set_price` `{item_id, price}` | 53 §6.2.3: preço por unidade de exibição; `null` limpa; mesmo valor não grava nada; aceita fornecedor e insumo inativos | `404 SUPPLIER_ITEM_NOT_FOUND`, `404 ITEM_NOT_FOUND` |
| `unlink` `item_id` | 53 §6.2.4: apaga o vínculo; o histórico do par fica | `404 SUPPLIER_ITEM_NOT_FOUND`, `404 ITEM_NOT_FOUND` |

- Toda mudança de preço passa por `apply_price` (53 §6.4), a única porta: histórico com `source=manual`, `actor_name=ctx.name` e `created_at` da aplicação. Vincular com preço gera **uma** linha de histórico.
- Ordem das travas para vários insumos: todos os insumos por `id` → fornecedor → vínculos (acréscimo à 53 §6.2.5 e à D11).
- O `ITEM_INACTIVE` e o `ITEM_SUPPLIER_LIMIT_REACHED` ganham `field` na rota única (na 53 por par são `—`), para a tela marcar a linha.

### 3.3. Rotas por par da 53 — **[Proposta]** manter

`POST /suppliers/{id}/items`, `PATCH`/`DELETE /suppliers/{id}/items/{item_id}` e `GET /items/{item_id}/suppliers` **ficam**: são as rotas do detalhe do insumo (I-01, I-02; acordo, decisão 9 "corrigido à mão no fornecedor e no detalhe do insumo"), que ainda não tem frame. A tela de Fornecedores deixa de usar as de escrita. Para não duplicar regra, a rota por par e o bloco `items` chamam as **mesmas** funções de `services/supplier_items.py` (as de hoje passam a receber os insumos já travados e não fazem `commit`; a rota por par faz o `commit`).

### 3.4. Busca de insumo para vincular — **[Pergunta Q4]**

O frame e a lista "sem frame" pedem resultados com "Já vinculado". A tabela é paginada, então a tela não sabe sozinha quais insumos já estão vinculados. A 53 não tem rota para isso, e o `GET /items` não pode ganhar filtro de fornecedor sem `items.py` usar fornecedor fora da fachada (52 §6.7). Recomendação no §5.

### 3.5. `search` de `GET /suppliers/{supplier_id}/items` — **[Proposta]** remover

A busca do Editar não filtra mais a tabela (Rodada 1, ajuste 3), e nenhuma outra tela lista vínculos de um fornecedor. Remover `search` do `ListSupplierItemsQuery` (YAGNI); o caso 16 da 53 fica só com a paginação. A lista mantém a ordem fixa por nome do insumo, e o contador "12 insumos" do frame vem do `meta.total_items` (ou do `item_count` do `SupplierOut`, iguais).

### 3.6. Casos de teste a acrescentar (resumo)

`link` com e sem preço (uma linha de histórico com preço); `set_price` com valor, mesmo valor (sem histórico) e `null`; `unlink` mantém histórico; `item_id` em duas listas → `422`; 101 operações → `422`; cada recusa da tabela do §3.2 com o `field` do caminho; inativar e vincular na mesma gravação → `409 SUPPLIER_INACTIVE`; reativar e vincular → `200`; tudo ou nada com um `link` inválido no fim da lista (os anteriores não ficam gravados); insumo da empresa B em `link` → `404 ITEM_NOT_FOUND`.

---

## 4. Inventory 54 — Fornecedor na Entrada

**Sem mudança.** O frame 03 só confirma o que a 54 já diz (preço atualizado pela Entrada, origem "Entrada" e "Estorno" na tabela, inativo fora de novas entradas). A ordem de travas da rota única (§2.2, insumo → fornecedor → vínculo) foi escolhida para continuar compatível com a da Entrada (54 D4). A Nova movimentação com fornecedor não tem frame (fora desta rodada).

---

## 5. Perguntas do lote 1 (respondidas)

> **Respostas do usuário (2026-12-18):** Q1 A, Q2 A, Q3 A, Q4 A; propostas leves 1 a 8 aceitas em bloco. Com isso, o `PATCH /status` e as quatro rotas de vendedor saem da Inventory 52, e a rota `GET /suppliers/{supplier_id}/item-options` entra na Inventory 53 (é leitura do vínculo; mora em `routers/suppliers.py` e `services/supplier_items.py`).

**Q1. Concorrência no Salvar do Editar.** Duas pessoas com o mesmo fornecedor aberto; a segunda salva depois.
- **A (recomendada):** `expected_updated_at` obrigatório; diferente do atual → `409 SUPPLIER_CHANGED` e a tela pede para recarregar. Motivo: `vendors` é lista completa, então salvar um formulário velho **apaga** o vendedor que a outra pessoa incluiu, sem aviso.
- B: o último a salvar vence, sem token (como o `PATCH /recipes`); aceita a perda acima.
- C: token opcional (a tela manda; outros clientes não).

**Q2. Rotas por ação da Inventory 52 (vendedores e `/status`).**
- **A (recomendada):** remover as quatro rotas de vendedor; `/status` segue a Q3. Menos código e testes, uma regra de principal só.
- B: manter todas, além da rota única (duas portas para a mesma escrita, mais testes).
- C: manter só as de vendedor para uso futuro (nenhuma tela as usa).

**Q3. Menu ⋮ da linha na Lista (frame 01).** O frame mostra o menu, mas não as ações.
- **A (recomendada):** só "Editar fornecedor" (a linha também abre o Editar); inativar fica no Editar, com a confirmação já listada como estado sem frame. Remove o `PATCH /status`.
- B: "Editar" e "Inativar"/"Reativar" com confirmação; mantém o `PATCH /status` só para o menu.
- C: sem menu; a linha inteira abre o Editar.

**Q4. Busca de insumo para vincular (com "Já vinculado").**
- **A (recomendada):** rota nova `GET /suppliers/{supplier_id}/item-options?search=` (lista limitada, até 20 resultados, `api-contract.md` §4.7): insumos brutos e ativos da empresa por nome ou SKU sem acento, com `is_linked` e `at_supplier_limit` (já tem 20 fornecedores). Mora nos arquivos de fornecedor; não toca o `GET /items`.
- B: a tela usa o `GET /items?kind=raw&search=` de hoje e marca "Já vinculado" só com o que conhece (página carregada e pendentes); o resto aparece como `409 SUPPLIER_ITEM_ALREADY_LINKED` no Salvar.
- C: `GET /items` ganha `supplier_id` para devolver a marca (quebra a fachada da 52 §6.7: `items.py` passaria a usar fornecedor).

### Propostas leves (ok em bloco)

1. Forma da rota única: `PATCH /suppliers/{supplier_id}` ampliado, `vendors` como lista completa e `items` como diferença (§2.2).
2. Teto de 100 operações em `items` por gravação.
3. Erro de negócio para no primeiro, com o caminho da linha em `field`.
4. Regras do vínculo avaliadas contra a situação final do fornecedor na gravação.
5. `updated_at` do fornecedor muda em toda gravação que altera algum bloco; Entrada e rotas por par não mudam (§2.4).
6. Rotas por par da 53 ficam para o detalhe do insumo e compartilham as funções com o bloco `items` (§3.3).
7. Remover `search` do `ListSupplierItemsQuery` (§3.5).
8. Textos de tela do `LINKS.md` §"Textos propostos" e a mensagem do `SUPPLIER_CHANGED`.

---

## 6. Ainda sem frame (a spec de frontend descreve o desenho mínimo)

Repete o [`LINKS.md`](./LINKS.md), com o que a rota única acrescenta (em itálico):

- **Lista:** carregando; erro com "Tentar novamente"; lista vazia com "Cadastrar fornecedor"; busca sem resultado (limpar filtros); sem permissão (cozinheiro); _conteúdo do menu ⋮ (Q3)_.
- **Cadastrar e Editar:** erros no campo (nome obrigatório, 2 a 120, `409 SUPPLIER_ALREADY_EXISTS` ativo e inativo, telefone inválido); limite de 10 vendedores (botão tracejado desabilitado); fornecedor sem vendedores; remover o principal (escolher outro antes).
- **Editar:** fornecedor inativo; sem insumos vinculados; busca de insumo aberta (resultados, "Já vinculado", limite de fornecedores do insumo); diálogo de preço ao vincular e ao editar; desvincular; alterações pendentes (barra com contagem, botões ativos); sair sem salvar; confirmar inativação; falha ao salvar; _erro de uma linha devolvido pelo Salvar (`field` com caminho: marcar o vendedor ou o insumo); `409 SUPPLIER_CHANGED` (recarregar); alterações pendentes em insumos de outra página da tabela_.
- **Tablet e celular:** `MainLayout` responsivo; a tabela da lista vira cartões no celular.
- **Fora desta rodada:** fornecedor no detalhe do insumo e na Nova movimentação (sem frame).

## 7. Divergências intencionais Figma × sistema (a spec vence)

As do [`LINKS.md`](./LINKS.md) continuam. Nenhuma nova nos frames aprovados: os dados de exemplo (preços, datas, nomes) são fictícios, e o "12 insumos" com "28" na lista para a mesma Distribuidora Alvorada é só incoerência dos dados de exemplo, não regra.
