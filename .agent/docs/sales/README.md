# `sales` — Vendas e baixa de estoque

> **Proposta do agente (2026-11-18), a revisar pelo time.** O módulo está **planejado** e ainda não tem código. O planejamento está no [acordo](./ACORDO.md) e nas [ADRs](./adr/); a ordem de implementação, no [roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO.md).

## 1. O problema

O estoque do RistoApp só sobe: entra o que o restaurante compra e o que a cozinha produz, mas nada sai quando um prato é vendido. O sistema conhece a ficha técnica de cada prato e não sabe quantos foram servidos. O valor do estoque fica inflado, os alertas de reposição erram, o CMV real não existe e as compras acontecem no escuro.

## 2. A visão

Cada prato vendido dá baixa nos insumos que consome, com poucos cliques e **sem integração com o caixa**. O administrador, e só ele, leva o relatório de vendas por produto do período que quiser (CSV ou Excel) ou digita as quantidades, confere o resumo e confirma. O estoque se atualiza pelas fichas já cadastradas.

Fonte completa: [documento de visão](./anexos/DOCUMENTO-DE-VISAO.md).

## 3. Como funciona

1. **Importar o relatório** (ou **registrar manualmente**) e informar o período.
2. **Parear** cada produto do relatório com uma ficha técnica, um insumo de revenda ou "Ignorar". O vínculo fica salvo por empresa.
3. **Conferir**: consumo por insumo, custo, cobertura da receita, divergências previstas e aviso de sobreposição de período.
4. **Confirmar**: o `inventory` baixa o que o saldo guardado e válido cobre e o `sales` registra a diferença como divergência. O administrador resolve a divergência quando o saldo entrar e **estorna o lançamento inteiro** se errou.

## 4. Arquitetura (resumo)

- Módulo novo do backend (`modules/sales`) e da feature `sales` do frontend, só para o admin.
- O `sales` nunca grava no livro-razão: usa o contrato do `inventory/public.py`, como o `production`. Depende de `auth`, `inventory` e `recipes`. Nenhum módulo importa o `sales`.
- Mudanças fora do módulo, cada uma em spec do módulo dono: tipo e origem de venda no livro e o estorno do conjunto (`transactions`), baixa parcial e flag `is_resale` (`inventory`), rótulo nas Movimentações e aviso de saldo desatualizado.
- Decisões que mudam premissas do projeto: [ADR-001](./adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md) (estorno por documento, com senha, divergência fora do livro) e [ADR-002](./adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md) (upload multipart, arquivo não guardado).

## 5. Fases

- **Fase 1** — vendas e baixa de estoque (este planejamento).
- **Fase 2** — contagem física do estoque, que mostra desperdício e variação de porção (o CMV real). Fora deste planejamento.
