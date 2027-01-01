# Dashboard 12 — Gráfico de pratos

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`features/dashboard`) |
| Dependências | [Dashboard 09](./SPEC-09-FRONT-PAGE-NUMBERS-STOCK-DASHBOARD.md) |
| Bloqueia     | — |
| Referência   | [Especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.3; decisão B do [índice](../README.md) §3; Figma [14-1 · Mouse e toque](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2233-9275), 1, 4, 5 e 13 |

> **Revisão 1 (2026-12-31, implementação):** arquivos de apoio além dos da §3: `components/SizeLegend.vue`, `utils/dish.ts` (textos e destino de um prato) e `HEALTH_COLORS` em `constants.ts`. No celular, as bolinhas usam os tamanhos menores (5 e 15) e a marca de 40% some quando encosta na de 35%, como nos frames 13 e 14-1; com a faixa "+ de 50%", a marca de 50% dá lugar a ela, como no frame 4. Pelo teclado, cada prato aparece sozinho, mesmo em ponto com vários, para o `Enter` ter um destino só. `/cmv` com erro não esconde os pratos, que vêm de outra rota. "Ver todos os pratos" e "Ver quais" só aparecem quando a rota existir (Dashboard 15).

> **Revisão 2 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** itens 19 e 20. A bolinha fica inteira dentro dos eixos: custo ou CMV % perto de zero não cobre mais o "R$ 0". Links com área de toque maior, sem mudar o visual (`components/tap-area.ts`, item 19).

---

## 1. Objetivo

Ver de uma vez quais pratos custam caro para o preço que têm e quais mais vendem. À direita estão os que pesam; bolinha maior é prato que sai mais.

## 2. Escopo

**Dentro do escopo:** o cartão "Pratos", a dica, a lista do mesmo ponto e o toque no celular.
**Fora do escopo:** a página com todos os pratos (15).

## 3. Arquivos afetados (`frontend/src/features/dashboard/`)

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/DishesBlock.vue`, `components/DishesChart.vue`, `components/DishTip.vue` | criar | §4 e §5 |
| `charts/dishes-plot.ts`, `charts/scale.ts` | criar | §4.1; `niceStep`, usado também na 14 |
| `views/DashboardView.vue` | alterar | A seção |
| `*.test.ts`, stories, `README.md` | criar / alterar | — |

## 4. Cartão

Título "Pratos". Subtítulo:

| `source` | Texto |
|----------|-------|
| `sales`, todos os ciclos | "Todos os pratos ativos" |
| `sales`, parte dos ciclos | "Todos os pratos ativos, com vendas de 1 de 2 ciclos" (**a aprovar**) |
| `recipes` | "Todos os pratos ativos, com os valores das fichas de hoje" |

À direita, só com vendas, dois círculos e "Tamanho: quantidade vendida" (no celular, embaixo do gráfico). Nas telas sem CMV, a seção é "Pratos — O custo de cada prato e quanto ele pesa no preço"; com CMV, o cartão fica em "O que pesou", depois dos grupos.

Rodapé: "Ver todos os pratos ›" e, quando há pratos fora, "3 pratos fora do gráfico, sem custo ou sem preço próprio." com "Ver quais ›" (`painel-pratos` com `?fora=1`). Um só: "1 prato fora do gráfico, …".

### 4.1. Desenho (`dishes-plot.ts`)

SVG de 918×322 no computador, com a largura medida; área do gráfico de x = 46 a 910 e y = 30 a 320.

| Parte | Regra |
|-------|-------|
| Eixo horizontal | CMV % de 10% a 50%: 21,6 px por ponto. Marcas em 10, 20, 28, 35, 40 e 50. Menos de 10% fica na borda |
| Faixa "+ de 50%" | Só quando há prato acima de 50%: os últimos 64 px, com linha tracejada; a bolinha fica no centro dela |
| Eixo vertical | Custo em R$, de 0 (y = 302) ao topo (y = 30). Passo: o menor da série 1, 2, 5 (0,1 · 0,2 · 0,5 · 1 · 2 · 5 · 10 · 20…) que dê até 6 divisões. Maior custo R$ 44 → de 10 em 10, até 50; R$ 112 → de 20 em 20, até 120 |
| Faixas no alto | 24 px: "Lucrativo · abaixo de 28%", "Equilibrado · 28% a 35%", "Alerta · acima de 35%". Com menos de 145 px, só o nome; no celular, "Lucrativo", "Equil." e "Alerta". Fundo de cada área na cor da faixa a 60% |
| Bolinha | Cor pelo `health` da API; contorno branco de 1,5 px; opacidade de 92%. As maiores são desenhadas primeiro |
| Tamanho com vendas | Área proporcional à quantidade: raio = √(6,5² + (21² − 6,5²) × vendidos ÷ maior). Com mais de 50 pratos, 5 e 15. Conferência: 312 → 21; 148 → 15,2 |
| Tamanho sem vendas | Raio fixo de 6,5 (5 com mais de 50) |

Rótulos: "Custo de um prato, em R$" acima; "CMV % do prato" embaixo, à direita. No celular, 280 px de altura e eixo vertical sem "R$".

## 5. Dica e toque

- **Mouse:** a bolinha mais próxima do ponteiro, até 12 px além da borda, ganha anel escuro e a dica: nome, "Custo R$ 21,50 · CMV 34,7%" e "312 vendidos". Sem vendas, sem a última linha. Com `estimated`, "Custo estimado pela ficha de hoje" (**a aprovar**).
- **Mesmo ponto:** bolinhas cujos centros ficam a até 8 px da escolhida viram lista: "4 pratos neste ponto", até 5 com nome, custo e CMV %, e "mais 3".
- A dica fica ao lado da bolinha e muda de lado perto da borda. Nunca sai do cartão.
- **Clique:** abre a ficha técnica (`dish`) ou o insumo (`resale`). Em ponto com lista, o clique fixa a lista, e cada nome é um link.
- **Celular e tablet (toque):** o prato tocado aparece num cartão embaixo do gráfico, com `ChevronRight` que leva à ficha; com vários, a lista ali mesmo. Tocar fora limpa.
- **Teclado e leitor de tela:** o gráfico é um ponto de parada só (`role="application"`, "Gráfico de pratos. Use as setas para andar pelos pratos."). ← e → andam pelos pratos na ordem do CMV %, a dica acompanha e é lida; `Enter` abre; `Esc` sai. Quem prefere tabela tem "Ver todos os pratos".

Sem nenhum prato com custo e preço: "Nenhum prato com custo e preço para mostrar." (**a aprovar**), com o rodapé.

## 6. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | A cor e a faixa vêm do `health` da API, a mesma régua da ficha técnica. A tela não compara com 28 e 35 |
| D2 | Área proporcional às vendas, e não o raio: com o raio, o dobro das vendas pareceria o quádruplo |
| D3 | O limite do gráfico é o da API (`dishes_total`). Se ela cortar, o rodapé diz "Mostrando 200 de 240 pratos." (**a aprovar**) |

## 7. Critérios de aceite

- [x] Os pratos do exemplo nas posições do frame 1 e os quatro casos do 14-1.
- [x] 80 pratos com alguns acima de 50% (frame 4).
- [x] Todo prato do gráfico pode ser alcançado e aberto pelo teclado.
- [x] Em 390 px, tocar mostra o prato embaixo, sem a dica cobrir o dedo.

## 8. Casos de teste

**`charts/scale.test.ts`**
1. 44 → passo 10, topo 50; 112 → 20 e 120; 0,80 → passo 0,2, topo 0,8; 0 → sem erro.

**`charts/dishes-plot.test.ts`**
2. 28% → x 434,8; 35% → 586; R$ 0 → y 302; R$ 10 → 247,6 (escala do frame 1).
3. Raio de 312 e 148 vendidos, mínimo, sem vendas e com 51 pratos.
4. 8% na borda; 62% no centro da faixa "+ de 50%"; sem nenhum acima, sem a faixa.
5. Vizinhos a até 8 px; ordem de desenho das maiores para as menores.

**`DishesBlock.test.ts`**
6. Subtítulo de cada `source`; "vendas de 1 de 2 ciclos"; legenda do tamanho só com vendas.
7. Rodapé: "3 pratos", "1 prato" e nenhum; "Ver quais" com `fora=1`.
8. Lista vazia: a frase, com o rodapé.

**`DishesChart.test.ts`**
9. Mouse: dica com e sem vendas, estimado; quatro no mesmo ponto; sete: "mais 2".
10. Clique num prato e num item de revenda: os destinos certos.
11. `usePhone`: o cartão embaixo, sem dica.
12. Setas, `Enter` e `Esc`.
