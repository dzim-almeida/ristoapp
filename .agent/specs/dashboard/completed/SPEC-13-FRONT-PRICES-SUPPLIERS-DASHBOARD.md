# Dashboard 13 — Por que encareceu: preço dos insumos e fornecedores

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`features/dashboard`) |
| Dependências | [Dashboard 09](./SPEC-09-FRONT-PAGE-NUMBERS-STOCK-DASHBOARD.md) |
| Bloqueia     | [Dashboard 15](./SPEC-15-FRONT-LIST-PAGES-DASHBOARD.md) (usa os textos de comparação e de preço) |
| Referência   | [Especificação](../../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §4.4 e §4.5; Figma 1, 3, 4, 7 a 9, 13 e [14](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2233-8538) (preço que baixou) |

> **Revisão 1 (2026-12-31, implementação):** a largura do cartão, e não a da tela, decide se o anel fica em cima ou ao lado da legenda: em 1024 px, com o menu aberto, os nomes não caberiam ao lado. Empilhado, o anel tem 172 px, como no frame 13, com a espessura na mesma proporção. O total do anel só diminui com mais de 10 caracteres, porque o frame 4 mantém "R$ 216.200" no tamanho normal. O passo das linhas de preço é de 69 px no computador e de 76 no tablet e no celular, como nos frames 12 e 13; no frame 14 é de 76 também no computador (aqui, 69). "Outros 1" virou "Outro fornecedor". Os testes e as stories ganharam os cinco preços do frame 1 em `test-support/fixtures.ts`.

> **Revisão 2 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 2: com um insumo só e mais de um fornecedor acima do menor preço, a frase da §5.3 é "Mais de um fornecedor cobrou acima do menor preço em Muçarela: R$ 36,00/kg, de Distribuidora Norte.", porque o valor do título é de todos eles.

> **Revisão 3 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 3: sem linhas, "Nenhuma diferença de preço para mostrar. Só entram insumos comprados antes e agora, por preços diferentes.", no cartão e na lista. O texto anterior era falso sem compra anterior.

> **Revisão 4 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** itens 12 e 19. Com menos de cinco linhas, no computador, "Preço dos insumos" distribui as linhas na altura do cartão, que continua igual à de Fornecedores. Links com área de toque maior, sem mudar o visual (`components/tap-area.ts`, item 19); o nome do fornecedor vai até os 28 px da linha.

---

## 1. Objetivo

Mostrar os insumos cuja mudança de preço mais custou (ou economizou) dinheiro, de quem o restaurante mais compra e quanto pagou acima do menor preço.

## 2. Escopo

**Dentro do escopo:** os dois cartões de "Por que encareceu".
**Fora do escopo:** as páginas "Ver todos" (15).

## 3. Arquivos afetados (`frontend/src/features/dashboard/`)

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/PricesBlock.vue`, `components/PriceRow.vue` | criar | §4 |
| `components/SuppliersBlock.vue`, `components/SupplierRing.vue` | criar | §5 |
| `charts/ring.ts` | criar | §5.1 |
| `utils/prices.ts`, `utils/suppliers.ts` | criar | Textos |
| `views/DashboardView.vue` | alterar | A seção |
| `*.test.ts`, stories, `README.md` | criar / alterar | — |

Seção "Por que encareceu — Os insumos que mudaram de preço e de quem o restaurante mais comprou". Dois cartões lado a lado, com a mesma altura e 16 px de vão; abaixo de 1024 px, um sobre o outro.

## 4. Preço dos insumos

Subtítulo por `comparison.kind`, sempre com ", maior diferença primeiro" quando há comparação com um período:

| Situação | Texto |
|----------|-------|
| `previous_period`, um mês | "Comparado com outubro, maior diferença primeiro" |
| Três meses | "Comparado com junho a agosto, …" |
| Ano | "Comparado com 2025, …" |
| Um ciclo / N ciclos | "Comparado com o ciclo anterior, …" / "Comparado com os 3 ciclos anteriores, …" |
| `last_cycle` | "Comparado com o último ciclo, …" |
| `last_purchase` | "Comparado com a última compra antes de 03/12" |
| `previous_purchase` | "Comparado com a compra anterior" |

Cada linha (58 px, passo de 69): nome (link para o insumo), selo com seta e "8,1%", "R$ 420,00 a mais"; barra de 8 px, proporcional à maior diferença do cartão, sem sinal; e "R$ 62,00 → R$ 67,00 por kg". Com `previous_date`: "Última compra em 12/09 · R$ 5,90 → R$ 6,70 por kg".

Subiu: selo `danger`, `ArrowUp`, barra vermelha, "a mais". Baixou: selo `success`, `ArrowDown`, barra verde, "a menos". O selo tem nome acessível: "Subiu 8,1%" ou "Baixou 9,6%". A unidade é a de exibição da API ("por kg", "por L", "por un").

Rodapé: "Ver todos os preços ›". Sem linhas: "Nenhum insumo mudou de preço no período." (**a aprovar**), e o rodapé some.

## 5. Fornecedores

Subtítulo "Compras recebidas por fornecedor".

### 5.1. Anel (`ring.ts`)

156×156 px, 26 px de espessura, 2 px brancos entre as partes. Começa no alto e segue o relógio: os 5 maiores, "Outros" e "Sem fornecedor". No centro, o total (reais inteiros; com mais de 9 caracteres, letra menor) e "compras recebidas". Fatia mínima de 3°, para uma compra pequena não sumir. Uma parte só: círculo inteiro. `aria-hidden`.

### 5.2. Legenda

Linhas de 28 px: cor, nome (link para o fornecedor), valor e %. "Outros 3" e "Sem fornecedor" não têm link. No celular, o anel fica em cima, centralizado, e a legenda embaixo.

### 5.3. Pago acima do menor preço

Caixa `danger-soft` no fim do cartão, só quando `overpaid_value` é maior que zero. Título: "Pago acima do menor preço: R$ 120". Frase:

| Situação | Texto |
|----------|-------|
| Um insumo, uma compra | "Laticínios Vale cobrou R$ 39,00/kg na muçarela. A Distribuidora Norte, R$ 36,00/kg." |
| Um insumo, várias compras | "Laticínios Vale cobrou mais que a Distribuidora Norte na muçarela, em 3 compras." |
| Vários insumos | "14 insumos custaram mais que em outro fornecedor." |

O sistema não sabe o gênero dos nomes ("a Distribuidora", "na muçarela"). Para nunca escrever "a Boi Bom", os textos passam a ser (**a aprovar**):

- "Laticínios Vale cobrou R$ 39,00/kg em Muçarela. Distribuidora Norte, R$ 36,00/kg."
- "Laticínios Vale cobrou mais que Distribuidora Norte em Muçarela, em 3 compras."

Com `reference_date`, o preço do outro diz a data: "Distribuidora Norte, R$ 36,00/kg em 12/09."

Rodapé: "Ver todos os fornecedores ›". Sem compras: "Nenhuma compra recebida no período." (**a aprovar**), sem anel e sem rodapé.

## 6. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Aumentos e baixas na mesma lista, como no frame 14, pela maior diferença em R$ |
| D2 | Frases sem artigo antes de nome próprio |
| D3 | Preço com 2 casas. Se antes e agora ficam iguais com 2 casas, mostra 4: "R$ 0,0312 → R$ 0,0318 por g" |

## 7. Critérios de aceite

- [x] Os cinco preços e os fornecedores do frame 1, e as baixas do 14.
- [x] Cada comparação da §4 com o texto dela.
- [x] Cartões da mesma altura no computador; empilhados no tablet e no celular.

## 8. Casos de teste

**`utils/prices.test.ts`**
1. Uma linha por texto de comparação da §4, com mês de outro ano.
2. Linha que subiu, que baixou e com a data da última compra.
3. Preços iguais com 2 casas: 4 casas.

**`utils/suppliers.test.ts`**
4. As três frases, com e sem `reference_date`.

**`charts/ring.test.ts`**
5. Ângulos somam 360° e seguem a ordem; parte de 0,1% tem 3°; uma parte só: círculo.

**`PricesBlock.test.ts`**
6. Cinco linhas com selo, barra (100% na maior) e nome acessível do selo.
7. Sem linhas: a frase, sem rodapé.

**`SuppliersBlock.test.ts`**
8. Legenda com cinco, "Outros 3" e "Sem fornecedor"; links só nos cinco.
9. Caixa com valor; zero e nulo: sem caixa.
10. Sem compras: a frase.
