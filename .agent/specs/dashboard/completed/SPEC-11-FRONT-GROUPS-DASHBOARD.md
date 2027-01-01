# Dashboard 11 — O que pesou: grupos e insumos

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`features/dashboard`) |
| Dependências | [Dashboard 09](./SPEC-09-FRONT-PAGE-NUMBERS-STOCK-DASHBOARD.md) |
| Bloqueia     | [Dashboard 15](./SPEC-15-FRONT-LIST-PAGES-DASHBOARD.md) (usa `flowText`) |
| Referência   | [Especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.1; Figma 1, 4, 13 e [14](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2233-8538) (grupo aberto, CMV negativo, ajuste de custo) |

> **Revisão 1 (2026-12-31, implementação):** arquivos de apoio além dos da §3: `components/GroupSumRow.vue` (as linhas que não abrem) e `components/group-grid.ts` (as colunas). Um só grupo em `others` vira "Outro grupo". Insumo de Preparos com CMV negativo mostra a conta, sem o aviso, como o grupo. O valor nunca se separa do "R$" na quebra de linha. No celular, a coluna da seta vale para todas as linhas, para os percentuais ficarem alinhados. Os links para `painel-insumos` só aparecem quando a rota existir (Dashboard 15).

> **Revisão 2 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** itens 8, 9, 11 e 19. A partir de 1280 px a coluna CMV tem 104 px, e o valor nunca quebra. No celular, a conta do Total, de "Outros" e dos grupos fora do CMV ocupa a largura toda, como nas outras linhas. Nenhuma linha da conta começa com "·". Na barra, a parte que saiu tem no mínimo 6 px. Links com área de toque maior, sem mudar o visual (`components/tap-area.ts`, item 19).

---

## 1. Objetivo

Mostrar quais grupos concentraram o CMV, com a conta de cada um à vista, e abrir um grupo para ver os insumos que mais pesaram.

## 2. Escopo

**Dentro do escopo:** o cartão "Grupos e insumos", com o grupo aberto.
**Fora do escopo:** a página com todos os insumos (15) e Pratos (12), que fica na mesma seção.

## 3. Arquivos afetados (`frontend/src/features/dashboard/`)

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/GroupsBlock.vue` | criar | Cartão, cabeçalho, linhas, total e rodapé |
| `components/GroupRow.vue`, `components/GroupItems.vue` | criar | §4 e §5 |
| `components/FlowBar.vue` | criar | §4.2 |
| `utils/flow-text.ts` | criar | `flowText(flow, kind)` (§4.1) |
| `views/DashboardView.vue` | alterar | A seção |
| `*.test.ts`, stories, `README.md` | criar / alterar | — |

## 4. Cartão

Seção "O que pesou — Os grupos que concentraram o CMV e o custo de cada prato". Título "Grupos e insumos" com a legenda "Saiu do estoque (CMV)" (cheia) e "Estoque final" (contorno), em cinza. Colunas de 190, livre, 92 e 78 px, com 16 px de vão: GRUPO, SAÍDA E ESTOQUE FINAL, CMV, % DO CMV.

| Linha | Conteúdo |
|-------|----------|
| Grupo (`in_block`), na ordem da API | Seta, cor, nome; barra e conta; CMV; % |
| "Outros 5 grupos" (`others`) | "De menor CMV"; CMV; %. Sem seta, cor ou barra. Antes de Preparos |
| Preparos | A conta dos preparos e "No CMV entra só a variação do estoque." |
| Total | "Estoque inicial R$ 20.200 + compras R$ 43.400 − estoque final R$ 20.500"; CMV; "100%" |
| Fora do CMV | Um grupo: o nome. Vários: "3 grupos". "Fora do CMV. Só as compras: R$ 2.300"; "—" nas duas colunas |

Rodapé: "Ver todos os grupos e insumos ›" (`painel-insumos`, com o período).

### 4.1. A conta (`flowText`)

"Estoque inicial R$ 7.700 + compras R$ 19.400 · estoque final R$ 7.400". Entre as compras e o estoque final entram, só quando diferentes de zero:

| Campo | Texto |
|-------|-------|
| `cost_adjustments_value` | "+ ajuste de custo R$ 300" |
| `initial_balance_value` | "+ saldo inicial R$ 500" * |
| `outside_change_value` | "+ mudança em ciclos fora dos dados R$ 200" * |

\* Sem frame: **textos a aprovar**. Valor negativo troca o sinal: "− ajuste de custo R$ 300".

Preparos: "Estoque inicial R$ 1.300 + produzido R$ 9.100 − saiu R$ 9.300 · estoque final R$ 1.100". No Total, "·" vira "−", porque ali a frase é a conta do CMV.

CMV negativo acrescenta, em âmbar e semibold: "Contou mais do que deveria haver. Revise a contagem." Preparos não recebe o aviso: neles o negativo é normal.

### 4.2. Barra (`FlowBar`)

14 px de altura, até 448 px. Parte cheia = CMV; contorno de 2 px = estoque final; largura = `(CMV + estoque final) ÷ maior soma do cartão × 448`. Com o frame 1: Carnes 448 px (326 cheia), Bebidas 193, Preparos 22. CMV negativo: só o contorno do estoque final. `aria-hidden`: a conta está escrita embaixo.

## 5. Grupo aberto

Clicar na linha abre os 5 insumos de maior CMV (`/items`, com `group_id` e `page_size=5`) em fundo cinza: nome (link para o insumo), a mesma conta em 12 px, CMV e %. Insumo com CMV negativo mostra só o aviso no lugar da conta. Embaixo, "Ver os 18 insumos ›" (`meta.total_items`), que abre a página já filtrada pelo grupo; com 5 ou menos, o link some.

Vários grupos podem ficar abertos. Trocar de período fecha todos. Carregando: cinco linhas de esqueleto. Erro: "Não foi possível carregar os insumos." e "Tentar novamente", só no grupo (**a aprovar**). A linha inteira é clicável; quem abre no teclado é o botão da seta, com `aria-expanded` e o nome "Ver insumos de Carnes".

**Celular e tablet estreito (abaixo de 768 px):** sem cabeçalho nem seta de coluna. Cada grupo vira bloco: cor, nome, CMV e % na primeira linha; barra na largura toda; conta embaixo. O toque abre os insumos do mesmo jeito.

## 6. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A API manda tudo pronto, inclusive quem está no bloco e a soma dos outros |
| D2 | No celular o grupo também abre, embora o frame não mostre a seta. Ela fica à direita do % |
| D3 | Uma palavra só para cada coisa: sempre "Estoque inicial" e "estoque final" |

## 7. Critérios de aceite

- [x] A tabela do exemplo de novembro, com Total e Limpeza.
- [x] Mais de 6 grupos: 5, "Outros N grupos" e Preparos.
- [x] O grupo aberto, o CMV negativo e o ajuste de custo do frame 14.
- [x] Nada estoura a largura em 390 px com nome de 80 caracteres.

## 8. Casos de teste

**`utils/flow-text.test.ts`**
1. Conta comum, com ajuste positivo e negativo, saldo inicial e ciclo fora.
2. Preparos e Total.

**`FlowBar.test.ts`**
3. Larguras do frame 1 (tolerância de 1 px); negativo só com contorno; zero sem barra.

**`GroupsBlock.test.ts`**
4. Ordem das linhas com "Outros 5 grupos" e Preparos; "100%" no Total.
5. Fora do CMV: um grupo com nome; três, "3 grupos"; nenhum, sem linha.
6. CMV negativo com o aviso; Preparos negativo sem ele.

**`GroupItems.test.ts`**
7. Só busca ao abrir, com o grupo e 5 linhas; "Ver os 18 insumos ›" com o filtro na URL.
8. 4 insumos: sem o link. Insumo negativo: só o aviso.
9. Erro no grupo não fecha o cartão; tentar de novo refaz a busca.
10. `aria-expanded` e nome do botão; trocar de período fecha.
