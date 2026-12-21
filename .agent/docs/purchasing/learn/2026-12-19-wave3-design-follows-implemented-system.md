# Design da Onda 3: recorrência virou "Lista de compra" e os frames seguem o sistema implementado

- **Data:** 2026-12-19
- **Módulo:** purchasing
- **Spec relacionada:** [Purchasing 10](../../../specs/purchasing/completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md) a [13](../../../specs/purchasing/completed/SPEC-13-PRICE-ANALYSIS-PURCHASING.md) (backend, aprovadas antes do design)
- **Tipo:** decisão

## Contexto
Sessão de design da Onda 3 (skill `series`, fase 3). As specs de backend já estavam aprovadas com a recorrência que gera rascunho e o status "Expirado". Os primeiros frames copiaram a linguagem dos frames aprovados das Ondas 1 e 2.

## Aprendizado
- Na Rodada 0 o usuário trocou o comportamento: a recorrência **não gera rascunho**. Vira uma **lista de compra** só com os insumos; "Fazer compra" abre a Nova compra com o fornecedor da última compra e a **quantidade zerada**. Isso derruba quase toda a Purchasing 11 e muda a 10 e a 12 (`figma/LINKS.md`, "Divergências em relação às specs aprovadas").
- Os frames aprovados das ondas anteriores **não batem** com o que foi implementado (selos com borda e cantos de 6 px, cores semânticas `--rs-*`, topbar de 64 px, linha de tabela de 64 px, cabeçalho de seção menor). O usuário pediu os frames no padrão **do código**, numa página de testes, e só depois no Board.
- Quantidade zerada na linha bate no `CHECK` de quantidade > 0 da Purchasing 02: pergunta aberta para a fase 4.

## Como aplicar
- Numa sessão de design, monte os frames a partir de `style.css` e dos `Base*` (classes no `.vue`), não de frames antigos aprovados; use os frames antigos só para estrutura.
- Desenhe primeiro numa página de testes e mova para o Board só com a aprovação.
- Quando o desenho mudar o comportamento de uma spec de backend aprovada, avise a coordenadora na hora (não só no fim) e registre a tabela de divergências no `LINKS.md`.
