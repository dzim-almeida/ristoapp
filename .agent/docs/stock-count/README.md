# `stock-count` — Contagens de estoque

> **Proposta do agente (2026-11-24), a revisar pelo time.** O módulo está **planejado** e ainda não tem código. O planejamento está no [acordo](./ACORDO.md) (decisões 1 a 33); a proposta funcional que o originou está em [`anexos/`](./anexos/RistoApp_Contagens_Proposta_Funcional_v2.md).

## 1. O problema

O saldo do RistoApp vem do livro-razão e pode não coincidir com o que existe na prateleira. Hoje o restaurante confere o estoque em planilhas paralelas, sem histórico, sem responsável e sem valor da diferença.

## 2. A visão

O administrador planeja **rotinas** de contagem (diária, semanal, quinzenal, mensal) sobre **grupos** de insumos, ou abre uma **contagem avulsa**. O estoquista mede o que existe, em uma ou várias parcelas, e envia. O administrador confere a divergência (faltas, sobras e valor estimado), pede recontagem do que duvidar e **valida**. A contagem validada é imutável.

## 3. Como funciona

1. **Planejar:** grupos opcionais e rotinas com agenda calculada na leitura; nenhuma ocorrência é gravada antes de alguém iniciar.
2. **Executar:** a composição é congelada ao iniciar. Contagem cega por padrão: o servidor não mostra saldo nem diferença enquanto se mede.
3. **Conferir e validar:** divergência por item, aviso se houve movimento durante a contagem, aviso de vendas atrasadas.
4. **Corrigir o saldo:** pelo ajuste manual que já existe, com atalho "Ajustar estoque" a partir da contagem concluída.

## 4. Arquitetura (resumo)

- Módulo novo no backend (`stock_count`) e a feature `stock-count` do frontend, que hoje é um placeholder.
- **Em mudança (2026-11-30, não implementado):** a Contagem passa a ser a única baixa do bruto, e o semi-preparado sai pela etiqueta ([ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) aceita, [acordo da contagem e da etiqueta](./ACORDO-CONTAGEM-E-ETIQUETA.md) fechado e [ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) (ciclos de fechamento, CMV sem estimativa, 2026-12-06) e [planejamento](./PLANEJAMENTO-CONTAGEM-E-ETIQUETA.md)). O [acordo da baixa](./ACORDO-BAIXA.md) e a ADR-001 foram substituídos. O item abaixo descreve o código de hoje.
- **A Contagem nunca escreve no livro-razão.** Cada baixa tem um dono: Sales (venda), Production (OP) e Movimentações (ajuste e perda). Por isso não há ADR: a premissa original (contagem sem movimentar estoque) se mantém.
- Depende de `auth` e `inventory`, só por `public.py`. Pede ao `inventory` uma leitura nova (marcador do livro-razão). Nenhum módulo importa o `stock-count`.
- Fora da V1, com gatilhos registrados no acordo §7: conciliação automática de ajustes, marco por insumo, conciliação de Sales e de lotes.

## 5. Fases

Série única. O backend pode começar antes do Figma; o frontend espera a sessão de design. Ordem proposta na §5 do [acordo](./ACORDO.md); índice em [`specs/stock-count/`](../../specs/stock-count/README.md).
