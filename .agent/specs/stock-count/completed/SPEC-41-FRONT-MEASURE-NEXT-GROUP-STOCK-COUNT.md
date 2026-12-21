# Stock-Count 41 — Próximo grupo na medição e "Categorias" vira "Grupos"

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-19) |
| Camada       | Frontend (`stock-count`) |
| Dependências | Stock-Count 40, UI-18 |
| Bloqueia     | — |
| Referência   | Pedido do usuário (2026-12-19): o botão no fim de cada grupo leva ao próximo grupo quando o grupo todo estiver concluído (primário), e mais um botão para voltar (alternativo); a seção "Categorias" vira "Grupos" na contagem em andamento |

---

## 1. Objetivo

No fim da tela de medição de um grupo, "Próximo grupo" (primário) abre quando todos os insumos do grupo estão contados ou excluídos; "Voltar ao progresso" (secundário) é a alternativa. A seção "Categorias" da tela de progresso passa a se chamar "Grupos".

## 2. Escopo

**Dentro do escopo**
- `groupDone` e `groupAfter` em `utils/measurement.ts`.
- `MeasureView`: `BaseActionBar` com "Voltar ao progresso" à esquerda, "N itens neste grupo" (e "N itens pendentes para concluir este grupo") no meio e "Próximo grupo" à direita.
- Último grupo, ou contagem sem grupos: só "Voltar ao progresso", que vira primário quando o grupo está concluído.
- Contagem que não se edita aqui (leitura): "Próximo grupo" é só um link, sem esperar o grupo.
- Navegar para outro grupo com medição não salva pergunta antes (`onBeforeRouteUpdate`).
- Texto: "Categorias" para "Grupos"; "nesta categoria" para "neste grupo"; "de qualquer categoria" para "de qualquer grupo".

**Fora do escopo**
- As abas "Categorias" da escolha do escopo da contagem nova (`SelectionScopeTabs`) e o filtro do `AddItemsDialog`: são outra coisa (categoria de insumo).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/stock-count/utils/measurement.ts, measurement.test.ts` | alterar | `groupDone`, `groupAfter`; casos 01 a 03 |
| `frontend/src/features/stock-count/views/MeasureView.vue, MeasureView.test.ts` | alterar | Rodapé, guarda de rota; casos 40 a 46 |
| `frontend/src/features/stock-count/views/ExecutionProgressView.vue, ExecutionProgressView.test.ts` | alterar | Título "Grupos" |

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | "Próximo" é o seguinte na ordem da posição, não "o próximo aberto" | Segue a lista que o usuário vê; o "Continuar em ..." da progressão já cobre o próximo aberto |
| D2 | Grupo vazio conta como concluído | Não há o que contar |
| D3 | "Próximo grupo" fica visível e desabilitado enquanto há pendência | Mostra o caminho e quantos itens faltam, em vez de sumir |
| D4 | Sem mudar a URL de filtros | A navegação não leva `aba` nem `busca` para o grupo seguinte |

## 9. Critérios de aceite

- [x] Casos de teste abaixo passando
- [x] `vue-tsc`, lint e a suíte completa do frontend rodados uma vez, no fim
- [ ] Verificação no navegador a 375 px e a 1280 px (skill `verify`): **não feita nesta sessão**

## 10. Casos de teste

01. `groupDone`: contado ou excluído completa; grupo vazio completo.
02. `groupAfter`: segue a posição.
03. `groupAfter`: último grupo e grupo fora da lista dão `null`.
04. Medição: com pendência, "Próximo grupo" desabilitado e o aviso de quantos faltam (caso 40).
05. Medição: concluído, abre o grupo seguinte e limpa a query (41).
06. Medição: segue a posição, não a ordem da lista (42).
07. Medição: "Voltar ao progresso" volta (43).
08. Último grupo: só o voltar, primário se concluído (44).
09. Leitura: não bloqueia (45).
10. Medição não salva: pergunta antes de trocar de grupo (46).
11. Progressão: título "Grupos" (no caso 32).
