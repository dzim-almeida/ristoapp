# Stock-Count 15 — Marco por insumo, etiquetas e peso do pote

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-01) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 28, Inventory 30 |
| Bloqueia     | Stock-Count 16, Stock-Count 19 (frontend), Stock-Count 25 |
| Referência   | [Acordo da contagem e da etiqueta](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 100, 108, 110, 111, 112, 120 e 128; [acordo da baixa](../../../docs/stock-count/archive/ACORDO-BAIXA.md) decisões 42 e 43 |

> **Revisão 5 (2026-12-07), revisão de frontend sem tela nesta spec (confirmação do usuário de 2026-12-07; [PROGRESSO §8.5](../../../docs/stock-count/archive/PROGRESSO-CONTAGEM-E-ETIQUETA.md), item 5):** esta spec é de backend (Camada "Backend") e não tem rótulo de tela, então nada no corpo muda pelo rótulo "Estoque atual". "Esperado" aparece aqui em outros sentidos, que **não** viram "Estoque atual": o campo `expected` (nome de contrato na API e no schema), o "pote esperado" da Revisão 4 (etiqueta que deveria ser lida) e o cabeçalho "Esperado" da tabela de casos da §10 (resultado esperado do teste). **Decisão 168 (acordo, Revisão 9):** o código digitado é só do admin, com guarda no backend. A rota da §4 (`POST .../items/{item_id}/labels` com `{ code }`) passa a responder 403 ao estoquista, e a spec não tem essa guarda; o caso 08 da §10 ("Ler por código e por QR") precisa de um caso de 403 para o estoquista. É mudança de permissão, não de forma da resposta. **Decisão 170:** risco aceito de o estorno da leitura não sobreviver a recarregar a página antes de validar; não altera o caso 12 (desfazer) desta spec. As demais decisões de 168 a 178 não tocam esta spec. Pendências: nenhuma frase "o saldo esperado…" aqui; "ESPERADO VENDAS" e "CONSUMO ESPERADO" não aparecem.

> **Revisão 4 (2026-12-07) — o pote não lido deixa de sair sozinho (decisão 154; [Stock-Count 31](./SPEC-31-LABELS-POTS-VALIDATION-STOCK-COUNT.md)):** o pote esperado e não lido passa a pedir a classificação do validador ("Saída sem leitura", em `unread_labels`) antes de a contagem ser validada; o pote pesado mais de 5% acima do saldo vira a pendência `pot_irregular`. A leitura e a pesagem do pote não mudam.

> **Revisão 3 (2026-12-03) — migração:** `downgrade -1` da `b5d82a6f3e17` verificado no Postgres local da sessão na nuvem, com autorização do usuário: a série desceu do `37914b890e16` (head) até o `6eefddedecbd`, uma migração por vez, subiu de novo até o head e o `alembic check` ficou limpo. Banco vazio, só para a migração; os `downgrade` que recusam com dados não foram exercitados com linhas.

> **Revisão 2 (2026-12-02) — leitura única:** (Revisão 6 do acordo, confirmada pelo usuário em 2026-12-02; R17 do design): a etiqueta é lida em `POST /stock-count/executions/{id}/labels`, sem o insumo; entra no insumo dela, que fica **contado** (`version` + 1), e a resposta traz o rótulo e o insumo (`CountLabelReadOut`). Insumo fora da contagem: `422 LABEL_ITEM_NOT_IN_COUNT` ("Esta etiqueta é de {insumo}, que não está nesta contagem."). Saem a rota por insumo, `LABEL_OF_OTHER_ITEM` e `ITEM_WITHOUT_LABELS`. Ficam por insumo a lista e o desfazer; desfazer não volta o insumo a pendente. A D1 vale agora para o insumo sem etiquetas: "Não há etiquetas" é salvar parcelas vazias. Provas por mutação: 3, todas mortas.

---

> **Revisão 1 (2026-12-01) — implementação:** (1) a diferença é uma expressão SQL só, no repositório; não há `differences.py`. (2) Lista de parcelas vazia em insumo bruto passa de `VALIDATION_ERROR` a `MEASUREMENT_INVALID`, porque o schema não conhece o tipo. (3) O peso e a unidade vão sempre juntos; faltando um, `LABEL_WEIGHT_REQUIRED`. (4) `CountLabelOut` traz também `lot_id`. (5) Testes de movimento durante a contagem passaram a mover depois da medição. Provas por mutação: 17, todas mortas. `downgrade -1` não verificado.

## 1. Objetivo

Cada insumo passa a ter o seu **marco**, do primeiro salvamento, no lugar da referência da abertura da contagem. O semi-preparado é contado pelas **etiquetas**, com o pote de lote inteiro **pesado**.

## 2. Escopo

**Dentro do escopo**
- Marco na rodada, recusa quando o livro muda no meio da medição e "medir de novo".
- Etiquetas lidas na contagem, por QR ou código, e o peso do pote.
- Diferença do resultado contra o marco (bruto e semi).

**Fora do escopo**
- Gravar, pendências, tolerância, "devolvida por": Stock-Count 16. Rotina completa: Stock-Count 25. Telas: Stock-Count 19.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/stock_count/database/model.py` | alterar | Colunas do marco em `StockCountRound`; tabela `StockCountLabel` (§6.1) |
| `backend/alembic/versions/<rev>_stock_count_add_markers_and_labels.py` | criar | A partir de `9b3e6f12c8d4` |
| `backend/src/modules/stock_count/database/repository.py` | alterar | `labels_of_rounds`, `labels_read_counts`, `get_round_label`, `clear_round`; `_difference_per_item` no lugar de `_physical_per_item` (§6.5) |
| `backend/src/modules/stock_count/services/markers.py` | criar | Tomar e conferir o marco (§6.2) |
| `backend/src/modules/stock_count/services/count_labels.py` | criar | Ler, desfazer e listar (§6.4) |
| `backend/src/modules/inventory/services/count_reads.py`, `public.py` | alterar | `get_unlotted_balances` ("Sem lote" de cada insumo) |
| `backend/src/modules/stock_count/constants.py` | alterar | Tamanhos dos textos da etiqueta |
| `backend/src/modules/stock_count/services/measurements.py`, `movement_check.py`, `review.py` | alterar | Marco no salvamento e no envio; resultado |
| `backend/src/modules/stock_count/schemas/items.py`, `routers/items.py`, `errors.py`, `README.md` | alterar | §4 e §5 |
| `backend/tests/modules/stock_count/` | criar e alterar | §10 |

Conferido no código (2026-12-01):
- `StockCountRound.reference_*` é da **abertura** da rodada (F11). `reference_balance` e `ledger_marker_start` são `NOT NULL`: ficam como histórico.
- `save_measurements` **substitui** as parcelas da rodada; a contagem de um insumo pode levar vários salvamentos.
- `_physical_per_item` soma as medições e alimenta o resultado **e** a acurácia da lista.
- `measurements` exige ao menos uma parcela; o semi só com etiquetas não tem o que medir.
- `get_count_labels` e `resolve_label` (Inventory 30) existem e não travam.

## 4. Contrato da API

| Rota | Mudança |
|------|---------|
| `PATCH /stock-count/executions/{id}/items/{item_id}` | Corpo ganha `restart: bool = false`; semi aceita `measurements: []`. `409 ITEM_MOVED_WHILE_MEASURING` |
| `POST /stock-count/executions/{id}/items/{item_id}/labels` (nova) `{ code }` ou `{ lot_id, portion_number }`, e `weight?` + `weight_unit?` | `201 CountLabelOut`. Erros: `422 LABEL_WEIGHT_REQUIRED`, `422 LABEL_WEIGHT_NOT_ALLOWED`, `422 MEASUREMENT_INVALID`, `409 LABEL_OF_OTHER_ITEM`, `409 PORTION_REPLACED`, `404 LOT_NOT_FOUND`, `404 PORTION_NOT_FOUND`, `422 ITEM_WITHOUT_LABELS` (bruto), e os de medição (`NOT_RESPONSIBLE`, `ITEM_EXCLUDED`, `ITEM_NOT_EDITABLE`, `EXECUTION_STATUS_INVALID`) |
| `DELETE .../labels/{portion_id}` (nova) | `204`. `404 LABEL_NOT_READ` |
| `GET .../labels` (nova) | `200 CountLabelOut[]` |
| `GET .../items`, `GET .../items/{item_id}` | `ItemOut` ganha `measured_at: datetime \| null` e `labels_read: int`; `expected` da contagem aberta é o saldo do marco, quando há |
| `GET .../result` e `summary` | `expected` e `difference` contra o marco |

Ler de novo a mesma etiqueta atualiza a leitura (e o peso), sem erro. A resposta da medição **cega** só lista o que foi lido; na aberta, traz também as que faltam (`read_at` nulo). Nenhuma mensagem diz saldo.

Textos: `ITEM_MOVED_WHILE_MEASURING` "O estoque deste insumo mudou durante a medição. Meça o insumo de novo."; `LABEL_WEIGHT_REQUIRED` "Pese o pote e informe o peso."; `LABEL_WEIGHT_NOT_ALLOWED` "Esta etiqueta não é pesada."; `LABEL_OF_OTHER_ITEM` "Esta etiqueta é de {insumo}."; `ITEM_WITHOUT_LABELS` "Este insumo não tem etiquetas."; `LABEL_NOT_READ` "Esta etiqueta não foi lida nesta contagem."

O frontend (Stock-Count 19) manda `restart` depois do 409 e usa as três rotas novas.

## 5. Schemas

```python
class SaveMeasurementsRequest(BaseModel):
    version: int
    measurements: list[MeasurementIn]  # 0..20; empty only for a semi-prepared item
    restart: bool = False              # a new marker: every part is measured again (decision 43)

class CountLabelRequest(BaseModel):
    code: str | None = None
    lot_id: uuid.UUID | None = None
    portion_number: int | None = None
    weight: MeasurementQuantity | None = None  # the pot of a whole lot
    weight_unit: Unit | None = None

class CountLabelOut(BaseModel):
    portion_id: uuid.UUID
    lot_id: uuid.UUID
    lot_code: str
    label: str
    label_code: str
    portioning: str               # whole | portions
    read_at: datetime | None      # None: expected and not read (open count only)
    read_by_name: str | None
    weight: Decimal | None        # display unit
    already_used: bool            # a pending item for the review (decision 112)
```

## 6. Especificação técnica

### 6.1. Models

`stock_count_rounds`: `marker_balance`, `marker_average_cost`, `marker_entry`, `marker_unlotted` (semi), `marked_at`. `CHECK marker_consistent`: saldo, marcador e hora nulos juntos.

`stock_count_labels`: `round_id` (`CASCADE`), `portion_id`, `lot_id` (FK `CASCADE`), `lot_code`, `label`, `label_code`, `portioning`, `quantity` (da etiqueta, base), `expected` (em estoque no marco), `read_at`, `read_by`, `read_by_name` (nulos juntos), `was_used` (já usada ao ler), `weight` e `pot_reference` (base; nulos juntos; só lote inteiro lido). Única `(round_id, portion_id)`.

### 6.2. `markers.py`

```python
async def ensure_marker(session, ctx, item, round_, *, restart: bool = False) -> None:
    """The first save of an item (parts or a label) records its balance, cost, ledger entry and hour,
    with the stock item locked, and, for a semi-prepared one, every label in stock (decision 108).
    A later save of parts refuses when the book changed since (ITEM_MOVED_WHILE_MEASURING)."""
```

- Trava o insumo (`lock_stock_items`), lê `get_stock_markers` e, no semi, `get_count_labels`.
- `marker_unlotted` = saldo − soma dos lotes com saldo. Grava uma linha `expected` por etiqueta.
- **Recusa** só ao salvar **parcelas**: bruto, se `entry_number` mudou; semi, se o "Sem lote" mudou (D2).
- `restart`: apaga parcelas, etiquetas e leituras da rodada e toma outro marco. Recontagem abre rodada nova, sem marco.

### 6.3. Salvar a medição

`ensure_marker` antes de validar as parcelas. Bruto exige ao menos uma parcela (`422`). O semi vira **contado** ao salvar as parcelas, mesmo vazias ("não há nada sem lote"): ler etiqueta toma o marco, mas não conclui o insumo.

### 6.4. Ler etiqueta

Responsável, em andamento, rodada aberta, insumo semi. `resolve_label`; outro insumo → `LABEL_OF_OTHER_ITEM`; `replaced` → `PORTION_REPLACED`. Porcionado: sem peso. Lote inteiro: peso obrigatório (zero vale), unidade compatível e exata; `pot_reference` = saldo do lote **neste** salvamento, com o insumo travado (D3). `used` grava `was_used`. Etiqueta fora do marco (criada ou devolvida depois) é gravada com `expected = false`.

### 6.5. Diferença (`repository._difference_per_item`, uma expressão SQL para o resultado e a acurácia)

- **Bruto:** físico − `marker_balance`.
- **Semi:** (parcelas − `marker_unlotted`) − etiquetas porcionadas `expected` não lidas − saldo no marco dos potes `expected` não lidos + Σ (peso − `pot_reference`) dos potes lidos. `was_used` não entra (é pendência).
- `expected` = `marker_balance`; `physical` = `expected` + diferença. Rodada sem marco (anterior à série) usa a referência antiga.
- A acurácia da lista usa a mesma expressão.
- **Até a validação** (Stock-Count 16), uma etiqueta lida na baixa durante a contagem ainda aparece como falta no resultado: quem confere a situação do momento é a validação (111).

### 6.6. Envio

`moved_during_count` compara com `marker_entry`; o resto do envio não muda.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | O semi se conclui no salvamento das parcelas | Sem isso, ler uma etiqueta esqueceria as outras em silêncio |
| D2 | A recusa por movimento não vale para etiquetas | A 111 já trata leitura, devolução e criação durante a contagem; recusar a cada leitura da cozinha impediria contar |
| D3 | O pote usa o saldo do lote no momento da pesagem | Um peso é uma medida só e substituída inteira; é a 108 ("medido de novo") sem apagar o resto |
| D4 | O marco trava o insumo por um instante | Saldo, marcador e etiquetas precisam ser do mesmo momento |
| D5 | `reference_*` fica como histórico | A 42 manda; e a recontagem mostra a referência antiga |

## 8. Ajustes em outras specs

- Stock-Count 04, 05 e 06 (concluídas): notas sobre marco, `restart` e resultado contra o marco.

## 9. Critérios de aceite

- [x] Uma compra entre a abertura e a medição não vira diferença.
- [x] Movimento entre dois salvamentos do mesmo insumo responde `409` sem dizer saldo; `restart` resolve.
- [x] A medição cega não revela quantas etiquetas faltam.
- [x] Migração, suíte completa e `check_harness.py` verdes.

## 10. Casos de teste (`test_count_markers_api.py` e `test_count_labels_api.py`)

| # | Caso | Esperado |
|---|------|----------|
| 01 | Compra depois de abrir e antes de medir; depois de medir | Diferença zero; `moved_during_count` só na segunda |
| 02 | Primeiro salvamento grava saldo, custo, marcador e hora; o segundo não muda | Marco igual |
| 03 | Compra entre dois salvamentos | `409 ITEM_MOVED_WHILE_MEASURING`, nada gravado, sem saldo na resposta |
| 04 | O mesmo com `restart` | 200; marco novo; parcelas novas |
| 05 | Recontagem | Rodada sem marco; o salvamento grava outro |
| 06 | Semi: `measurements: []`; bruto: `[]` | 200 e contado; `422` |
| 07 | Semi: leitura na cozinha entre dois salvamentos | Sem recusa; "Sem lote" mudado (contagem avulsa) recusa |
| 08 | Ler por código e por QR; de novo | 201; uma linha |
| 09 | Pote sem peso; porção com peso; peso em unidade errada; 0,5 g; peso zero | Erros; zero aceito |
| 10 | Etiqueta de outro insumo; trocada; desconhecida; insumo bruto | Erros de §4 |
| 11 | Etiqueta usada | `already_used` |
| 12 | Desfazer a leitura; desfazer a não lida | 204; `LABEL_NOT_READ` |
| 13 | Cega e aberta: lista de etiquetas | Só as lidas; todas |
| 14 | Resultado: 10 porções, uma não lida e um pote 0,5 kg a menos | Diferença −1,0 kg; `expected` do marco |
| 15 | Etiqueta criada depois do marco e lida; não lida | Diferença zero nos dois |
| 16 | Semi sem lote por quantidade | Diferença contra `marker_unlotted` |
| 17 | Estoquista que não é o responsável; contagem enviada; insumo excluído; cozinheiro | Erros de acesso e de estado |
| 18 | Contagem de outra empresa; etiqueta de outra empresa | `404` |
| 19 | Dois primeiros salvamentos simultâneos (insumos diferentes da mesma contagem e o mesmo insumo) | Um marco por insumo; o segundo do mesmo insumo recebe `ITEM_VERSION_CONFLICT` |
| 20 | Acurácia da lista e do resumo com bruto e semi | Iguais |
