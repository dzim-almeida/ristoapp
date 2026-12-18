# Purchasing — Compras

Módulo em **planejamento**. Hoje existe só o placeholder `frontend/src/features/purchasing/` (rota `/compras`, "em desenvolvimento"); não há backend.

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
- Specs de backend da Onda 1 (Inventory 52 a 54, aprovadas) e de frontend de Fornecedores (Purchasing 01 a 04, escritas em 2026-12-18, aguardando aprovação; backend da Onda 1, Inventory 52 a 54, concluído em 2026-12-18): índice em [`specs/purchasing/README.md`](../../specs/purchasing/README.md). Design de Fornecedores aprovado: [`figma/LINKS.md`](./figma/LINKS.md).

## Papéis

Gerente = `admin`; Estoquista = `stockist`; o cozinheiro (`cook`) não acessa Compras (decisão leve do planejamento).

## Anexos

Os cinco documentos de origem estão em [`anexos/`](./anexos/), copiados em 2026-12-17 para o planejamento não depender de upload externo. São a fonte do texto original; a lista de funcionalidades cita cada um por seção.

Resumo e histórico do que já foi implementado: [`SUMMARY.md`](./SUMMARY.md) e [`CHANGELOG.md`](./CHANGELOG.md).
