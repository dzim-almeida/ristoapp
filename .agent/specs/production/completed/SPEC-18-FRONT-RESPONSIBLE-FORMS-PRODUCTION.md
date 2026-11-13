# Production 18 — "Responsável" no app e formulários de ação reutilizáveis

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Production 17 |
| Bloqueia     | Production 19 |
| Referência   | [acordo do `operational`](../../../docs/operational/ACORDO.md) decisões 45, 48, 52; série do `operational` ([roteiro](../../operational/ROTEIRO-IMPLEMENTACAO.md)) |

> **Revisão 1 (2026-11-13):** implementação.
> - **Onde fica o cartão:** o `OperatorCard` só existia na Nova Produção, mostrando quem está logado (lá não há OP ainda). Ele ganha as props opcionais `description` e `role`: a Nova Produção continua igual, e o detalhe da OP passa a ter o cartão "Responsável" com `responsible_name` e o texto "Quem encerrou a ordem, ou quem abriu enquanto ela está pendente".
> - **Lista:** a coluna "Usuário" vira "Responsável" e mostra `responsible_name`.
> - **Formulários:** `CompleteOrderForm` e `CancelOrderForm` levam o estado, a validação e o `<form>`; expõem `submit()` (valida e emite `confirm`) e o que o rodapé precisa (`deviates` e `blockReason`; `kind`). Os diálogos do app montam o formulário com `:key`, remontado a cada abertura, e mantêm os mesmos botões. `LotDiscardReview` e `ExpiredLossReview` são o texto de revisão das confirmações. O `CancelOrderForm` não recebe a OP (só o título do diálogo a usava).
> - Os testes atuais dos diálogos e das views passaram sem mudança de asserção (feature de produção: 153 testes). Fixtures ganharam `responsible_name`.
> - Fora da lista: `fixtures.ts`, `schemas/order.schema.ts`, `views/OrderDetailView.vue`, `components/action-forms.test.ts`.
> - Verificação no app com o backend local: OP pendente com "Rafael Souza" e OP concluída pelo cozinheiro com "Marcos Silva" na lista e no cartão do detalhe, em 1440 × 900 e 390 × 844, sem rolagem horizontal.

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

- [x] Uma OP encerrada mostra quem encerrou no cartão e na lista; uma pendente, quem abriu.
- [x] Os diálogos do app funcionam como antes, com os testes atuais sem mudança de asserção.
- [x] Os quatro formulários existem e podem ser montados sem o diálogo.
- [x] Verificação visual do detalhe e da lista em 390 × 844 e 1440 × 900.

## 10. Casos de teste

1. `OperatorCard` com OP concluída mostra `responsible_name`.
2. `OrdersTable` mostra a coluna "Responsável".
3. `CompleteOrderForm` emite rendimento, modo e porcionamento validados.
4. `CancelOrderForm` emite tipo e justificativa; justificativa curta mostra erro.
5. Diálogos do app: testes atuais passam.
