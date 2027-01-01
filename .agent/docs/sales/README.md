# `sales` — Vendas (só análise)

> Atualizado em 2026-12-31, com o aval do usuário. O módulo está implementado. A remodelagem das telas, com o lançamento em uma página, está implementada ([acordo](./ACORDO-REMODELAGEM-VENDAS.md), [roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md)). O que está pronto: [SUMMARY](./SUMMARY.md).

## 1. O problema

O sistema conhece a ficha técnica de cada prato, mas não sabe quantos foram vendidos. Sem isso, não há como comparar o que a cozinha consumiu com o que as vendas pediam, nem dividir o custo pelo faturamento.

## 2. A visão

O administrador lança as vendas do caixa por período, por arquivo (CSV ou Excel, por produto) ou à mão, **sem integração com o caixa**. O sistema lê o faturamento, liga cada produto a uma ficha técnica, a um item de revenda ou a "Ignorar", e guarda o consumo que as fichas esperam.

**Venda não baixa estoque.** Quem baixa é a contagem (comprados) e a leitura da etiqueta (produzidos). A ideia inicial, em que a venda baixava, está no [documento de visão](./anexos/DOCUMENTO-DE-VISAO.md) e foi trocada em 2026-11-30.

## 3. Como funciona

1. **Enviar** o relatório e informar o período, ou registrar os itens vendidos.
2. **Ligar** cada produto. A ligação fica salva por empresa e vale para os próximos relatórios.
3. **Conferir** o faturamento e o consumo esperado.
4. **Lançar.** O lançamento não é editado: errou, cancela com justificativa e lança de novo.

Dois lançamentos com dias em comum precisam ser confirmados como vendas diferentes. Dia em que o restaurante não vendeu é marcado como sem vendas. Só o administrador entra em Vendas.

## 4. Arquitetura (resumo)

- Backend em `backend/src/modules/sales` e frontend em `frontend/src/features/sales`.
- Depende de `auth`, `inventory` e `recipes`, pelos `public.py`. Não grava no livro-razão.
- A Contagem lê as vendas pelo `public.py` do `sales`. A leitura está desligada até a [Stock-Count 62](../../specs/stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md).
- O arquivo enviado não é guardado ([ADR-002](./adr/ADR-002-IMPORTACAO-DE-ARQUIVO-NO-SERVIDOR.md)).

## 5. Decisões

[Acordo original](./ACORDO.md) (1 a 36) · [vendas e CMV](./ACORDO-VENDAS-E-CMV.md) (205 a 228) · [remodelagem das telas](./ACORDO-REMODELAGEM-VENDAS.md) (229 a 270) · [ADRs](./adr/)
