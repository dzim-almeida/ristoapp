# Stock-Count 40 — Barra de ações nas telas de contagem

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (`stock-count`) |
| Dependências | UI-18 |
| Bloqueia     | Stock-Count 41 |
| Referência   | Pedido do usuário (2026-12-19) |

---

## 1. Objetivo

As cinco barras da contagem (fixas só no celular, `static` no desktop) viram a `BaseActionBar`, que flutua em todas as larguras.

## 2. Escopo

**Dentro do escopo**
- `GroupFormView` e `RoutineFormView`: Cancelar e salvar; a contagem de insumos no meio (grupo).
- `AdHocView`: Cancelar (fora do celular), a contagem, Salvar rascunho e Iniciar contagem.
- `ReviewView`: a dica da validação e "Validar e baixar" / "Pedir recontagem".
- `ExecutionProgressView`: a ação primária deixa o cabeçalho e vai para a barra do fim da página: Iniciar contagem, Enviar contagem (com "Faltam N insumos"), Conferir contagem ou Ver resultado; o rodapé "Enviar contagem" some.

**Fora do escopo**
- `data-part` (`form-actions`, `primary-action`, `selected-count`, `mobile-count`, `validate-hint`, `submit-missing`, `primary-hint`) mantidos.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/stock-count/views/GroupFormView.vue, RoutineFormView.vue, AdHocView.vue, ReviewView.vue, ExecutionProgressView.vue` | alterar | `BaseActionBar` |
| `frontend/src/features/stock-count/views/ExecutionProgressView.test.ts` | alterar | Caso 47 |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | No desktop a barra também flutua | Aceito pelo usuário ao incluir a Contagem; antes só flutuava no celular |
| D2 | A ação primária da progressão sai do cabeçalho | Uma barra só no fim da página, no lugar do botão do cabeçalho e do rodapé |

## 9. Critérios de aceite

- [x] Casos de teste abaixo passando
- [x] `vue-tsc`, lint e a suíte completa do frontend rodados uma vez, no fim
- [ ] Verificação no navegador a 375 px e a 1280 px (skill `verify`): **não feita nesta sessão**

## 10. Casos de teste

01. Caso 47: a barra tem `sticky`, mostra o que falta e só a ação primária; o cabeçalho não a tem mais.
