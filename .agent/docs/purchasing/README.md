# Purchasing — Compras

Módulo com a Onda 1 (Fornecedores) pronta e a Onda 2 (Compras) em implementação. O backend de compras vive em `backend/src/modules/purchasing/` (Purchasing 01 em diante); os fornecedores vivem no `inventory`. `/compras` ainda é o placeholder do frontend até a Purchasing 05.

## Visão geral

Fornecedores, compras avulsas, compras recorrentes, Visão Geral de pedidos e análise de preços da compra. A proposta original está nos documentos de `anexos/` (cinco arquivos funcionais, de 25/11 a 05/12/2026). O recebimento aceito é o que dá entrada no estoque, pelo motor de movimentações do `inventory`.

## Ordem de leitura

1. `ACORDO.md` (decisões 1–21, ondas e pendências).
2. `VISAO-FUNCIONALIDADES-V2.md` (lista por código F-, I-, P-, R-, E-, V-, A-).
3. `anexos/` e a V1 só sob demanda.

Índice das specs e mapa da Onda 1: [`.agent/specs/purchasing/README.md`](../../specs/purchasing/README.md).

## Estado do planejamento

- `VISAO-FUNCIONALIDADES-V2.md`: lista objetiva pelo Escopo Final do usuário, com status de pedido, paridade, dependências e questões em aberto. É a base atual do planejamento.
- `VISAO-FUNCIONALIDADES.md`: a V1, pelos cinco documentos originais; superada, guardada para a paridade.
- `ACORDO.md`: decisões numeradas, fechado em 2026-12-18. Skill `series`, fase 1.
- Onda 1 (Fornecedores) concluída em 2026-12-18: backend (Inventory 52 a 54) e frontend (Purchasing 01 a 04): índice em [`specs/purchasing/README.md`](../../specs/purchasing/README.md). Design de Fornecedores aprovado: [`figma/LINKS.md`](./figma/LINKS.md).
- Onda 2: specs de backend aprovadas em 2026-12-18 (Purchasing 01–04, Stock-Count 39 e Inventory 55); perguntas, telas e estados para o design no [índice das specs](../../specs/purchasing/README.md#onda-2-pedido-rascunho-insumos-importantes-e-recebimento).

## Papéis

Gerente = `admin`; Estoquista = `stockist`; o cozinheiro (`cook`) não acessa Compras (decisão leve do planejamento).

## Anexos

Os cinco documentos de origem estão em [`anexos/`](./anexos/), copiados em 2026-12-17 para o planejamento não depender de upload externo. São a fonte do texto original; a lista de funcionalidades cita cada um por seção.

Resumo e histórico do que já foi implementado: [`SUMMARY.md`](./SUMMARY.md) e [`CHANGELOG.md`](./CHANGELOG.md).
