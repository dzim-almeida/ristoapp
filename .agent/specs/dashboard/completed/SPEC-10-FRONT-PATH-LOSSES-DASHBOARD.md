# Dashboard 10 — Onde foi gasto: CMV por caminho e perdas por causa

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`features/dashboard`) |
| Dependências | [Dashboard 09](./SPEC-09-FRONT-PAGE-NUMBERS-STOCK-DASHBOARD.md) |
| Bloqueia     | — |
| Referência   | [Especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.2; Figma [14-2 · Computador e tablet](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2211-2607), [14-3 · Celular](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2215-2607), [6-1](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2234-4834), 14 (negativo) |

> **Revisão 1 (2026-12-31, implementação):** o total dos cartões virou `components/BlockTotal.vue`. Com total zero, "0 causas" não aparece. Dois ou mais lançamentos que cruzam usam o texto do "outro motivo", porque o aprovado fala de um só. O motivo mostrado em Vendas é o primeiro de `reasons`, o mesmo do aviso da página. O total e o título ficam lado a lado no celular, com o título em duas linhas (frame 14-3). O link foi conferido no app: abre Movimentações com tipo, período e datas. Limite: Movimentações filtra pela data de gravação e o Painel pela data do fato; elas só diferem em lançamento retroativo.

> **Revisão 2 (2026-12-31, Dashboard 15):** as causas de "Perdas por causa" ficam em três colunas pela largura do cartão (896 px), e não da janela: com 1024 px e o menu aberto, "Sem causa informada" quebrava em duas linhas.

> **Revisão 3 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 19: "Ver perdas em Movimentações" com área de toque maior, sem mudar o visual (`components/tap-area.ts`, item 19).

---

## 1. Objetivo

Mostrar por onde o CMV saiu do estoque (vendas, produção, perdas e o que ninguém explicou) e do que são feitas as perdas.

## 2. Escopo

**Dentro do escopo:** os dois cartões de "Onde foi gasto" e a seção "Perdas" das telas sem CMV.
**Fora do escopo:** lista de perdas, que é de Movimentações.

## 3. Arquivos afetados (`frontend/src/features/dashboard/`)

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/PathBlock.vue`, `components/PathFlow.vue` | criar | §4 |
| `components/ShareBar.vue` | criar | Barra dividida em partes, usada pelas perdas e pelo caminho no celular |
| `components/HatchPattern.vue` | criar | Hachura: listras a 45°, 4 px cheias e 4 px brancas |
| `components/LossesBlock.vue` | criar | §5 |
| `charts/flow.ts`, `utils/path.ts` | criar | §4.2 e §4.1 |
| `views/DashboardView.vue` | alterar | As seções |
| `*.test.ts`, stories, `README.md` | criar / alterar | — |

## 4. CMV do período por caminho

Seção "Onde foi gasto — Por onde o CMV do período saiu do estoque, e quanto foi perda". Cartão com o título, `path.total` à direita (22/28) e as linhas.

### 4.1. Linhas

| Linha | Texto de apoio | Valor |
|-------|----------------|-------|
| Vendas | "Insumos que vão direto ao prato e itens de revenda, pelas fichas" | `path.sales` |
| Produção | "Preparos da cozinha que saíram do estoque" | `production` |
| Perdas registradas | "Com ou sem causa informada" | `losses` |
| Ajustes e outras saídas (só se diferente de zero) | "Ajustes de estoque e saídas por outros motivos" | `adjustments` |
| Não explicado | "O resto: porção maior, ficha desatualizada ou saída não registrada". Negativo: "Saiu menos do que o registrado. Revise as fichas e a contagem" | `unexplained` |

Com `path.sales` nulo, a última linha é **"Saída sem registro"**, "Saiu do estoque sem venda, preparo ou perda registrada" (negativa, o mesmo apoio do Não explicado), e a de Vendas fica apagada, sem faixa:

| `sales.status` | Valor | Apoio |
|----------------|-------|-------|
| `never_posted` | "Não lançadas" | 'O que saiu pelas vendas fica em "Saída sem registro"' |
| `incomplete`, faltam dias | "Incompletas" | 'Faltam vendas de 4 dias. O que saiu por elas fica em "Saída sem registro"' |
| `incomplete`, lançamento cruza | "Incompletas" | 'Um lançamento cobre dois períodos. O que saiu pelas vendas fica em "Saída sem registro"' |
| `incomplete`, outro motivo * | "Incompletas" | 'As vendas do período estão incompletas. O que saiu por elas fica em "Saída sem registro"' |
| `off` * | "Não comparadas" | 'A comparação com vendas está desligada. O que saiu por elas fica em "Saída sem registro"' |

\* Sem frame: **textos a aprovar**.

### 4.2. Desenho (`flow.ts`)

SVG de 230 px de largura: reta de 16 px, curva de 204 px e reta de 10 px. Todas as medidas saem dos valores positivos:

- Faixa: `valor ÷ soma dos positivos × 232 px`, mínimo de 2 px.
- Altura da linha: o maior entre 58 px e a faixa + 18 px. A altura do SVG é a soma das linhas, e não há vão entre elas.
- À esquerda, as faixas ficam empilhadas e centradas na altura; à direita, cada uma centrada na sua linha.

Conferência com o frame 1: 29.600 de 43.100 = 159,3 px, linha de 177,3; 9.300 = 50,1 px, linha de 68,1; altura total 361,4; a pilha começa em y = 64,7.

"Não explicado" e "Saída sem registro" são hachurados. Linha negativa ou zerada não tem faixa. O SVG é `aria-hidden`; as linhas são uma lista com nome, apoio e valor.

**Celular (abaixo de 640 px):** o fluxo vira a `ShareBar` (20 px de altura, vão de 2 px) e as linhas ganham um quadrado de 12 px com a cor, separadas por divisória. Vendas sem valor tem quadrado cinza e não entra na barra.

## 5. Perdas por causa

Cartão "Perdas por causa — Perdas registradas no período", com `losses.total` e "6 causas" à direita. `ShareBar` de 16 px, legenda em três colunas (duas no tablet, uma no celular), com bolinha, nome e valor, na ordem da API.

Rodapé: "Ver perdas em Movimentações ›" e "Cores identificam causas, não gravidade.". O link leva a `movimentacoes` com `tipo=descarte&periodo=personalizado&de=<start_day>&ate=<end_day>`. Sem `start_day` (`no_count`), `de=2000-01-01`.

- Nas telas `open`, `first_count` e `no_count`, a seção é "Perdas — O que foi registrado como perda até agora", só com este cartão.
- Total zero: "Nenhuma perda registrada no período." no lugar da barra e da legenda (**a aprovar**); o rodapé continua, sem a nota das cores.
- Causa desconhecida: "Outra causa", na cor cinza.

## 6. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A escala usa a soma dos valores positivos. Com "Não explicado" negativo, a pilha à esquerda continua com 232 px |
| D2 | Faixa mínima de 2 px, para uma perda pequena não sumir |
| D3 | O link das perdas mostra todos os grupos, inclusive os fora do CMV. A diferença existe só quando há perda de Limpeza, por exemplo ([índice](../README.md) §4.1) |

## 7. Critérios de aceite

- [x] Os três casos do frame 14-2 e do 14-3, e o "Não explicado negativo" do 14, iguais ao desenho.
- [x] As linhas somam o total com e sem vendas (os números da API, sem conta na tela).
- [x] Vendas incompletas nunca mostram valor em Vendas.
- [x] O link abre Movimentações já filtrada, com as datas do período.

## 8. Casos de teste

**`charts/flow.test.ts`**
1. As medidas da §4.2, com tolerância de 0,1.
2. Com ajustes (frame 4): cinco faixas. Negativo: sem faixa, e as outras somam 232 px.
3. Tudo zero: nenhuma faixa, linhas de 58 px, sem divisão por zero.

**`utils/path.test.ts`**
4. Linhas com vendas, sem vendas e em cada `status` da §4.1.
5. Ajustes zero some; negativo aparece com "−R$".

**`PathBlock.test.ts`**
6. Computador: o fluxo e a lista. `usePhone`: a barra e os quadrados.
7. "Não lançadas" sem faixa; a última linha é "Saída sem registro".

**`LossesBlock.test.ts`**
8. Barra com seis partes, legenda na ordem, "6 causas"; uma causa: "1 causa".
9. `expired` "Vencida"; causa desconhecida: "Outra causa".
10. Destino do link com as datas e, sem `start_day`, desde 2000.
11. Total zero: a frase, sem barra.
