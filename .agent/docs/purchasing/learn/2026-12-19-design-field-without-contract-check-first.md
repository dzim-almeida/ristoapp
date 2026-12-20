# Campo do frame que a leitura aprovada não tem: confira o contrato antes de dizer "já está na resposta"

- **Data:** 2026-12-19
- **Módulo:** purchasing
- **Spec relacionada:** [Purchasing 10](../../../specs/purchasing/completed/SPEC-10-PURCHASE-LISTS-PURCHASING.md), [Purchasing 13](../../../specs/purchasing/completed/SPEC-13-PRICE-ANALYSIS-PURCHASING.md), [Inventory 55](../../../specs/inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) (Revisão 3)
- **Tipo:** decisão

## Contexto
Na volta do design da Onda 3, a tabela de divergências do `LINKS.md` dizia que dois textos aprovados saíam "da resposta já existente": a **última compra com quantidade e data** do insumo na lista e o **resto da diferença** da Análise de preços.

## Aprendizado
- Os dois campos **não existiam**: `LastPurchase` (Inventory 55) não tem quantidade, e a Análise não trazia o estimado das linhas canceladas nem o pago das sem referência. Só dava para saber lendo o dataclass e o schema, não a descrição.
- A falta da quantidade era mudança de contrato de **outro módulo**; pelo `AGENT.md` §7 e pela skill `spec` §2.4 isso é decisão do usuário (ele escolheu estender o `inventory`).
- O resto da diferença fecha numa identidade (`difference = price_impact + quantity_effect + without_reference_paid − not_received_estimated`): sem as parcelas, a tela teria de refazer a conta.

## Como aplicar
- Na fase 4, para cada campo que o frame mostra, abra o schema e a leitura pública e confira que o campo existe com a unidade certa antes de escrever "sem mudança de campo".
- Se falta campo de outro módulo, pergunte com 3 opções e 1 recomendação; se é do próprio módulo, acrescente de forma aditiva e registre em "Revisão N".
- Relacionado: [frame mostra dados que a API não devolve](./2026-12-18-frame-fields-missing-from-api.md).
