# Trocar o alvo de uma chave: travar as linhas que existem não segura as que estão nascendo

- **Data:** 2026-12-23
- **Módulo:** inventory
- **Tipo:** armadilha

## Contexto

A troca de unidade passa fichas, compras e grupos de um insumo para outro. O plano era travar o insumo (`FOR UPDATE`) e os documentos abertos, e então trocar o `item_id`.

## Aprendizado

Num teste com commits reais (40 trocas, 22 pedidos paralelos cada), 147 de 232 compras criadas ficaram presas ao insumo antigo. A criação lê o insumo ainda ativo, espera na chave estrangeira atrás do `FOR UPDATE` e, quando a troca termina, grava com o id antigo. A chave ainda existe, então nada recusa. Com uma trava consultiva por empresa (compartilhada em quem grava referência, exclusiva na troca), o mesmo teste deu 0.

## Como aplicar

- Quando uma operação precisa que **ninguém** crie referência nova, trave o conceito, não as linhas: `pg_advisory_xact_lock_shared` em quem grava e a versão exclusiva em quem troca.
- A compartilhada vem antes da primeira leitura do alvo e da primeira trava de linha. Depois delas, pode dar deadlock.
- Todo caso de uso novo que grava um `item_id` chama `hold_item_references` primeiro, depois que a [Inventory 62](../../../specs/inventory/completed/SPEC-62-ITEM-REPLACEMENT-FOUNDATION-INVENTORY.md) §6.2 estiver implementada.
