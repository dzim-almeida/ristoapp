# Inventory 61 — "Ajustar custo médio" no detalhe do insumo (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-22) |
| Camada       | Frontend (Vue) |
| Dependências | [Inventory 60](./SPEC-60-COST-ADJUSTMENT-INVENTORY.md) |
| Bloqueia     | — |
| Referência   | [Acordo da unidade e do custo](../../../docs/inventory/ACORDO-UNIDADE-E-CUSTO.md) decisões 4 a 10; sem frame no Figma: layout pelo agente, com os componentes atuais ([acordo do `inventory`](../../../docs/inventory/ACORDO.md), decisão 8) |

> **Revisão 1 (2026-12-22) — implementação:** (1) O custo atual aparece na mesma unidade do campo (`R$ 50,00 / kg`; num insumo em `g`, por `g`), para a pessoa comparar o que digita com o que está lá; o aviso depois de salvar usa o formato do resto da tela (`formatUnitCost`). (2) A prévia usa o `stock_value` do insumo como "antes" (o valor que a API calcula) e `stock × custo novo` como "depois". (3) Custo acima de R$ 99.999,9999 tem mensagem própria ("O custo pode ir até R$ 99.999,9999."), como o preço do fornecedor. (4) Testes extras: erros locais sem chamar a API e erro geral com aviso no diálogo. (5) Navegador: verificado ao fim da série (ver o `SUMMARY.md`).

> **Revisão 2 (2026-12-22) — unidade de referência (pedido do usuário):** o diálogo ganha o campo "Unidade de referência" com as unidades da mesma grandeza do insumo (kg e g, L e ml; `un` aparece fixa). Começa em kg ou L para insumo em `g` ou `ml`, como o resto da tela, e na unidade do insumo nos demais. Trocar a unidade mantém o número digitado e recalcula o custo atual, o rótulo e a prévia. O corpo leva `unit` (Inventory 60, Revisão 2) e o aviso repete o custo digitado. Em insumo em `g` ou `ml`, a comparação "O custo médio já era esse." fica com a API, porque `average_cost` chega arredondado.

---

## 1. Objetivo

No detalhe do insumo comprado, admin e estoquista abrem "Ajustar custo médio", informam o custo novo por unidade de exibição e o motivo, e veem antes de confirmar quanto o estoque passa a valer.

## 2. Escopo

**Dentro do escopo**
- Item "Ajustar custo médio" no menu "Ações" do detalhe (insumo comprado e ativo).
- Diálogo com custo novo, motivo e prévia do valor do estoque antes e depois.
- Chamada `POST /inventory/items/{id}/cost-adjustment`, cache e aviso.

**Fora do escopo**
- Histórico de movimentações (Transactions 24) e CMV (Stock-Count 43).

## 3. Arquivos afetados

Em `frontend/src/features/inventory/`:

| Arquivo | Ação | O quê |
|---------|------|-------|
| `schemas/cost-adjustment.schema.ts` | criar | Formulário (zod) e corpo da rota |
| `service.ts` | alterar | `adjustCost(itemId, body)` |
| `composables/useCostAdjustment.ts` | criar | Mutação, cache e erros por `code` |
| `components/CostAdjustmentDialog.vue` | criar | O diálogo |
| `components/ItemActionsButton.vue` | alterar | Item do menu e texto do rodapé |
| `views/ItemDetailView.vue` | alterar | Abre o diálogo e mostra o aviso |
| `constants.ts` | alterar | Textos e limites |
| `README.md` | alterar | Arquivos novos |
| `schemas/cost-adjustment.schema.test.ts`, `components/CostAdjustmentDialog.test.ts`, `views/ItemDetailView.test.ts` | criar / alterar | Casos da §10 |

## 4. Contrato da API

`POST /api/v1/inventory/items/{item_id}/cost-adjustment` com `{ "unit_cost": "40.00", "reason": "..." }` → `200` com o `ItemOut` (Inventory 60 §4). Erros tratados: `ITEM_NOT_FOUND` (a página vira "Insumo não encontrado"), `ITEM_INACTIVE` e `SEMI_PREPARED_MANAGED_BY_RECIPE` (aviso de erro e o insumo é lido de novo), `FORBIDDEN_ROLE` (como as outras ações), `VALIDATION_ERROR` (mensagem no campo).

## 5. Schemas

```ts
export const costAdjustmentFormSchema = z.object({
  unitCost: z.string().nullable(), // > 0 and <= 99999.9999: "Informe um custo maior que zero."
  reason: z.string(),              // trimmed, 3 to 200: "Informe o motivo (de 3 a 200 caracteres)."
})
export interface CostAdjustmentPayload { unit_cost: string; reason: string }
```

## 6. Especificação técnica

### 6.1. Menu

`ItemActionsButton` ganha "Ajustar custo médio" (ícone `CircleDollarSign`) no topo, só para insumo ativo; emite `request('adjust-cost')`. O botão "Ações" já não aparece para o produzido. O texto do rodapé dos insumos com movimentação passa a "Insumos com movimentações não podem ser excluídos nem trocar de unidade base.": o antigo ("só podem ser inativados") deixa de ser verdade.

### 6.2. Diálogo

`BaseDialog` (tamanho `sm`), título "Ajustar custo médio", descrição com o nome do insumo.

- **Custo médio atual:** `R$ 50,00 / kg`, ou "Sem custo" quando `average_cost` é nulo.
- **Custo médio novo por {unidade}:** `BaseDecimalInput` com 4 casas e sufixo "R$", começa vazio.
- **Motivo:** `BaseTextarea` com contador (200).
- **Prévia** (aparece com um custo válido): "Valor do estoque: R$ 500,00 → R$ 400,00", calculado como `stock × custo novo`, 2 casas, sem arredondar o saldo. Sem saldo: "Sem saldo: o custo novo vale para as fichas técnicas e a próxima entrada pondera a partir dele."
- Nota fixa: "As saídas já lançadas não mudam. O ajuste fica no histórico de movimentações e não entra no CMV."
- Rodapé: "Cancelar" e "Ajustar custo" (com `loading`). Enter no campo envia.
- Custo igual ao atual: a API responde `200` sem gravar; a tela fecha com o aviso "O custo médio já era esse." sem chamar a API.

### 6.3. Depois de salvar

Cache do insumo pelo `useItemCache().apply` (a resposta é o insumo); invalida as movimentações (`['inventory', 'movements']`). Aviso: "Custo médio ajustado para R$ 40,00 / kg."

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Ação no menu "Ações", não um botão no cartão de custo | Os cartões de resumo não têm ações; o menu já reúne o que muda o insumo |
| D2 | Prévia calculada na tela | Não há rota de prévia; a conta é saldo × custo, a mesma da API |
| D3 | Sem confirmação extra | O diálogo já mostra o antes e o depois e pede o motivo |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Admin e estoquista ajustam o custo pelo detalhe; o custo e o valor do estoque mudam na tela sem recarregar.
- [x] Custo zero, vazio ou motivo curto mostram o erro no campo, sem chamar a API.
- [x] Insumo inativo não mostra a ação; o produzido não tem o menu.
- [x] Vitest, `vue-tsc -p tsconfig.app.json` e lint verdes.
- [ ] Verificado no navegador com a pilha local.

## 10. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 1 | `cost-adjustment.schema.test.ts` | Custo vazio, zero, acima do limite; motivo com 2 e 201 caracteres | Mensagens da §5 |
| 2 | idem | Corpo | `unit_cost` como texto, motivo sem espaços nas pontas |
| 3 | `CostAdjustmentDialog.test.ts` | Prévia com saldo e sem saldo | Textos da §6.2 |
| 4 | idem | Envio válido | Chama `submit` com o corpo; fecha no sucesso |
| 5 | idem | Erro de validação da API | Mensagem no campo; o diálogo fica aberto |
| 6 | idem | Custo igual ao atual | Fecha sem chamar `submit` |
| 7 | `ItemDetailView.test.ts` | Ação no menu do insumo ativo; ausente no inativo | Visível / ausente |
| 8 | idem | Ajuste concluído | Aviso e custo novo na tela |
