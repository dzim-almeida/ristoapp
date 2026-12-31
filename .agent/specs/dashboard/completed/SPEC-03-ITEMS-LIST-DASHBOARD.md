# Dashboard 03 — Lista de insumos (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Backend (FastAPI), sem migração |
| Dependências | [Dashboard 02](./SPEC-02-CMV-DASHBOARD.md) |
| Bloqueia     | — |
| Referência   | [Especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.1 e §4.7; Figma telas 11 e 14 (grupo aberto) |

> **Revisão 1 (2026-12-31, revisão de código):** a lista não lê mais as vendas, que não usa (`get_cmv_reading` com `with_sales=False`). A resposta é a mesma.

---

## 1. Objetivo

Mostrar os insumos por trás dos grupos: os 5 maiores ao abrir um grupo no Painel e a lista inteira na página "Ver todos", com busca, filtro por grupo e ordenação.

## 2. Escopo

**Dentro do escopo:** `GET /dashboard/items`.
**Fora do escopo:** a lista "Por grupo", que já vem inteira em `GET /cmv` (`groups.rows`).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/dashboard/router.py` | alterar | A rota |
| `backend/src/modules/dashboard/schemas/items.py` | criar | §5 |
| `backend/src/modules/dashboard/services/items.py` | criar | Filtra, ordena e pagina as linhas por insumo de `groups.py` |
| `backend/src/modules/dashboard/services/numbers.py` | alterar | `page_of(rows, query)` |
| `backend/tests/modules/dashboard/test_dashboard_items_api.py` | criar | §10 |

## 4. Contrato da API

`GET /dashboard/items` → `200 PaginatedResponse[ItemRowOut]`.

| Parâmetro | Valores |
|-----------|---------|
| Período | Dashboard 01 §4.2 |
| `search` | Parte do nome, sem diferença de acento nem de maiúscula; até 120 caracteres |
| `group_id` | Um grupo de `groups.rows` |
| `sort` | `-cmv` (padrão), `cmv`, `-closing_value`, `-purchases_value`, `name` |
| `page`, `page_size` | Padrão da API: 20 por página, até 100 |

O grupo aberto do Painel usa `group_id=…&page_size=5`; `meta.total_items` é o "Ver os 18 insumos".

Período sem ciclo completo: lista vazia. Grupo desconhecido ou de outra empresa: lista vazia, porque é um filtro.

## 5. Schemas

```python
class ItemRowOut(FlowOut):
    item: RefOut  # id and name of the stock item
    group: GroupRefOut


class ItemsQuery(PeriodQuery, PaginationParams):
    search: SearchText = None
    group_id: uuid.UUID | None = None
    sort: ItemsSort = ItemsSort.CMV_DESC
```

## 6. Especificação técnica

As linhas por insumo são as que `GET /cmv` soma por grupo: mesma função, mesmo escopo, mesmo grupo. A soma da página inteira de um grupo é a linha dele.

- `cmv_percent` é sobre o CMV do **período**, não do grupo (Figma, tela 14).
- Entram os insumos com algum valor na conta; quem tem tudo zero fica fora, como no detalhe do ciclo da Contagem.
- Busca com `normalize_name` do `inventory`. Desempate por nome e depois `id`.
- Filtra, ordena e pagina em memória: a leitura dos ciclos já traz todos os insumos, e a empresa tem centenas deles, não milhares.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A mesma rota para o grupo aberto e para a página | Menos contrato, e os números não podem divergir |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] A soma dos insumos de cada grupo é igual à linha dele em `GET /cmv`.
- [x] Casos da §10 verdes (só este arquivo; a suíte completa roda no fim do lote).

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 1 | Novembro, sem filtro | Por CMV, maior primeiro; percentual do período |
| 2 | Um grupo com `page_size=5` e 7 insumos | 5 linhas, `total_items` 7 |
| 3 | Grupo Preparos | `produced_value` e `left_value` preenchidos |
| 4 | Busca "file" com "Filé mignon" | Acha |
| 5 | Cada `sort` | Ordem certa; desempate por nome |
| 6 | Insumo com CMV negativo | No fim de `-cmv`, com o sinal |
| 7 | Segunda página | Continua, sem repetir |
| 8 | Período em aberto e mês sem ciclo | Lista vazia, `200` |
| 9 | Grupo da empresa B; papéis | Vazia; `403` |
| 10 | `sort=foo`, `page_size=101` | `422 VALIDATION_ERROR` |
