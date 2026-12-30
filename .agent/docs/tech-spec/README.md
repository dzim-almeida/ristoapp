# Fichas Técnicas (`tech-spec`) — Fase 2

Documento do módulo: resume o plano do time (PDF de contexto de 2026-10-21, removido do repositório) com as decisões do [acordo](./ACORDO.md). Mudanças neste documento são propostas pelo agente e aprovadas pelo time.

O código fica no módulo `recipes` (backend `src/modules/recipes/`, frontend `features/recipes/`, rota `/fichas-tecnicas`). Os impactos no estoque são specs do `inventory` (acordo, decisão 1).

## 1. O que o módulo entrega

- Cadastro de **Prato Final** (vendável, com preço, lucro e margem) e de **Sub-receita** (preparo intermediário que também vira um insumo semi-preparado no estoque).
- **Composição** (árvore BOM): cada linha liga a ficha a um insumo, com quantidade bruta, líquida e Fator de Correção (FC).
- **Custeio em cascata**, calculado na leitura a partir do custo médio dos insumos, com os custos extras de cada ficha.
- **Painel** com Total de receitas, CMV médio do cardápio, Lucro médio operacional e a lista com busca.
- **Categorias de ficha**, separadas das categorias de insumo.

Fora desta fase: baixa por venda, ordem de produção, rascunho, duplicação, foto, exportação e filtros avançados (acordo §7).

## 2. Conceitos

| Termo | O que é |
|-------|---------|
| Ficha técnica | Receita padronizada: composição, rendimento, porções, modo de preparo e dados financeiros. Status Ativa ou Inativa; nunca é apagada |
| Prato Final | Ficha vendável no cardápio |
| Sub-receita | Ficha de um preparo intermediário. Salvar cria um insumo semi-preparado (relação 1:1) com o mesmo nome |
| Insumo semi-preparado | O "pote pronto" da sub-receita no estoque: saldo, mínimo, máximo e livro-razão como qualquer insumo, sem compra nem fardos |
| Custo teórico | Quanto custaria fazer a sub-receita hoje: (insumos pelo custo médio + mão de obra do lote + perdas) ÷ rendimento. É o custo que ela repassa às fichas que a usam |
| Custo médio | Quanto foi pago pelo que está no estoque (livro-razão). O insumo semi-preparado também tem o seu; ele e o teórico divergem quando os ingredientes mudam de preço |
| CMV% | Custo dos insumos por porção ÷ preço no cardápio |

## 3. Modelo de dados (resumo)

```
inventory_items  (+ kind: raw | semi_prepared, + correction_factor)
recipes          ficha; inventory_item_id → o insumo da sub-receita (1:1, só na sub-receita)
recipe_items     composição: recipe_id (pai) → inventory_item_id (filho, sempre um insumo)
```

A árvore desce quando o insumo da linha tem uma ficha ligada e termina no insumo bruto. As leituras que percorrem a árvore (explosão para o custo, "onde é usado" para a busca por ingrediente e os avisos, ciclo e profundidade na validação) são CTEs recursivas do PostgreSQL, filtradas pela empresa e limitadas a 5 níveis.

## 4. Custeio

- Custo do item = quantidade bruta (na base) × custo médio do insumo; para uma sub-receita, × custo teórico dela.
- Prato Final: consolidado = insumos + mão de obra + gastos adicionais + outras taxas (da ficha inteira). Por porção = ÷ porções. Preço sugerido = consolidado por porção × markup. Lucro = preço − consolidado por porção. Margem = lucro ÷ preço.
- Sub-receita: consolidado = insumos + mão de obra do lote + perdas. Custo por kg (L, un) = consolidado ÷ rendimento. Custo por dose = consolidado ÷ doses.
- Selo de saúde (só Prato Final): Lucrativo < 28% ≤ Equilibrado ≤ 35% < Alerta CMV. Barra de margem: Crítico < 20% ≤ Regular ≤ 40% < Meta. Valores fixos nesta fase.

## 5. Permissões

Ver: todos (o cozinheiro sem R$, CMV, lucro, margem e selo). Escrever fichas: admin e estoquista. Categorias de ficha: só admin.

## 6. Onde está cada coisa

| Assunto | Arquivo |
|---------|---------|
| Decisões numeradas | [`ACORDO.md`](./ACORDO.md) |
| Decisões da importação de pratos e produções | [`ACORDO-IMPORTACAO.md`](./ACORDO-IMPORTACAO.md) |
| Modelo de planilha da importação | [MODELO-PLANILHA-IMPORTACAO](./MODELO-PLANILHA-IMPORTACAO.md) |
| Verificação da importação no navegador e achados | [`VERIFICACAO-IMPORTACAO.md`](./VERIFICACAO-IMPORTACAO.md) |
| Specs e ordem | [`specs/tech-spec/README.md`](../../specs/tech-spec/README.md), [roteiro](../../specs/tech-spec/ROTEIRO-IMPLEMENTACAO.md) |
| Telas | [`figma/LINKS.md`](./figma/LINKS.md) |
| Aprendizados | [`learn/README.md`](./learn/README.md) |
