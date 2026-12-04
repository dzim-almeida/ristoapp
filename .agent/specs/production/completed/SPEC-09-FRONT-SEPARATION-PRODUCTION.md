# Production 09 — Separação, separar e devolver (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-06) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Inventory 18, UI 08, UI 09, Production 08 |
| Bloqueia     | Production 10 |
| Referência   | [Acordo da parte 3](../../../docs/production/ACORDO-LOTES.md) decisões 59 a 64, 80, 82, V1, V2; [roteiro](../ROTEIRO-IMPLEMENTACAO-PARTE-3.md) passo 12; previews do grupo 1 em [`previews/`](../../../docs/production/previews/README.md) |

> **Revisão 1 (2026-11-06):** implementação.
> - **Devolução pela regra do backend (Inventory 18 D2):** antes de qualquer consumo, caixas das porções que voltam intactas (pode ser parte delas); depois de consumo (saldo do separado menor que a soma das porções separadas, ou lote inteiro), cada porção separada é declarada como Intacta, Usada em parte (com a quantidade) ou Usada, e a soma precisa fechar o separado. As porções vêm de `GET /lots/{lot_id}` (a lista traz só o rótulo da entrada).
> - **Lote inteiro:** separa por quantidade, com os atalhos 2, 5 e 10 da unidade e "Tudo"; na devolução, a única porção ("Lote inteiro") volta pela mesma declaração.
> - **Modal:** abas pelo `BaseSegmentedControl`; o rodapé muda com a aba ("Concluir · N porções separadas" no QR; "Separar N porções" no código; "Separar X" sem lote). A aba QR fica montada enquanto o modal está aberto, para a lista "Lidos agora" sobreviver a uma olhada no código. A aba "Sem lote" lista os semi-preparados com saldo sem lote num `BaseSelect` (`GET /inventory/items?kind=semi_prepared`, até 50).
> - **Tabela agrupada:** marcação própria com as medidas do `BaseTable` (ele não tem linha de grupo). A linha do lote não mostra a conservação: a entrada (`LotRefOut`) não a traz.
> - **"Separar insumo"** no cabeçalho da Visão Geral, de Lotes e Validade e da Separação, com o aviso do que foi separado. A aba "Separação" deixou de ficar desabilitada (`ProductionTabs` sem a prop `separationRoute`).
> - **TDD:** os atalhos (`portionShortcuts`, `quantityShortcuts`, `joinLabels`) foram vistos falhando antes; as telas foram escritas antes dos testes de tela.
> - **Arquivos fora da lista:** `types.ts`, `constants.ts` (`separationKeys`), `fixtures.ts` (separações e a rota de teste), `composables/useLotLabels.ts` (`useLotLabelsQuery`, para a etiqueta da sobra), `views/SeparationView.stories.ts`, `views/LotsView.test.ts` (aba habilitada) e os testes.

> **Revisão 2 (2026-11-06):** correções da verificação final (roteiro §4).
> - **Aba "Sem lote" vazia:** a lista `GET /inventory/items` não traz `unlotted_quantity` (só o detalhe traz), e o parse falhava. `productionService.searchUnlottedItems` agora lista os semi-preparados com estoque e lê o detalhe de cada um (`semiPreparedRowSchema` na lista, `unlottedItemSchema` no detalhe); o filtro saiu do composable. Teste novo: `service.test.ts`.
> - **Recusa com o cartão velho:** quando outra pessoa separa uma porção com o modal aberto, a recusa recarrega o lote (`SeparateByCode`), mantém o motivo e desmarca o que não está mais guardado; `useSeparate` recarrega estoque e ordens também na recusa. Teste novo em `SeparationView.test.ts`.

> **Revisão 3 (2026-12-04) — Production 21:** a separação saiu inteira do frontend (tela, rota `producao-separacao`, componentes, composables e schema), pela decisão 88 do acordo da contagem. Esta spec fica como histórico.

---

## 1. Objetivo

1. Página **Separação** (aba nova), com a tabela agrupada por insumo e a cobertura das OPs pendentes (V2).
2. Modal **Separar insumo**: ler o QR (cada leitura já separa, V1), digitar o código com o prefixo do ano, ou separar do "Sem lote".
3. Modal **Devolver ao estoque**, com a etiqueta da sobra (decisão 80).
4. **Registrar perda** do separado vencido (decisão 64).
5. Botão **Separar insumo** ao lado de "Nova Produção" nas páginas de Produções.

## 2. Escopo

**Dentro do escopo**
- View, componentes e composables da §4; a aba "Separação" deixa de estar desabilitada (Production 08 D1).
- O modal aceita uma pré-seleção (insumo e lote sugerido), usada pela Production 10.

**Fora do escopo**
- Leitura dentro da OP e da conclusão: Production 10 (reaproveita este modal).

## 3. Inventário dos previews

| Preview | Vira |
|---------|------|
| `Separação (Light).svg`: alerta de vencido, cards, busca e situação, tabela agrupada (linha do insumo com "Separado · Pedido pelas OPs pendentes · Faltam/Coberto"), "Use primeiro", "Menor prazo", "Separado há", "Devolver", "Registrar perda" | `SeparationView`, `SeparationSummaryCards`, `SeparationTable` |
| `Separar Insumo - Ler QR Code (Light).svg`: câmera, "Lidos agora" com "Desfazer" e recusa com motivo, "Concluir · N porções separadas" | `SeparateDialog` aba QR |
| `Separar Insumo - Digitar Código (Light).svg`: prefixo e número, cartão do lote, porções que dá para tocar, atalhos, resumo "Separar 2 porções · 4 L", nota | `SeparateDialog` aba código |
| Aba "Sem lote" (decisão 63) | `SeparateDialog` aba sem lote: insumo, quantidade, aviso "o lote gerado leva a marca Origem sem lote" |
| `Devolver ao Estoque (Light).svg` | `ReturnDialog` |
| `Etiqueta da Sobra (Light).svg` | `LeftoverLabelDialog` |

## 4. Estrutura de arquivos

```
features/production/route.ts                           # alterar: /producao/separacao
features/production/views/SeparationView.vue
features/production/components/ProductionTabs.vue      # alterar: aba habilitada
features/production/components/SeparateButton.vue      # header button + dialog
features/production/components/SeparationSummaryCards.vue
features/production/components/SeparationFilters.vue
features/production/components/SeparationTable.vue
features/production/components/SeparateDialog.vue
features/production/components/SeparateByQr.vue
features/production/components/SeparateByCode.vue
features/production/components/SeparateUnlotted.vue
features/production/components/PortionChips.vue
features/production/components/ReturnDialog.vue
features/production/components/LeftoverLabelDialog.vue
features/production/components/ExpiredLossDialog.vue
features/production/composables/useSeparations.ts     # list, summary
features/production/composables/useSeparate.ts        # separate (one call per QR read), undo
features/production/composables/useReturnSeparated.ts
features/production/composables/useExpiredLoss.ts
features/production/utils.ts                           # alterar: shortcuts (pure), portions label
features/production/schemas/separation.schema.ts
features/production/service.ts                         # alterar: endpoints da §6
features/production/views/ProductionView.vue, LotsView.vue   # alterar: SeparateButton no cabeçalho
```

## 5. Rota e navegação

`/producao/separacao`, nome `producao-separacao`, todos os papéis; filtros na URL (`busca`, `situacao`, `pagina`).

## 6. Contrato consumido

`GET /inventory/separations`, `/separations/summary`, `POST /separations`, `POST /separations/returns`, `POST /separations/expired-losses`, `GET /lots/by-code`, `GET /lots/{lot_id}`, `POST /lots/{lot_id}/label-prints`; `GET /inventory/items?kind=semi_prepared` (aba "Sem lote").

## 7. Schemas

`separation.schema.ts` espelha `SeparationGroupOut`, `SeparationsSummaryOut`, `SeparationResultOut`, `ReturnResultOut`; o formulário de devolução valida a soma localmente (a API confirma).

## 8. Dados

Chaves `['inventory', 'separations', ...]`. Depois de separar, devolver ou registrar perda: invalidar `['inventory']` e `['production']` (a cobertura da OP muda).

## 9. Componentes

### 9.1. `SeparateDialog`

- Abas com `BaseSegmentedControl`: "Ler QR Code" · "Digitar código" · "Sem lote".
- **QR** (`BaseQrScanner` + `parseLotQr`): cada leitura com `p` chama `POST /separations` com aquela porção (V1); leitura sem `p` (QR do cabeçalho do lote) abre o lote na aba código. "Desfazer" devolve a porção intacta (`POST /separations/returns`). Recusa entra na lista com o motivo da API. O botão "Concluir · N porções separadas" só fecha.
- **Código** (`BaseLotCodeInput`): Enter ou "Buscar" → `GET /lots/by-code`; cartão do lote; `PortionChips` (Guardada marcável; Separada, Usada, Substituída e Etiqueta pendente desabilitadas com o motivo); atalhos da decisão 60: lote porcionado → porções (2, 5, 10 que couberem e "Todas · N"); lote inteiro → quantidade (2, 5, 10 na unidade do insumo que couberem e "Tudo"); resumo e nota do preview.
- **Sem lote**: busca do semi-preparado, quantidade (atalhos de quantidade), "Sem lote disponível: 3 L".
- Pré-seleção (`preset: { itemId, suggestedLotCode }`): abre na aba código com o prefixo e o número do lote sugerido.

### 9.2. `SeparationTable`

Grupo por insumo (V2); linhas com lote e porções, quantidade, validade e conservação, situação (texto relativo), "Use primeiro", "Separado há", responsável, ações: "Devolver" (válido) ou "Registrar perda" (vencido).

### 9.3. `ReturnDialog`

- Antes de qualquer consumo: lista de porções separadas com caixa para devolver intactas.
- Depois de consumo: cada porção com "Intacta · Usada em parte · Usada" e, em parte, a quantidade que volta; conferência "2 L + 0,5 L = 2,5 L"; aviso da sobra (etiqueta nova, antiga deixa de valer); aviso de cobertura calculado com os dados do grupo ("A OP-2026-092 ficará sem cobertura… A devolução não é bloqueada.").
- Ao concluir com sobra, abre `LeftoverLabelDialog` (etiqueta da UI 09 em escala, aviso "Etiqueta pendente", "Imprimir depois" e "Imprimir 1 etiqueta").

### 9.4. `ExpiredLossDialog`

"Lançar perda de 1 kg do Creme de Confeiteiro (OP-2026-085) com o motivo 'Validade vencida'?"

## 10. Ações e erros

| Código | Tela |
|--------|------|
| `PORTION_ALREADY_SEPARATED`, `PORTION_USED`, `PORTION_REPLACED`, `PORTION_LABEL_PENDING`, `LOT_EXPIRED`, `LOT_DEPLETED` | Na lista "Lidos agora" (QR) ou no cartão do lote (código), com a mensagem do servidor |
| `LOT_NOT_FOUND` | "Lote não encontrado." no campo do código |
| `INSUFFICIENT_STORED_STOCK` | Erro no campo da quantidade |
| `RETURN_TOTAL_MISMATCH` | Erro na conferência da soma |
| `SEPARATED_EXPIRED_NOT_RETURNABLE`, `SEPARATED_NOT_EXPIRED` | Alerta no diálogo |

## 11. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Cada leitura chama a API na hora (V1); a lista "Lidos agora" é só o retorno dessas chamadas. |
| D2 | O aviso de cobertura da devolução é calculado na tela com os dados do grupo; a API não recusa (decisão 80). |
| D3 | Os atalhos são calculados por função pura em `utils.ts`, testada sem montar o componente. |

## 12. Critérios de aceite

- [x] Página, modais e ações conforme o inventário, com os erros da §10.
- [x] Separar → devolver em parte → imprimir a sobra funciona no navegador (skill `verify`; digitação real, `window.print` simulado): feito na verificação final (roteiro §4, V4 a V6; revisão 2).
- [x] Aba "Separação" habilitada; "Separar insumo" nas três páginas.
- [x] `vue-tsc` e `lint` limpos; stories sem violações do axe.

## 13. Casos de teste

1. Tabela agrupada por insumo com cobertura "Faltam" e "Coberto".
2. "Use primeiro" no primeiro válido; "Sem lote" com validade desconhecida.
3. Vencido mostra "Registrar perda", não "Devolver".
4. Cards e alerta de vencidos.
5. QR com porção: uma chamada por leitura; sucesso entra em "Lidos agora".
6. QR recusado mostra o motivo na lista.
7. "Desfazer" devolve a porção.
8. QR do lote (sem `p`) abre a aba código com o lote.
9. Código: prefixo do ano; Enter busca; lote não encontrado mostra o erro.
10. Porções desabilitadas com o motivo.
11. Atalhos: porções que cabem e "Todas"; lote inteiro com quantidade e "Tudo".
12. Sem lote: quantidade acima do disponível mostra o erro.
13. Pré-seleção abre com o lote sugerido.
14. Devolver antes de consumo: porções intactas.
15. Devolver depois de consumo: soma conferida; erro de soma.
16. Sobra abre a etiqueta da sobra; "Imprimir 1 etiqueta" registra e imprime.
17. Aviso de cobertura aparece e não bloqueia.
18. Registrar perda do vencido.
19. Cozinheiro separa, devolve e registra perda.
