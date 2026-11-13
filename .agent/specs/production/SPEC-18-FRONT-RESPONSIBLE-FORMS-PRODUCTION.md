# Production 18 — "Responsável" no app e formulários de ação reutilizáveis

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 17 |
| Bloqueia     | Production 19 |
| Referência   | [acordo do `operational`](../../docs/operational/ACORDO.md) decisões 45, 48, 52; série do `operational` ([roteiro](../operational/ROTEIRO-IMPLEMENTACAO.md)) |

## 1. Objetivo

Preparar a produção do app para o modo dispositivo, sem mudar o fluxo do app:
- o cartão e a coluna "Responsável" passam a mostrar `responsible_name`;
- o conteúdo dos diálogos de ação vira componentes de formulário próprios, que a Production 19 reaproveita como etapa 1.

## 2. Escopo

**Dentro do escopo**
- `OperatorCard` e `OrdersTable` com `responsible_name`.
- Extrair o formulário de `CompleteOrderDialog`, `CancelOrderDialog`, `LotDiscardDialog` e `ExpiredLossDialog` para componentes de formulário: `CompleteOrderForm`, `CancelOrderForm`, `LotDiscardReview` e `ExpiredLossReview`. Cada um recebe os dados por props e emite o valor validado.
- Os diálogos do app passam a montar esses formulários, com o mesmo comportamento.

**Fora do escopo**
- Identificação, PIN e rotas do aparelho: Production 19.
- Qualquer seletor de responsável no app (decisão 52).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/production/types.ts` | alterar | `responsible_name` |
| `frontend/src/features/production/components/OperatorCard.vue`, `OrdersTable.vue` | alterar | Mostrar `responsible_name` |
| `frontend/src/features/production/components/{CompleteOrderForm,CancelOrderForm,LotDiscardReview,ExpiredLossReview}.vue` | criar | Formulários extraídos |
| `frontend/src/features/production/components/{CompleteOrderDialog,CancelOrderDialog,LotDiscardDialog,ExpiredLossDialog}.vue` | alterar | Usar os formulários |
| Testes dos arquivos acima | criar ou alterar | |

## 6. Especificação técnica

- A extração é uma refatoração: os testes atuais dos diálogos continuam passando sem mudar de asserção.
- O formulário de conclusão mantém rendimento real, modo de conservação e porcionamento. O de cancelamento mantém os dois tipos e a justificativa.
- O cartão "Responsável" troca o texto "Identificação do operador autenticado" por "Quem encerrou a ordem, ou quem abriu enquanto ela está pendente".

## 9. Critérios de aceite

- [ ] Uma OP encerrada mostra quem encerrou no cartão e na lista; uma pendente, quem abriu.
- [ ] Os diálogos do app funcionam como antes, com os testes atuais sem mudança de asserção.
- [ ] Os quatro formulários existem e podem ser montados sem o diálogo.
- [ ] Verificação visual do detalhe e da lista em 390 × 844 e 1440 × 900.

## 10. Casos de teste

1. `OperatorCard` com OP concluída mostra `responsible_name`.
2. `OrdersTable` mostra a coluna "Responsável".
3. `CompleteOrderForm` emite rendimento, modo e porcionamento validados.
4. `CancelOrderForm` emite tipo e justificativa; justificativa curta mostra erro.
5. Diálogos do app: testes atuais passam.
