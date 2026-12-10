# Production 10 — Conclusão com lote, prévia das etiquetas, detalhe da OP e Nova Produção (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-06) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 07, Production 09 |
| Bloqueia     | — (fecha a série com a verificação final) |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 46, 53 a 57, 59, 60, 74, 76, 77, 85, 91, V3 a V5; [roteiro](../ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 13; frames `536-2` e `537-2`; previews do grupo 2 |

> **Revisão 1 (2026-11-06):** implementação.
> - **Ficha sem validade na busca (V5):** o `BaseCombobox` não tem opção desabilitada; em vez de mexer no componente compartilhado, a sugestão traz "· Sem validade" na segunda linha e, escolhida, não entra no pedido: aparece o aviso com "Abrir ficha técnica" (nova aba) abaixo da busca.
> - **Conferências do porcionamento** (acima do rendimento, mais de 50 etiquetas) ficam em `utils.ts` (`portioningSummary`, testada sem montar o diálogo), não no `closing-form.schema.ts`; a quantidade, a medida e o número obrigatórios são conferidos no diálogo. A API confirma.
> - **"Ler ou digitar"** abre o `SeparateDialog` por cima do diálogo de conclusão (conferido no navegador: o foco fica no de cima); ao separar, o detalhe recarrega e a cobertura do diálogo de conclusão se atualiza.
> - **Coluna "Status"** do detalhe pendente: vira "Status" quando há semi-preparado (o semi-preparado mostra a separação), e continua "Status estoque" sem ele.
> - **Contrato:** `useCloseOrder.complete(id, payload)` devolve a `ClosedOrder` com o lote (a prévia abre nele); `SEPARATED_STOCK_INSUFFICIENT` traz os `details` (Tech-spec 11, `ApiError.details`) e recarrega o detalhe; `RECIPE_WITHOUT_SHELF_LIFE` na conclusão mostra o alerta com o link da ficha.
> - **Arquivos fora da lista:** `types.ts` (`CompletionPayload`, `OrderLot`, `ConsumedLot`), `schemas/new-order.schema.ts`, `service.ts`, `fixtures.ts`, `components/closing-dialogs.test.ts` (o diálogo emite o corpo novo), `views/completion.test.ts` (casos da spec) e `views/OrderDetailView.stories.ts`.

> **Revisão 2 (2026-11-06):** verificação final do roteiro (§4, V1 a V12) feita com a skill `verify`, com admin, estoquista, cozinheiro e uma segunda empresa. Câmera e impressora ficam "não verificado" (o painel bloqueia a câmera; `window.print` simulado). As correções que ela pediu estão nas revisões 2 da Production 08 e 09 e da Transactions 14.

> **Revisão 3 (2026-12-04) — Production 21:** a conclusão não confere mais o separado: sai a lista de cobertura e o bloqueio. Depois de "Dados" vem a etapa "Confira as etiquetas lidas" (no app, duas etapas; no aparelho, três, com Responsável e PIN). A validade prevista é limitada pelos lotes das leituras ativas da OP.

> **Revisão 4 (2026-12-04), [verificação de 2026-12-04](../../../docs/stock-count/archive/VERIFICACAO-CONTAGEM-E-ETIQUETA.md), F5:** a conclusão (app e aparelho) não vem mais com "Lote inteiro" marcado: nenhuma opção começa escolhida, e "Continuar" sem escolha mostra "Escolha "Lote inteiro" ou "Porcionar"." Evita o lote sem porções por um clique distraído. A porção continua sem vir da ficha (decisão 46), por decisão do usuário. O padrão da API (D1: lote inteiro quando `portioning` falta) não muda.

---

## 1. Objetivo

1. **Concluir produção** (`536-2`): rendimento, modo de conservação, porcionamento e a seção nova **Semi-preparados separados** (V3), com a validade prevista pelo menor prazo e o botão desabilitado enquanto faltar separado (decisão 59).
2. **Prévia das etiquetas** (`537-2`) logo depois de concluir, com "Imprimir depois" e "Imprimir N etiquetas".
3. **Detalhe da OP**: cartão de validade copiada, botão "Ler ou digitar código" acima da tabela, coluna "Separado" e os status de separação; na concluída, o lote com link e os lotes consumidos.
4. **Nova Produção**: coluna "Separado" na prévia (V4) e a ficha sem validade bloqueada na busca (V5).

## 2. Escopo

**Dentro do escopo**
- Alterações em `CompleteOrderDialog`, `OrderItemsTable`, `OrderDetailView`, `OrderPreviewTable`, `NewProductionView`; diálogo novo da prévia.

**Fora do escopo**
- O modal de separar (Production 09: reaproveitado com pré-seleção).

## 3. Inventário

| Frame / preview | Elemento | Vira | Ajuste |
|-----------------|----------|------|--------|
| `536-2` | Rendimento real (Previsto), Modo de conservação (Prazo) | `CompleteOrderDialog` | Vírgula decimal; modos copiados da OP |
| `536-2` | Porcionamento: Lote inteiro · Porcionar; quantidade, medida, número; "O restante de 1,5 L fica no lote, ganha etiqueta própria e pode ir para outro preparo." | `PortioningFields` | — |
| `536-2` | Resumo "5 etiquetas · 4 porções de 2 L + restante de 1,5 L · Validade 06/11/2026 · 14:32" | `CompletionSummary` | Selo "Menor prazo" e a validade que a ficha daria (preview) |
| Preview `Concluir Produção - Cobertura do Separado` | Seção "Semi-preparados separados" com lote e porção do PVPS (V3), falta com "Ler ou digitar" | `SeparatedCoverageList` | — |
| `537-2` | Prévia: alerta "Produção concluída. O lote … entrou no estoque com 9,5 L.", chips, etiqueta ampliada, cartões por etiqueta, nota, "Imprimir Depois", "Imprimir 5 Etiquetas" | `LabelsPreviewDialog` | Texto do modo "até 4 °C" |
| Preview `Ordem de Produção Pendente - Separação` | Cartão "Validade da ficha · copiada na abertura", "Ler ou digitar código", alerta de sugestão, colunas Necessário · Saldo livre · Separado · Status, rodapé "Separação pendente" | `OrderDetailView`, `OrderShelfLifeCard`, `OrderItemsTable` | — |
| Preview `Nova Produção - Separado e Ficha sem Validade` | Ficha "Sem validade" bloqueada na busca com o aviso e "Abrir ficha técnica"; validade no cartão do pedido; coluna "Separado" com nota | `NewProductionView`, `OrderPreviewTable`, `SelectedRecipeCard` | — |

## 4. Estrutura de arquivos

```
features/production/components/CompleteOrderDialog.vue      # alterar
features/production/components/PortioningFields.vue
features/production/components/SeparatedCoverageList.vue
features/production/components/CompletionSummary.vue
features/production/components/LabelsPreviewDialog.vue
features/production/components/OrderShelfLifeCard.vue
features/production/components/OrderLotCard.vue             # completed order: lot summary + link
features/production/components/OrderItemsTable.vue          # alterar: Separado, status, lotes consumidos
features/production/components/OrderPreviewTable.vue        # alterar: Separado
features/production/components/SelectedRecipeCard.vue       # alterar: validade da ficha
features/production/composables/useSubRecipeSearch.ts      # alterar: has_shelf_life
features/production/composables/useCloseOrder.ts            # alterar: corpo novo, resposta com lote
features/production/views/OrderDetailView.vue               # alterar
features/production/views/NewProductionView.vue             # alterar
features/production/utils.ts                                # alterar: validade prevista, porções e restante (pure)
features/production/schemas/closing-form.schema.ts          # alterar
features/production/schemas/order.schema.ts                 # alterar
```

## 5. Rota e navegação

Sem rota nova. "Abrir ficha técnica" usa a rota `ficha-tecnica` por nome (texto). O lote da OP concluída abre `producao-lote`.

## 6. Contrato consumido

`GET /production/orders/{order_id}` (`shelf_lives`, `separated_quantity`, `missing_quantity`, `suggested_lot`, `planned_lots`, `consumed_lots`, `lot`); `POST /production/orders/{order_id}/completion` (`conservation_mode_id`, `portioning`); `POST /production/orders/preview` (`separated_quantity`); `GET /recipes/recipes?recipe_type=sub_recipe&status=active` (`has_shelf_life`); `GET /inventory/lots/{lot_id}/labels` e `POST /lots/{lot_id}/label-prints` (prévia).

## 7. Schemas

`closing-form.schema.ts`: `conservation_mode_id` obrigatório na tela (padrão: primeiro copiado), `portioning.kind`, e em "Porcionar" quantidade (> 0, até 3 casas), medida (mesma grandeza da OP) e número (1 a 50), com as conferências locais de rendimento e de 50 etiquetas (a API confirma).

## 8. Dados

Depois de concluir: invalidar `['production']` e `['inventory']`; a prévia lê as etiquetas do lote criado.

## 9. Componentes

### 9.1. `CompleteOrderDialog`

- Ordem do conteúdo: rendimento e modo; porcionamento; semi-preparados separados; resumo; nota "Os insumos saem do estoque…".
- **Validade prevista** (`utils.ts`): `min(agora + prazo do modo, menor expires_at dos planned_lots)`; com o selo "Menor prazo" e "Limitada pelo Fundo de Legumes OP-2026-087. Pela ficha, seria 07/11/2026 · 10:40." A validade gravada é a do servidor (a tela só prevê).
- **Separados**: por insumo semi-preparado, coberto (lote, porção e vencimento de cada `planned_lot`) ou em falta ("0 L de 1 L · falta separar 1 L", sugestão `suggested_lot` e "Ler ou digitar", que abre o `SeparateDialog` da Production 09 com a pré-seleção). Ao fechar o modal de separar, recarrega o detalhe.
- **Botão** desabilitado enquanto faltar separado, com o motivo ao lado ("Separe 1 L de Caldo de Frango para concluir."). A confirmação de desvio de ±20% (decisão 14) continua.

### 9.2. `LabelsPreviewDialog`

Abre depois de concluir com o lote da resposta. Etiqueta selecionada ampliada (`BaseLabel` em escala, montada por `labels.ts` da Production 08), cartões por etiqueta para trocar a selecionada, nota "As etiquetas usam as datas gravadas no lote…". "Imprimir N etiquetas": `POST /label-prints` com todas → `useLabelPrint.print`. "Imprimir Depois" fecha (a impressão fica no detalhe do lote e da OP).

### 9.3. Detalhe da OP

- `OrderShelfLifeCard`: o primeiro modo e "Também aceita: Congelado · 30 dias".
- Pendente: "Ler ou digitar código" no cabeçalho da tabela (abre o `SeparateDialog`); alerta de sugestão com os `suggested_lot`; coluna "Separado" ("—" no bruto); status "SEPARADO" e "FALTA SEPARAR 1 L"; rodapé "Separação pendente".
- Concluída: `OrderLotCard` (código com link, validade, modo, etiquetas, saldo, "Menor prazo" e "Origem sem lote") e, por semi-preparado, os lotes consumidos; botão "Imprimir etiquetas" leva ao detalhe do lote com `?imprimir=todas`.

### 9.4. Nova Produção

- Busca: ficha com `has_shelf_life = false` aparece com o selo "Sem validade", o aviso "Cadastre a validade na ficha técnica para abrir esta produção (admin ou estoquista).", "Abrir ficha técnica ↗" e "Adicionar" desabilitado (V5).
- Cartão do pedido: "Validade: Refrigerado 3 dias" (primeiro prazo da ficha).
- Prévia: coluna "Separado" e a nota "'Separado' mostra o que já está pronto para uso. Depois de abrir, separe os semi-preparados que faltam para poder concluir." O status segue o livre (V4).

## 10. Ações e erros

| Código | Tela |
|--------|------|
| `SEPARATED_STOCK_INSUFFICIENT` | Recarrega o detalhe; a seção de separados mostra a falta (corrida com outra OP) |
| `CONSERVATION_MODE_NOT_ALLOWED`, `PORTION_UNIT_NOT_COMPATIBLE`, `PORTIONING_EXCEEDS_YIELD`, `LABEL_LIMIT_EXCEEDED` | Erro no campo |
| `RECIPE_WITHOUT_SHELF_LIFE` (409, OP da virada) | Alerta no diálogo com o link para a ficha |
| `RECIPE_WITHOUT_SHELF_LIFE` (422, abertura) | Erro no cartão do pedido (corrida: a ficha perdeu a validade depois da busca) |
| Erros de impressão | Como a Production 08 §10 |

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A tela prevê a validade; a gravada é a do servidor, mostrada na prévia das etiquetas. |
| D2 | "Ler ou digitar" reaproveita o `SeparateDialog` com pré-seleção, sem um segundo leitor na OP. |
| D3 | A prévia abre sempre depois de concluir, como o frame `537-2`; fechar sem imprimir não perde nada (decisão 76). |

## 12. Critérios de aceite

- [x] Conclusão com modo, porcionamento, separados e validade prevista; botão desabilitado com o motivo.
- [x] Prévia das etiquetas e impressão.
- [x] Detalhe da OP pendente e concluída conforme o inventário.
- [x] Nova Produção com "Separado" e ficha sem validade bloqueada.
- [x] Verificação final do roteiro (§4, V1 a V12) feita com a skill `verify`; câmera e impressora "não verificado" no container (revisão 2).
- [x] `vue-tsc` e `lint` limpos; stories sem violações do axe.

## 13. Casos de teste

1. Modo preenchido com o primeiro copiado; "Prazo: 3 dias" ao lado.
2. Lote inteiro: "1 etiqueta"; Porcionar 4 × 2 L em 9,5 L: "5 etiquetas · 4 porções de 2 L + restante de 1,5 L".
3. Porções acima do rendimento e mais de 50 etiquetas: erros locais.
4. Medida de outra grandeza não aparece no seletor.
5. Validade prevista sem semi-preparado = agora + prazo.
6. Validade prevista limitada por um lote planejado: selo "Menor prazo" e a frase com o lote.
7. Separados cobertos com lote e porção; falta com sugestão e "Ler ou digitar".
8. Botão desabilitado com falta; habilitado depois de separar (detalhe recarregado).
9. Desvio acima de 20% ainda pede confirmação.
10. `SEPARATED_STOCK_INSUFFICIENT` recarrega e mostra a falta.
11. Prévia abre com o lote; trocar a etiqueta selecionada; imprimir registra e imprime; "Imprimir Depois" fecha.
12. Detalhe pendente: cartão de validade, botão de leitura, coluna "Separado", status e rodapé.
13. Detalhe concluído: cartão do lote com link e lotes consumidos.
14. Nova Produção: ficha sem validade bloqueada com o aviso e o link.
15. Nova Produção: coluna "Separado" com "—" no bruto e a nota.
16. `RECIPE_WITHOUT_SHELF_LIFE` na conclusão de OP da virada mostra o alerta.
