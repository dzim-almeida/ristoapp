# Transactions 07 — Diálogo "Estornar lançamento"

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-10-13) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Transactions 04, Transactions 05 (e o `useMovementItem` da Transactions 06) |
| Bloqueia     | — (última da série; depois, a verificação final do [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §4) |
| Referência   | [acordo](../../../docs/transactions/ACORDO.md) decisões 8, 9, 11, 12, 14 e 36; sem frame no Figma (decisão 8 do `inventory`: o agente desenha com os componentes existentes) |

> **Revisão 1 (2026-10-13) — implementação:** (1) O diálogo usa TanStack Form com o `reversalFormSchema` (regra do frontend §4). (2) O `useReverseMovement` guarda a mutação com `gcTime: 0` e `reset()` a cada envio: a senha não fica no cache. (3) Os casos 11 e 12 testam o `toReversalFeedback` e o composable; o caso 10 também no diálogo (senha limpa e com foco, justificativa mantida). (4) A story cobre "normal" e "saldo insuficiente"; "senha incorreta" depende da resposta da API, que a story não chama (coberto pelos testes). (5) O aviso de "já estornado" ou "não existe mais" aparece na página em tom neutro. (6) Navegador e axe: na verificação final da série.

> **Revisão 2 (2026-10-13) — verificação final:** o código e a data no resumo do original passaram de `text-muted` para `text-body` (4,34:1 sobre `bg-surface-subtle`, abaixo do AA).

> **Revisão 3 (2026-10-14) — Transactions 09:** o efeito no saldo usa o `stock_quantity` da API (quantidade na unidade do estoque), no lugar de converter `quantity` por `quantity_unit`, que numa linha por embalagem é um nome.

---

## 1. Objetivo

Dar ao administrador o fluxo de estorno: a partir do menu da linha ou do painel de detalhes, um diálogo mostra o que será estornado e o efeito no saldo, pede a justificativa e a senha, e envia o estorno (Transactions 04).

## 2. Escopo

**Dentro do escopo**
- "Estornar" no menu da linha e no rodapé do painel de detalhes, só para admin e só em lançamento estornável.
- Diálogo com resumo, efeito no saldo, justificativa, senha, aviso e erros.

**Fora do escopo**
- Limite de tentativas (decisão 10), estorno parcial (decisão 11): acordo §7.

## 3. Inventário do Figma

Sem frame. O Figma traz só o selo "Estorno" na tabela e o card "Como realizar um estorno?" (Transactions 05). O diálogo segue o `BaseDialog` (UI-04) e o estilo dos diálogos da Equipe e do estoque.

## 4. Estrutura de arquivos

```
frontend/src/features/movements/
├── views/MovementsView.vue                # ALTERAR — abre o diálogo, aviso pós-estorno
├── components/
│   ├── ReversalDialog.vue                 # CRIAR (§9.1)
│   ├── MovementActionsMenu.vue            # ALTERAR — item "Estornar" (§9.2)
│   └── MovementDetailsDrawer.vue          # ALTERAR — botão "Estornar" no rodapé (§9.2)
├── composables/useReverseMovement.ts      # CRIAR (§10)
├── schemas/reversal-form.schema.ts        # CRIAR (§6)
├── service.ts                             # ALTERAR — reverseMovement
└── constants.ts                           # ALTERAR — textos
```

Testes ao lado dos arquivos; story `ReversalDialog.stories.ts` (normal, senha incorreta, saldo insuficiente).

## 5. Contrato consumido

`POST /inventory/movements/{movement_id}/reversal` com `{ password, reason }` → `201` com o `MovementOut` do estorno (Transactions 04 §4). O efeito no saldo usa o detalhe do insumo (`GET /inventory/items/{item_id}`, pelo `useMovementItem` da Transactions 06).

| Código | Na tela |
|--------|---------|
| `INVALID_PASSWORD` | "Senha incorreta." no campo Senha; o campo é limpo e recebe o foco |
| `INSUFFICIENT_STOCK` | Alerta com a mensagem da API seguida de "Corrija com um ajuste." |
| `MOVEMENT_ALREADY_REVERSED` | Diálogo fecha, lista recarrega, aviso "Este lançamento já foi estornado." |
| `MOVEMENT_NOT_FOUND` | Diálogo fecha, lista recarrega, aviso "Este lançamento não existe mais." |
| `MOVEMENT_NOT_REVERSIBLE` | Alerta "Este lançamento não pode ser estornado." |
| `ITEM_INACTIVE` | Alerta "Reative o insumo antes de estornar." |
| `VALIDATION_ERROR` com `details` | Mensagem no campo (`reason`, `password`) |
| `FORBIDDEN_ROLE` | Alerta "Seu acesso mudou. Recarregue a página." |
| Rede ou `5xx` | Alerta "Não foi possível estornar. Tente novamente." |

## 6. Schema do formulário (`reversal-form.schema.ts`)

```ts
export const reversalFormSchema = z.object({
  reason: z
    .string()
    .transform((value) => value.trim())
    .pipe(
      z.string()
        .min(10, 'A justificativa precisa de pelo menos 10 caracteres.')
        .max(500, 'A justificativa pode ter até 500 caracteres.'),
    ),
  password: z.string().min(1, 'Informe sua senha.').max(128),
})
```

Os valores do formulário usam `z.input<typeof reversalFormSchema>` (o `transform` muda a saída; `frontend-architecture` §4). O payload leva `reason` já sem os espaços das pontas e `password` como digitada.

## 7. Dados

- `useReverseMovement` (`useMutation`): chama `service.reverseMovement(id, payload)`; no sucesso invalida `['inventory']` (estoque e movimentações).
- Efeito no saldo: `useMovementItem(movement.item.id)` traz o saldo atual na unidade de exibição. Novo saldo = saldo − quantidade do lançamento convertida para a unidade de exibição (`toUnit` e `addDecimal` da Transactions 06 §7.3; `quantity_unit` "L" corresponde a `l`). O lançamento estornável sempre tem unidade (não há embalagem nos tipos do motor).

## 8. Rota e navegação

Sem rota nova.

## 9. Componentes

### 9.1. `ReversalDialog`

`BaseDialog` `size="md"`, `title` **"Estornar lançamento"**, ícone `RefreshCcw` com `iconTone="amber"`, `dismissible` falso durante o envio.

Corpo, de cima para baixo:

1. **Resumo do original** (quadro `bg-surface-subtle`): código e data ("MV-3F2A9C1B · 24/05/2024 14:32"), insumo, `MovementTypeBadge`, quantidade com sinal e cor, valor total.
2. **Efeito no saldo:** "O saldo de Filé mignon passa de 60,5 kg para 45,5 kg." Se o novo saldo for negativo: texto em `text-danger-text` "O saldo atual (5,5 kg) não cobre este estorno. Corrija com um ajuste." e o botão de confirmar desabilitado. Carregando o insumo: `BaseSkeleton` de uma linha.
3. **Justificativa** — `BaseField` + `BaseTextarea` (4 linhas, `maxlength` 500, contador), dica "Explique o erro e o ajuste. Mínimo de 10 caracteres."
4. **Sua senha** — `BaseField` + `BasePasswordInput` (`autocomplete="current-password"`), dica "Confirme com a senha da sua conta."
5. **Aviso** — `BaseAlert` `neutral`: "O lançamento original não é apagado. Será registrado um estorno com sinal contrário, com sua justificativa, data, hora e nome."

Rodapé: "Cancelar" (`secondary`) e **"Confirmar estorno"** (`primary`, vermelho), desabilitado durante o envio e com saldo insuficiente.

Ao fechar (qualquer meio), o formulário é limpo — a senha nunca fica guardada entre aberturas.

### 9.2. Onde abrir

- `MovementActionsMenu`: item **"Estornar"** (ícone `RefreshCcw`) depois de "Ver detalhes", só se `auth.hasRole('admin')` e `movement.is_reversible`.
- `MovementDetailsDrawer`: botão **"Estornar"** (`primary`) no rodapé, ao lado de "Fechar", com a mesma condição. Abrir o diálogo pelo painel fecha o painel antes.

## 10. Ações e erros

- **Sucesso:** o diálogo fecha; a página mostra o aviso (`BaseAlert` `success`, `live`) **"Estorno de MV-3F2A9C1B registrado."**; a lista recarrega (o original passa a mostrar "Estornado" e a linha nova "Estorno"), assim como os cards e as telas do estoque.
- **Erros:** tabela da §5. Senha errada não fecha o diálogo nem apaga a justificativa.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Checagem de saldo também na tela | Avisa antes de pedir a senha; a API continua sendo a regra (`409 INSUFFICIENT_STOCK`) |
| D2 | Senha limpa a cada erro e a cada fechamento | Não manter segredo na memória da tela além do necessário |
| D3 | Abrir pelo painel fecha o painel | Dois painéis empilhados confundem o foco e o leitor de tela |
| D4 | Botão vermelho primário em vez de variante nova | O `BaseButton` primário já é vermelho; não há variante `danger` (UI-01) |

## 12. Ajustes em outras specs

- Transactions 05: "Revisão N (data) — Transactions 07: 'Estornar' no menu da linha e no rodapé do painel de detalhes, só para admin."

## 13. Critérios de aceite

- [x] Admin vê "Estornar" só em lançamentos estornáveis; estoquista nunca vê.
- [x] Estorno pela tela com justificativa e senha; aviso e lista atualizados.
- [x] Senha errada mostra "Senha incorreta." no campo, sem fechar nem perder a justificativa.
- [x] Saldo insuficiente avisado antes do envio e tratado se vier da API.
- [x] `vue-tsc --noEmit`, `npm run lint` e a suíte do frontend verdes. Axe da story: na verificação final.
- [x] Conferido no navegador (skill `verify`); em seguida, a verificação final do roteiro §4. **Feito (V5 a V7, 2026-10-13).**

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `schemas/reversal-form.schema.test.ts` | Justificativa com 9 caracteres, "          " e 501 | Mensagens da §6 |
| 02 | `schemas/reversal-form.schema.test.ts` | Justificativa "  Preço digitado errado.  " | Saída sem os espaços das pontas |
| 03 | `components/MovementActionsMenu.test.ts` | Admin com lançamento estornável; admin com estornado; estoquista | "Estornar" presente; ausente; ausente |
| 04 | `components/MovementDetailsDrawer.test.ts` | Admin com lançamento estornável | Botão "Estornar" no rodapé; clicar fecha o painel e emite a abertura do diálogo |
| 05 | `components/ReversalDialog.test.ts` | Saída de 10 kg, saldo atual 35,5 kg | Resumo com código, insumo, selo "Saída", "-10 kg"; "O saldo de Filé mignon passa de 35,5 kg para 45,5 kg." |
| 06 | `components/ReversalDialog.test.ts` | Entrada de 10 kg com saldo atual 5,5 kg | Texto de saldo insuficiente; "Confirmar estorno" desabilitado |
| 07 | `components/ReversalDialog.test.ts` | Enviar sem justificativa e sem senha | Mensagens nos dois campos; nada enviado |
| 08 | `components/ReversalDialog.test.ts` | Fechar e abrir de novo | Campos vazios |
| 09 | `composables/useReverseMovement.test.ts` | Sucesso | `reverseMovement` chamado com `{ password, reason }` aparado; `invalidateQueries({ queryKey: ['inventory'] })` |
| 10 | `composables/useReverseMovement.test.ts` | `INVALID_PASSWORD` | Erro "Senha incorreta." no campo Senha; senha limpa; justificativa mantida |
| 11 | `composables/useReverseMovement.test.ts` | `MOVEMENT_ALREADY_REVERSED` e `MOVEMENT_NOT_FOUND` | Pede o fechamento e o aviso correspondente; lista invalidada |
| 12 | `composables/useReverseMovement.test.ts` | `INSUFFICIENT_STOCK`, `ITEM_INACTIVE`, rede | Alertas da §5 |
| 13 | `views/MovementsView.test.ts` | Estorno com sucesso pelo menu | Diálogo fecha; aviso "Estorno de MV-… registrado." |
