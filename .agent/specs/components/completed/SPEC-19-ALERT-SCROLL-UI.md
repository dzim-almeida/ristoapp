# UI 19 — O aviso de erro rola a página até aparecer

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (`shared/components/BaseAlert`) |
| Dependências | UI-01 (`BaseAlert`) |
| Bloqueia     | — |
| Referência   | Pedido do usuário (2026-12-19): "quando dá algum erro a tela não sobe para mostrar o aviso no início da página" |

---

## 1. Objetivo

Um `BaseAlert` de erro (`tone="danger"` com `live`) que aparece fora da vista, por exemplo no topo de um formulário longo já rolado, leva a página até ele. Um único ponto cobre as ~120 telas que usam o aviso, sem ajuste por tela.

## 2. Escopo

**Dentro do escopo**
- `BaseAlert` rola até o aviso ao montar e quando o texto muda (`scrollIntoView({ block: "start" })`, `scroll-mt-20` para parar sob o cabeçalho de 64 px).
- Não rola se o aviso já está inteiro na janela, abaixo do cabeçalho.
- `prefers-reduced-motion` usa rolagem imediata.
- Prop `scroll` (padrão `true`) para desligar.

**Fora do escopo**
- Mover o foco para o aviso (o `role="alert"` já o anuncia).
- Avisos dentro de diálogos (`role="dialog"`/`"alertdialog"`): a página atrás não se move.
- Os `window.scrollTo({ top: 0 })` que Novo insumo, Trocar unidade e Ficha técnica já faziam ficam como estão.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/shared/components/BaseAlert/BaseAlert.vue` | alterar | Prop `scroll`, `reveal()` em `onMounted` e `onUpdated`, classe `scroll-mt-20` |
| `frontend/src/shared/components/BaseAlert/BaseAlert.test.ts` | alterar | Casos 11 a 17 |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Rola só o aviso `danger` + `live` | Os outros tons informam, não interrompem; o `danger` é o que pede ação |
| D2 | Só rola quando o aviso não está visível | Evita a página pular quando o erro já está na tela |
| D3 | Compara o texto, não só a montagem | Um segundo erro com a mesma instância do aviso também leva a página até ele; o mesmo texto não repete |

## 9. Critérios de aceite

- [x] Casos de teste abaixo passando
- [x] `vue-tsc`, lint e a suíte completa do frontend rodados uma vez, no fim
- [ ] Verificação no navegador a 375 px e a 1280 px (skill `verify`): **não feita nesta sessão**

## 10. Casos de teste

01. Aviso fora da vista rola com `block: "start"`.
02. Aviso na vista não rola.
03. Aviso atrás do cabeçalho (top < 64) rola.
04. Tons que não são `danger` + `live` não rolam.
05. `scroll=false` desliga.
06. Texto novo rola de novo; outra mudança não.
07. Dentro de diálogo não rola.
