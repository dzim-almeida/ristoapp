# Sales 42 — Detalhe do lançamento com os produtos vendidos (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Sales 36](./SPEC-36-FRONT-PRODUCTS-CONSUMPTION-TABLES-SALES.md) |
| Bloqueia     | — |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **254, 256 a 260**; fato F9. Sem frame no Figma |

> **Revisão 1 (2026-12-31), implementação.** (1) "% do total" tem uma casa só quando não é inteira ("5%", "4,9%", "0,3%"), para não mostrar "0%" em quem vendeu pouco. (2) Sem o insumo nas linhas, "Ligado a" mostra só "Item de revenda". (3) A legenda do cartão Faturamento é uma das três da §7.1: com faturamento a confirmar, só "A confirmar". A dica da cobertura saiu com o cartão dela. (4) "A cobertura não aparece em lugar nenhum" (§7.1) foi aplicada ao detalhe; a tabela do histórico (Sales 41) segue mostrando "100% com ficha ou revenda" no registro manual. (5) Larguras (1280, 768 e 390 px) e axe conferidos nas stories com Playwright, com 169 produtos e um registro manual: sem rolagem em 1280 e 768. O diálogo com o teclado aberto e o navegador (V12) ficam para a sessão corretiva de UX; suíte completa no fim do grupo C ([roteiro](../ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md) §4).
>
> **Revisão 2 (2026-12-31), sessão de UX no navegador.** (1) "Este lançamento não mudou o estoque..." passa de quadro no topo a uma linha sob as abas: não pede ação, e com outro aviso empurrava os números para baixo. (2) Confirmar o faturamento ou o período repetido mostra um aviso flutuante de sucesso, e o foco vai para o título (antes se perdia); o mesmo depois de cancelar. (3) O item (4) da Revisão 1 foi resolvido na Sales 41, Revisão 2. (4) V12 e o diálogo de cancelar com a tela baixa (390 × 500 px, simulando o teclado) conferidos no navegador: campo e botões à vista.

---

## 1. Objetivo

Abrir um lançamento e ver o que foi vendido, com quanto cada produto faturou e a que ficha foi ligado.

## 2. Escopo

**Dentro do escopo:** aba de produtos, cartões, cancelamento com campo de texto maior, textos. **Fora do escopo:** mudar lançamento gravado; exportar.

## 3. Inventário do Figma

Não há frame. Mesmas abas e cartões da página de lançamento (Sales 37).

## 4. Estrutura de arquivos

Em `frontend/src/features/sales/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/SoldProductsTable.vue` + teste | criar | §7.2 |
| `views/PostingDetailView.vue` + teste e stories | alterar | Abas |
| `components/PostingResultCards.vue` + teste | alterar | §7.1 |
| `components/PostingHeader.vue`, `PendingOverlaps.vue` + teste | alterar | Textos |
| `components/ReversePostingDialog.vue` + teste | alterar | `BaseTextarea` |
| `utils.ts` + teste, `constants.ts`, `README.md` | alterar | — |

## 5. Rota e navegação

A mesma. A aba fica em `?aba=consumo`; sem parâmetro, "Produtos vendidos".

## 6. Contrato consumido

`GET /postings/{id}`: `products` já vem com posição, código, nome, quantidade, preço, faturamento, destino e a cópia do nome da ficha. **Nada muda na API.** Para revenda, a API manda só `item_id`: o nome sai de `items` do mesmo lançamento; se não estiver lá (arredondou a zero), mostra "Item de revenda".

## 7. Tela e textos

### 7.1. Cartões

| Cartão | Valor | Legenda |
|--------|-------|---------|
| Faturamento | R$ ou "—" | "92% com ficha ou revenda" · "A confirmar" · "Sem faturamento" |
| Consumo esperado | R$ | "{n} insumos" |
| Produtos vendidos | 169 | "3 ignorados" ou "Nenhum ignorado"; manual: "Registro manual" |
| Período | "10 dias" | "21/12 a 30/12/2026" |

**Registro manual:** a cobertura não aparece em lugar nenhum: é sempre 100%.

### 7.2. Abas

"Produtos vendidos (169)" · "Consumo esperado (58)" (`ConsumptionTable`, Sales 36).

`SoldProductsTable`:

- Busca "Buscar produto..." e "Todos os destinos", "Com ficha", "Revenda", "Ignorados".
- Do maior faturamento para o menor; sem valor, no fim, por quantidade.
- Colunas: Produto (nome; "Código 774") · Quantidade ("6,5 un") · Preço médio ("R$ 48,29 / un") · Faturamento ("R$ 313,89"; embaixo "5% do total") · Ligado a ("Ficha · Pizza de Calabresa G · REC-014", "Revenda · Chopp 350 ml" ou "Ignorado").
- **Preço médio** = faturamento ÷ quantidade, duas casas; sem faturamento, "—". É o que de fato entrou por unidade, com desconto.
- Manual: Produto · Quantidade · Ligado a. Sem colunas de valor.
- 20 por página, com rodapé. Vazio: "Nenhum produto encontrado."
- Cartão abaixo de 640 px: nome e código; quantidade, preço médio, faturamento e ligado a, em rótulo e valor.

O nome e o código da ficha são os do dia do lançamento, e ficam em texto, sem link: a resposta não traz `recipe_id`, e a ficha de hoje pode ser outra.

### 7.3. Textos

| Onde | Passa a ser |
|------|-------------|
| Aviso neutro do topo | "Este lançamento não mudou o estoque. O consumo esperado é o que as fichas do dia pedem para esses produtos." |
| Sem valor | "Este lançamento não tem faturamento. Para incluir, cancele e lance de novo com o valor." |
| Período repetido, texto | "Se for a mesma venda, o faturamento desses dias está em dobro: cancele um dos lançamentos. Se não for, confirme." |
| Subtítulo, arquivo | "Vendas de 21/12 a 30/12/2026 · lançado em 30/12/2026 às 09:12 por Rafael Souza · relatorio.xlsx" |

### 7.4. Cancelar

- Justificativa em `BaseTextarea`, 3 linhas, `counter`, máximo 400; dica "De 10 a 400 caracteres."
- Aviso: "O estoque não muda. O lançamento sai do faturamento e do consumo esperado, e fica no histórico como “Cancelado”."
- Botões "Voltar" e "Cancelar lançamento".

## 8. Ações e erros

Sem mudança: `POSTING_NOT_FOUND`, `POSTING_ALREADY_REVERSED`, erro no campo da justificativa. Carregando: `BaseSkeleton` no lugar dos cartões e da tabela.

## 9. Larguras e acessibilidade

1280 px: cinco colunas sem rolagem. 768 px: tabela rola dentro do cartão, produto fixo. 390 px: cartões; abas na largura toda; diálogo com o teclado aberto mostra o botão. Aba escolhida no nome acessível do grupo "Conteúdo do lançamento"; tabela com legenda "Produtos vendidos".

## 10. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Abre em "Produtos vendidos" | É a primeira pergunta de quem abre um lançamento |
| D2 | Preço médio calculado, e não o `unit_price` do arquivo | Nem todo relatório traz preço, e o que interessa é o que entrou |
| D3 | Tabela própria, e não a `ProductsTable` | Aqui nada se liga nem se desfaz: é registro |

## 11. Critérios de aceite

- [x] A soma da coluna Faturamento é o cartão Faturamento.
- [x] Lançamento de 169 produtos sem travar a troca de aba nem a busca.
- [x] Lançamentos antigos, cancelados e manuais abrem.
- [x] axe sem violações; `test`, `lint` e `vue-tsc` verdes. _axe nas stories, com Playwright._ Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

## 12. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 01 | `SoldProductsTable.test.ts` | Ordem, preço médio, % do total, sem valor, quantidade quebrada |
| 02 | `SoldProductsTable.test.ts` | Ficha, revenda com e sem o insumo em `items`, ignorado |
| 03 | `SoldProductsTable.test.ts` | Filtros, busca sem acento, paginação, vazio |
| 04 | `SoldProductsTable.test.ts` | Manual sem colunas de valor; cartão |
| 05 | `PostingDetailView.test.ts` | Aba na URL; abre em produtos; carregando |
| 06 | `PostingResultCards` (idem) | Arquivo, manual, sem valor, a confirmar, um dia |
| 07 | `ReversePostingDialog.test.ts` | `textarea`, contador, 9, 10, 400 e 401 caracteres |
| 08 | `PendingOverlaps.test.ts` | Texto novo |
