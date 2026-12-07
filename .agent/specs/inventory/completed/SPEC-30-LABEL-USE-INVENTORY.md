# Inventory 30 — Leitura da etiqueta, devolução e sobra

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-01) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 28 |
| Bloqueia     | Inventory 31, Inventory 33, Stock-Count 15, Operational 09, Inventory 32 e Production 21 (frontend) |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 83, 94 a 97, 99, 100, 120, 121, 123 a 125, 139 e 141; fatos F25, F29 e F30; conferida contra a Revisão 8 do acordo (D5, 2026-12-06; Revisão 5) |

> **Revisão 6 (2026-12-06) — leitura sem quantidade, sem devolução e sem sobra:** o admin estorna a leitura ([Inventory 38](./SPEC-38-LABEL-READING-TOTAL-INVENTORY.md); decisões 151 e 152). `quantity`, `corrects_use_id`, `return_label`, `label_leftover` e o prazo de devolução saem; a leitura do pote baixa o saldo inteiro; só admin e estoquista leem pelo app (159).

> **Revisão 5 (2026-12-06) — estorno da leitura na validação da contagem ([Revisão 8 do acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md#revisão-8--conferência-validação-e-estorno-da-leitura-2026-12-06), D5): sem impacto nesta spec.** Revisão formal, só de documento. Conferido: (1) a devolução (`return_label`, §6.4) e a sobra etiquetada (`label_leftover`, §6.5) saem pela decisão 151, na [Inventory 38](./SPEC-38-LABEL-READING-TOTAL-INVENTORY.md) (backlog), que já prevê a nota dela aqui; a D5 não as traz de volta nem muda o custo delas. (2) O estorno da leitura é uma linha `reversal` pelo valor da leitura original (`reverse_label_use`, Inventory 38 §6.3 e D3), não um `label_return` pelo custo médio do momento (123): a D5 muda **quando** ele é gravado (na validação da contagem, com a senha conferida ali), não **o que** ele grava. (3) A sobra da contagem continua pelo custo médio do momento (decisão 87), em `post_stock_count` (Inventory 28), fora desta spec. O efeito da D5 no código fica na Inventory 38 e na [Stock-Count 31](../../stock-count/completed/SPEC-31-LABELS-POTS-VALIDATION-STOCK-COUNT.md) (Revisão 1).

> **Revisão 4 (2026-12-04) — R7 do design (código digitado):** a R7 ("código digitado = código do lote + número da porção", frame A04) já estava cumprida desde a implementação, sem mudança de código: `label_code` é `"{lot.code}-{number}"` (§6) e o `by-code` aceita esse código sem diferenciar maiúsculas e minúsculas, com espaços nas pontas, e o código do lote sozinho só no lote inteiro. Coberto pelos casos 25, 26 e 32 (`test_by_code_and_by_qr`, `test_codes_of_lots`, `test_the_code_on_the_print` em `test_label_lookup_api.py`; 13 testes do arquivo passando em 2026-12-04, Postgres local). As R1 a R3 (PIN no fim e lote do aparelho) ficaram com a Operational 09 e estão na nota de 2026-12-02 acima. Com isto, a revisão da Inventory 30 pedida no progresso da série fica fechada.

> **Revisão 3 (2026-12-03) — migração:** `downgrade -1` da `9b3e6f12c8d4` verificado no Postgres local da sessão na nuvem, com autorização do usuário: a série desceu do `37914b890e16` (head) até o `6eefddedecbd`, uma migração por vez, subiu de novo até o head e o `alembic check` ficou limpo. Banco vazio, só para a migração; os `downgrade` que recusam com dados não foram exercitados com linhas.

> **Revisão 2 (2026-12-01) — suíte e provas por mutação:** suíte completa no commit `8c1dfc2`, no próprio checkout: 2.501 testes passaram, nenhum falhou (o marcado na conclusão vinha de duas rodadas parciais). Provas por mutação feitas em `label_uses.py`: 18 mutações, 16 mortas (conferência das etiquetas, validade, quantidade, situação, contada, prazo, senha, papel, sobra, origem corrigida, aviso e travas). As 2 que sobreviveram são guardas redundantes: a recusa por "não é a última leitura" já sai pela contagem ou pela validade, e a da sobra repetida, pela situação da etiqueta.

> **Revisão 1 (2026-12-01) — implementação:** (1) `422 LABEL_QUANTITY_INVALID` para quantidade que não é inteira em g ou ml. (2) `origin_corrected` também em `LotOut` e `LotInfo`. (3) `check_portioned_lot` recebe só o lote e as etiquetas. (4) Erros recebem textos, não o model. (5) As datas das leituras usam `clock_timestamp()`, para não empatar na mesma transação. (6) Os casos 21 a 24 ficaram em `test_label_return_api.py` e os 33 a 36 em `test_label_lookup_api.py`. Provas por mutação **não feitas** nesta spec. `downgrade -1` não verificado.

> **Nota (2026-12-02) — Operational 09:** `return_label` e `label_leftover` ganham `commit` (padrão `True`); o lote do aparelho passa `False` e grava tudo de uma vez. O `public.py` exporta também `MovementQuantity`, `PortionNumber` e `LotPortionOut`.

---

## 1. Objetivo

O semi-preparado sai na **leitura da etiqueta** e volta pela **devolução** ou pela **sobra etiquetada**, no app. O mesmo núcleo serve à OP (Production 20) e ao aparelho (Operational 09).

## 2. Escopo

**Dentro do escopo**
- Tabelas da leitura e da devolução; rotas de ler, consultar, devolver, etiquetar sobra e listar as leituras do lote.
- Conferência "em lote porcionado, saldo = soma das etiquetas em estoque" nas gravações da etiqueta e da contagem (121).
- Contrato para a OP, a Contagem e o aparelho.

**Fora do escopo**
- Rota da leitura na OP e marca "origem não informada": Production 20. Rotas do aparelho: Operational 09.
- Fim da separação e o contrato da OP: Inventory 31. Até lá as duas coisas convivem.
- Leituras sem quantidade para o cozinheiro nas rotas de lote que já existem, e "Minhas movimentações": Inventory 33.
- Tela e impressão do código da etiqueta: Inventory 32 e Production 21.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/inventory/database/model.py` | alterar | `StockLabelUse`, `StockLabelReturn`, `StockLot.origin_corrected` (§6.1) |
| `backend/alembic/versions/<rev>_inventory_create_label_uses.py` | criar | A partir da migração da Inventory 28 |
| `backend/src/modules/inventory/database/repository.py` | alterar | Consultas das leituras (§6.2) |
| `backend/src/modules/inventory/services/label_uses.py` | criar | §6.3 a §6.7 |
| `backend/src/modules/inventory/services/lots.py` | alterar | `check_portioned_lot` (§6.8) |
| `backend/src/modules/inventory/services/count_ledger.py` | alterar | Chama `check_portioned_lot` |
| `backend/src/modules/inventory/schemas/label_uses.py` | criar | §5 |
| `backend/src/modules/inventory/schemas/labels.py`, `services/labels.py` | alterar | `label_code` em `LabelOut` |
| `backend/src/modules/inventory/routers/label_uses.py`, `backend/src/main.py` | criar, alterar | Rotas (§4) |
| `backend/src/modules/inventory/errors.py`, `constants.py` | alterar | §4.2 |
| `backend/src/modules/inventory/public.py`, `README.md`, `backend/tests/test_architecture.py` | alterar | §6.9 |
| `backend/tests/modules/inventory/` | criar | `test_label_use_api.py`, `test_label_return_api.py`, `test_label_leftover_api.py`, `test_label_lookup_api.py`, `test_label_use_public.py`, `test_label_use_concurrency.py` |

Conferido no código (2026-12-01):
- O QR traz `/l/{lot_id}?p={número da porção}` (`labels.ts`); a etiqueta impressa **não tem código próprio**, só "Lote OP-..." e "Porção 2 de 4". O código digitado da 110 precisa ser definido (D2).
- `register_label_prints` já trava insumo, lote e etiquetas, nessa ordem, e já passa a sobra de `label_pending` a `stored`.
- `lots.portion_labels` dá o texto da etiqueta; `write_parts` recusa lote negativo.
- A leitura não usa `allocate`: a linha vai inteira ao lote da etiqueta, como `register_expired_loss` (F26).

## 4. Contrato da API

### 4.1. Rotas (`/api/v1/inventory`, todos os papéis, salvo indicação)

| Rota | Sucesso | Erros |
|------|---------|-------|
| `POST /label-uses` `{ lot_id, portion_number, quantity?, corrects_use_id? }` | `201 LabelUseOut` | `404 LOT_NOT_FOUND`, `404 PORTION_NOT_FOUND`, `409 LABEL_ALREADY_USED`, `409 PORTION_REPLACED`, `409 PORTION_LABEL_PENDING`, `409 LABEL_LOT_EXPIRED`, `422 LABEL_QUANTITY_REQUIRED`, `422 LABEL_QUANTITY_NOT_ALLOWED`, `409 LABEL_QUANTITY_EXCEEDS_LOT`, `422 LABEL_CORRECTION_INVALID` |
| `GET /labels/by-code?code=` ou `?lot_id=&portion_number=` | `200 LabelInfoOut` | `404 LOT_NOT_FOUND`, `404 PORTION_NOT_FOUND`, `422` sem um dos dois jeitos |
| `GET /lots/{lot_id}/label-uses` (paginada, mais nova primeiro) | `200 LabelUseOut[]` | `404 LOT_NOT_FOUND` |
| `POST /label-uses/{use_id}/return` `{ quantity?, password?, justification? }` | `201 LabelReturnOut` | `404 LABEL_USE_NOT_FOUND`, `409 LABEL_LOT_EXPIRED`, `409 LABEL_RETURN_EXPIRED`, `409 LABEL_RETURN_COUNTED`, `409 LABEL_RETURN_NOT_ALLOWED`, `409 LABEL_RETURN_EXCEEDS_USE`, `422 LABEL_QUANTITY_REQUIRED`, `422 LABEL_QUANTITY_NOT_ALLOWED`, `422 INVALID_PASSWORD` |
| `POST /label-uses/{use_id}/leftover` `{ quantity }` | `201 LabelLeftoverOut` | `404 LABEL_USE_NOT_FOUND`, `409 LABEL_LOT_EXPIRED`, `422 LABEL_LEFTOVER_INVALID` |

Abrir uma etiqueta por `GET` nunca baixa (141).

### 4.2. Textos dos erros novos

| Código | Mensagem |
|--------|----------|
| `LABEL_ALREADY_USED` | "{etiqueta} já foi lida por {nome}." Com `details` `use_id`, `used_by` e `used_at`; sem leitura ligada (descarte ou contagem): "Esta etiqueta já saiu do estoque." |
| `LABEL_LOT_EXPIRED` | "Lote vencido: descarte o lote." |
| `LABEL_QUANTITY_REQUIRED` | "Informe a quantidade." (`quantity`) |
| `LABEL_QUANTITY_NOT_ALLOWED` | "Esta etiqueta sai inteira." (`quantity`) |
| `LABEL_QUANTITY_EXCEEDS_LOT` | "O lote não tem essa quantidade." (`quantity`; nunca diz o saldo, 122) |
| `LABEL_CORRECTION_INVALID` | "Esta leitura não pode ser corrigida." (`corrects_use_id`) |
| `LABEL_USE_NOT_FOUND` | "Leitura não encontrada." |
| `LABEL_RETURN_EXPIRED` | "Passou do prazo de 12 horas: só o administrador devolve, com senha e justificativa." |
| `LABEL_RETURN_COUNTED` | "Este insumo já foi contado depois da leitura: vale a contagem." |
| `LABEL_RETURN_NOT_ALLOWED` | "Esta leitura não pode ser devolvida." |
| `LABEL_RETURN_EXCEEDS_USE` | "A quantidade passa do que resta desta leitura." (`quantity`) |
| `LABEL_LEFTOVER_INVALID` | "Não dá para etiquetar esta sobra." (`quantity`) |

`PORTION_REPLACED` e `PORTION_LABEL_PENDING` já existem; a segunda passa a dizer "Imprima a etiqueta antes de usar."

## 5. Schemas (quantidades na unidade de exibição; nenhum traz saldo nem R$)

```python
class LabelUseRequest(BaseModel):  # extra="forbid"
    lot_id: uuid.UUID
    portion_number: PortionNumber
    quantity: MovementQuantity | None = None   # whole lot only
    corrects_use_id: uuid.UUID | None = None   # "Ler a etiqueta certa" (decision 125)

class LabelReturnRequest(BaseModel):
    quantity: MovementQuantity | None = None   # whole lot only
    password: str | None = None                # admin after 12 h (decision 139)
    justification: Justification | None = None  # 10 to 500 characters

class LabelReturnEntryOut(BaseModel):
    kind: Literal["return", "leftover"]
    quantity: Decimal
    actor_name: str
    justification: str | None
    created_at: datetime

class LabelUseOut(BaseModel):
    id: uuid.UUID
    lot: LotRefOut
    portion_number: int
    portion_label: str
    unit: Unit
    quantity: Decimal
    returned_quantity: Decimal
    remaining_quantity: Decimal
    actor_name: str
    used_at: datetime
    reference: MovementReferenceOut | None   # the order it was read in
    returns: list[LabelReturnEntryOut]       # oldest first
    can_return: bool                         # for this role, now
    needs_password: bool                     # admin, past the 12 hours
    return_refusal: str | None               # error code when can_return is false
    can_label_leftover: bool

class LabelInfoOut(BaseModel):
    lot: LotRefOut
    lot_status: LotStatus
    item: LotItemOut
    portioning: PortioningKind
    portion_number: int
    portion_label: str
    label_code: str
    status: PortionStatus
    quantity: Decimal | None       # of the label; null on a whole lot (decision 122)
    needs_quantity: bool           # whole lot
    can_use: bool
    use_refusal: str | None        # error code
    uses: list[LabelUseOut]        # with something left to return, newest first, up to 20

class LabelReturnOut(BaseModel):
    use: LabelUseOut
    corrected_lot: LotRefOut | None  # the lot of the completed order, now "origem corrigida"

class LabelLeftoverOut(BaseModel):
    use: LabelUseOut
    portion: LotPortionOut           # the new label, "label_pending"
```

`LabelOut` (impressão) ganha `label_code`.

## 6. Especificação técnica

### 6.1. Models

`stock_label_uses` (uma por leitura): `item_id`, `lot_id`, `portion_id`, `movement_id` (única), `quantity` (> 0, base), `actor_name`, `device_id`, `reference_id` e `reference_code` (nulos juntos), `corrects_use_id` (FK própria, `SET NULL`), `expiry_alert` (bool), `alert_seen_at`, `alert_seen_by_name` (nulos juntos, só com `expiry_alert`), `created_at`, `TenantMixin` e `AuditMixin`. FKs do insumo, lote, etiqueta e linha com `CASCADE`. Índices: `(lot_id, created_at)`, `(portion_id, created_at)`, `(company_id, created_at)`, `(company_id, reference_id)` parcial e `(company_id)` parcial onde `expiry_alert AND alert_seen_at IS NULL`.

`stock_label_returns`: `use_id` (`CASCADE`), `movement_id` (única), `kind` (`return` · `leftover`), `quantity` (> 0), `leftover_portion_id` (preenchida só em `leftover`), `justification`, `actor_name`, `device_id`, `created_at`. Única parcial em `use_id` onde `kind = 'leftover'`.

`stock_lots.origin_corrected`: bool, `server_default false`.

### 6.2. Repository

`get_label_use(for_update)`, `last_use_of_portion`, `label_uses_of_lot` (paginada), `open_uses_of_portion` (restante > 0), `returns_of_uses`, `uses_of_references`, `lot_of_reference`, `last_returns_of_portions` e `labels_of_items` (§6.9). Todas por `company_id`, sem consulta por linha.

### 6.3. Ler (`use_label`)

```python
async def use_label(
    session, ctx: SecurityContext, payload: LabelUseRequest,
    *, reference: StockReference | None = None, device_id: uuid.UUID | None = None,
) -> LabelUseOut:
    """One reading, one write-off (count decisions 83, 94, 97 and 120). Never commits."""
```

1. Trava insumo, lote e etiquetas. `404` fora da empresa.
2. Etiqueta `used` → `LABEL_ALREADY_USED`; `replaced` → `PORTION_REPLACED`; `label_pending` → `PORTION_LABEL_PENDING`; `separated` (até a Inventory 31) → `PORTION_ALREADY_SEPARATED`. Lote vencido → `LABEL_LOT_EXPIRED`; no lote inteiro, saldo zero → `LABEL_ALREADY_USED`.
3. Porcionado: sem `quantity`, sai a quantidade da etiqueta. Lote inteiro: `quantity` obrigatória, até o saldo menos o separado.
4. Linha: `label_use`, ou `production_use` com a referência da OP; negativa; custo médio do momento; alocação no lote, com `portion_id` no porcionado.
5. Porcionado: etiqueta `used`. Lote inteiro: segue `stored` até o saldo zerar, e aí `used`.
6. `corrects_use_id`: a leitura corrigida precisa ser da empresa, do mesmo insumo, ter referência de OP e ter devolução. Se a etiqueta nova vence antes do lote da OP, `expiry_alert = true` (125, 140).
7. `check_portioned_lot`; grava a leitura; log `inventory_label_used`, sem quantidades.

`register_label_use` chama `use_label` sem referência e faz o `commit`.

### 6.4. Devolver (`return_label`)

Trava como a §6.3, com a leitura `FOR UPDATE`. Ordem das recusas:
1. Lote vencido → `LABEL_LOT_EXPIRED`.
2. Leitura com sobra etiquetada, nada a devolver, ou (porcionado) etiqueta que não está `used` ou não é a última leitura dela → `LABEL_RETURN_NOT_ALLOWED`.
3. `use.created_at < item.last_counted_at` → `LABEL_RETURN_COUNTED`.
4. Mais de 12 h (`LABEL_RETURN_HOURS`): não admin, ou admin sem senha **e** justificativa → `LABEL_RETURN_EXPIRED`; senha errada → `INVALID_PASSWORD`, conferida **antes** das travas (Argon2). Dentro do prazo, senha e justificativa não são pedidas; a justificativa enviada é guardada.
5. Lote inteiro: `quantity` obrigatória, até o que resta da leitura; porcionado: sem `quantity`, devolve tudo.

Grava `label_return` (positiva, custo médio do momento, com a referência da leitura), a devolução e o estado: porcionado volta a `stored`; lote inteiro com etiqueta `used` volta a `stored`. Leitura de OP **concluída** (existe lote com aquela referência) marca `origin_corrected` nele e o devolve em `corrected_lot`; custo e validade dele não mudam.

### 6.5. Sobra (`label_leftover`)

Só lote porcionado, uma vez por leitura, sem devolução, `0 < quantity <` quantidade da leitura, exata na base. Cria a etiqueta `leftover` (`label_pending`, próximo número, `parent_id` da lida), grava `label_return` com `kind = leftover` e deixa a etiqueta lida `replaced` (para não voltar inteira, nem pela contagem). Lote vencido → `LABEL_LOT_EXPIRED`; o resto → `LABEL_LEFTOVER_INVALID`.

### 6.6. Consultar (`get_label`, `list_lot_uses`)

`label_code` = `"{lot.code}-{number}"`. `by-code` aceita o código da etiqueta ou, no lote inteiro, só o código do lote; maiúsculas e minúsculas tanto faz. Código do lote porcionado sem número → `PORTION_NOT_FOUND`.

### 6.7. Alertas de validade (140)

`list_expiry_alerts(session, ctx)` e `acknowledge_expiry_alert(session, ctx, use_id)` (sem `commit`), para a Production 20.

### 6.8. `lots.check_portioned_lot`

```python
async def check_portioned_lot(session, ctx, lot: StockLot, portions: list[StockLotPortion]) -> None:
    """Count decision 121: the balance of a portioned lot is the sum of its labels in stock (stored,
    label pending or, until Inventory 31, separated). A mismatch raises InventoryContractError."""
```

Chamada na leitura, na devolução, na sobra, em `post_stock_count` e em `reverse_stock_count`. Os fluxos antigos (Saída e Perda manuais, separação) deixam de existir nas Inventory 29 e 31.

### 6.9. `public.py`

- Produção: `LabelUseRequest`, `LabelUseOut`, `use_label`, `LabelUseInfo` e `get_reference_label_uses` (leituras e restante por OP), `ExpiryAlert`, `list_expiry_alerts`, `acknowledge_expiry_alert`.
- Aparelho: `register_label_use`, `return_label`, `label_leftover`, `get_label`, `list_lot_uses` e os schemas.
- Contagem: `CountLabel` e `get_count_labels(session, ctx, item_ids)` (etiquetas em estoque e usadas por insumo, com o último "devolvida por"), `resolve_label(session, ctx, *, lot_id=None, portion_number=None, code=None)`.

`CountLabel`: `portion_id`, `lot_id`, `lot_code`, `item_id`, `number`, `label`, `kind`, `status`, `quantity` (base), `portioning`, `lot_balance`, `expires_at`, `returned_by_name` (só se o último fato da etiqueta é uma devolução).

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Duas tabelas, além da linha do livro | O livro não sabe a etiqueta nem liga devolução à leitura; "ficam as duas no histórico" |
| D2 | Código digitável `OP-2026-084-3` | Já está na etiqueta impressa (lote e número da porção); sem coluna nem migração de dados. "Restante" e sobra passam a imprimir o código (Production 21) |
| D3 | A etiqueta da sobra deixa a lida `replaced` | Impede devolver ou achar a inteira depois da sobra |
| D4 | Devolução guarda a referência da OP na linha | O consumo líquido da OP sai do livro |
| D5 | Aceita leitura de insumo inativo | Há estoque físico; recusar esconderia a saída |
| D6 | Sobra sem prazo | O acordo só limita vencimento, quantidade e uma vez por leitura |
| D7 | Leitura corrigida exige devolução antes | É a ordem do diálogo da 125: devolve, depois "Ler a etiqueta certa" |

## 8. Ajustes em outras specs

- `rules/backend-architecture.md` §4: contrato da leitura.
- Inventory 19 (concluída): nota sobre `label_code` e o texto de `PORTION_LABEL_PENDING`.

## 9. Critérios de aceite

- [x] C13, C17, C21 e C23 conferem em quantidade e valor.
- [x] Nenhuma resposta destas rotas traz saldo, custo ou R$; nenhuma mensagem diz o saldo.
- [x] Duas leituras simultâneas da mesma etiqueta baixam uma vez.
- [x] Em lote porcionado, saldo = soma das etiquetas em estoque depois de cada ação.
- [x] Migração, `test_architecture`, suíte completa e `check_harness.py` verdes.

## 10. Casos de teste

**`test_label_use_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 01 | Porção, "Restante" e sobra impressa | 201; `label_use` da quantidade; etiqueta `used`; saldo e lote caem |
| 02 | Lote inteiro: 2 kg, depois o resto | Etiqueta segue `stored`, depois `used` |
| 03 | Lote inteiro sem quantidade; acima do saldo; porção com quantidade | `LABEL_QUANTITY_REQUIRED`; `LABEL_QUANTITY_EXCEEDS_LOT` sem dizer o saldo; `LABEL_QUANTITY_NOT_ALLOWED` |
| 04 | Etiqueta usada, trocada, sem impressão, de lote vencido | Cada código; a usada traz `use_id`, quem e quando |
| 05 | Usada pelo descarte | `LABEL_ALREADY_USED` sem `use_id` |
| 06 | Cozinheiro, estoquista e admin | 201; sem login, 401 |
| 07 | Lote de outra empresa; porção que não existe | `404` |
| 08 | Linha com custo médio do momento, `effective_at` agora e alocação com `portion_id` | Conferido no banco |
| 09 | Lote porcionado cujo saldo difere das etiquetas | Nada gravado (`InventoryContractError`) |

**`test_label_return_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 10 | Devolver porção por outro cozinheiro | `label_return`; `stored`; os dois nomes no histórico; pode ler de novo |
| 11 | **C21:** lote inteiro lê 2 kg e devolve 1 kg | Saldo e valor do 1 kg restante (R$ 12,80) |
| 12 | Devolver mais que o resto; duas devoluções que somam o total | `LABEL_RETURN_EXCEEDS_USE`; a segunda fecha |
| 13 | Depois de 12 h: cozinheiro; admin sem senha; senha errada; senha e justificativa | `LABEL_RETURN_EXPIRED` ×2; `INVALID_PASSWORD`; 201 |
| 14 | Lote vencido; leitura com sobra; já devolvida; leitura antiga de etiqueta lida de novo | `LABEL_LOT_EXPIRED`; `LABEL_RETURN_NOT_ALLOWED` ×3 |
| 15 | Leitura anterior a `last_counted_at` | `LABEL_RETURN_COUNTED`, inclusive para o admin |
| 16 | **C23:** devolver depois de o custo médio mudar e haver outra leitura | Entra pelo custo do momento; valor do livro = saldo × média |
| 17 | Leitura de OP concluída | `corrected_lot`, `origin_corrected`, custo e validade iguais |
| 18 | Ler a certa com `corrects_use_id`, vencendo antes e depois do lote da OP | Alerta só no primeiro |
| 19 | `corrects_use_id` sem OP, sem devolução, de outro insumo e de outra empresa | `LABEL_CORRECTION_INVALID` |
| 20 | Leitura de outra empresa | `404 LABEL_USE_NOT_FOUND` |

**`test_label_leftover_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 21 | **C13:** porção de 1 kg com sobra de 0,4 kg | Etiqueta nova `label_pending`, mesma validade; líquido R$ 7,68 |
| 22 | Sobra igual à etiqueta; duas vezes; lote inteiro; leitura devolvida; 0,5 g | `LABEL_LEFTOVER_INVALID` |
| 23 | Lote vencido | `LABEL_LOT_EXPIRED` |
| 24 | **C17:** 10 porções de 0,5 kg: lê 2, devolve 1, sobra de 0,2 kg, falta 1 na contagem | Saldo 4,2 kg = etiquetas 4,2 kg |

**`test_label_lookup_api.py`**

| # | Caso | Esperado |
|---|------|----------|
| 25 | `OP-2026-084-3`, minúsculo, e por lote e número | Mesma etiqueta |
| 26 | Código do lote inteiro; do lote porcionado; desconhecido | Etiqueta; `PORTION_NOT_FOUND`; `LOT_NOT_FOUND` |
| 27 | Etiqueta usada | `uses` com quem e quando; `can_use` falso com o código |
| 28 | Lote inteiro | `quantity` nula, `needs_quantity`; nenhuma chave de saldo no JSON |
| 29 | `can_return` para cozinheiro e admin, antes e depois de 12 h | `needs_password` só no admin depois |
| 30 | Consulta não grava | Livro igual |
| 31 | Lista das leituras do lote, com devoluções | Paginada, mais nova primeiro, uma consulta por tipo |
| 32 | `label_code` na impressão | `OP-...-n` |

**`test_label_use_public.py` e `test_label_use_concurrency.py`**

| # | Caso | Esperado |
|---|------|----------|
| 33 | `use_label` com referência | `production_use`, origem e código da OP, sem `commit` |
| 34 | `get_reference_label_uses` com leitura devolvida | Restante líquido; só da empresa |
| 35 | `get_count_labels` e `resolve_label` | Estados, saldo do lote e "devolvida por" só na última ação |
| 36 | Alertas: lista, marcar como visto, outra empresa | Some da lista; `404` |
| 37 | Duas leituras simultâneas da mesma porção | Uma 201, uma `LABEL_ALREADY_USED` |
| 38 | Duas leituras simultâneas do mesmo pote acima do saldo | Nunca negativo |
| 39 | Devolver e ler de novo ao mesmo tempo | Sem baixa dupla |
| 40 | Contagem que falta a etiqueta e leitura ao mesmo tempo | A etiqueta sai uma vez |
