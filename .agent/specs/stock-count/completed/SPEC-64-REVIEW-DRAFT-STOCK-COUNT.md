# Stock-Count 64 — Rascunho das decisões da conferência (backend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31); `downgrade` não verificado |
| Camada       | Backend (FastAPI) com migração |
| Dependências | [Stock-Count 63](./SPEC-63-POT-DISCARD-STOCK-COUNT.md) |
| Bloqueia     | [Stock-Count 65](./SPEC-65-FRONT-REVIEW-DRAFT-STOCK-COUNT.md) |
| Referência   | [Acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisão 206; reabre a "opção B" recusada na [Stock-Count 16](./SPEC-16-VALIDATE-AND-WRITE-OFF-STOCK-COUNT.md), Revisão 12 |

## 1. Objetivo

As pendências resolvidas sobrevivem a recarregar a tela ou trocar de aparelho.

## 2. Escopo

**Dentro:** tabela `stock_count_review_drafts`, GET e PUT do rascunho, limpeza na validação, no cancelamento, na recontagem e na exclusão. **Fora:** o rascunho não é decisão gravada: `POST /validate` não muda e recalcula tudo. Nunca há senha nem PIN.

## 4. Contrato da API

`GET` e `PUT /api/v1/stock-count/executions/{id}/review-draft`. Só `admin`, só em `awaiting_validation`, sempre pela empresa do token.

Resposta (`SuccessResponse`): `{version, draft, updated_at, updated_by_name}`. Sem rascunho: `version` 0, `draft` vazio, os dois últimos nulos.

Corpo do PUT: `{version, draft}`, com `draft`:

```json
{
  "surpluses": [{"item_id": "…", "kind": "entry", "reason": "…"}],
  "labels": [{"portion_id": "…", "kind": "discard", "cause": "…", "reason": "…"}],
  "pots": [{"portion_id": "…", "reason": "…", "reissue_label": true}],
  "recounts": ["<count item id>"]
}
```

`surpluses.kind`: `entry` (com motivo) ou `kept` (sem). `labels.kind`: `justify` e `reversal` (motivo), `discard` (causa e motivo), `unread` (nada). Motivo de 10 a 500 caracteres. Campo extra é recusado (422). Ids não se repetem em cada lista.

| Erro | Quando |
|------|--------|
| 403 `FORBIDDEN` | não é admin |
| 404 `EXECUTION_NOT_FOUND` | contagem de outra empresa ou inexistente |
| 409 `EXECUTION_STATUS_INVALID` | fora de `awaiting_validation` |
| 409 `REVIEW_DRAFT_VERSION_CONFLICT` | `version` diferente da gravada |
| 422 `VALIDATION_ERROR` | corpo inválido |

## 6. Especificação técnica

- Model `StockCountReviewDraft`: `TenantMixin`, `TimestampMixin`, `execution_id` único (FK `CASCADE`), `version` (CHECK ≥ 1), `body` JSONB, `updated_by` (FK `users`), `updated_by_name`.
- O PUT trava a execução (`for update`): duas primeiras gravações não correm, e validar ou cancelar não se cruzam com ele.
- O rascunho é apagado na validação e no cancelamento. A recontagem tira as decisões dos itens (sobra, marca, etiquetas e potes de qualquer rodada deles) e soma 1 na versão, para uma tela antiga não trazê-las de volta. A exclusão tira as decisões do item sem mudar a versão (a própria tela que exclui continua salvando).
- Ids que não são da contagem não são recusados: o rascunho não grava nada no estoque e o `validate` continua conferindo cada um.

## 9. Critérios de aceite

- [x] GET e PUT por empresa, só admin, só em conferência.
- [x] Versão errada dá 409 e não grava.
- [x] Senha ou PIN no corpo é recusado.
- [x] Validar e cancelar apagam; recontar e excluir tiram só o item.
- [x] Migração gerada e aplicada no banco local; `alembic check` sem diferenças.

A migração é a `95598b92b5a7`, sobre `d953578246e2`. O `downgrade` não foi executado (sem autorização). A `feat/sales-cmv` (PR 63) traz migrações próprias; as duas heads foram unidas na revisão vazia `a254a9f3626b`.

## 10. Casos de teste

`test_review_draft_api.py`.
