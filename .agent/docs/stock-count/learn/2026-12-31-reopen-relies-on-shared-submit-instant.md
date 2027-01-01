# Reabrir um grupo depende de a rodada e o grupo gravarem o mesmo instante no envio

- **Data:** 2026-12-31
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 71
- **Tipo:** decisão

## Contexto
A reabertura precisa voltar a abrir só as rodadas fechadas pelo último envio do grupo. Numa contagem que voltou por recontagem, os itens já conferidos têm rodadas fechadas por um envio anterior.

## Aprendizado
Não há coluna que ligue a rodada ao envio: o critério é `round.submitted_at == card.submitted_at`, o mesmo `now` gravado por `services/cards.py::submit_card` nos dois.

## Como aplicar
Todo caminho novo que feche rodadas em nome de um grupo grava o mesmo instante no grupo e nas rodadas. Uma cópia ou migração que ajuste `submitted_at` de um lado ajusta o do outro, senão a reabertura limpa o grupo sem abrir os itens.
