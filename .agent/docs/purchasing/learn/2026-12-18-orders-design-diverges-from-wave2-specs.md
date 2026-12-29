# Design aprovado da Onda 2 contradiz as specs 03 e 04: entrega por fornecedor e sugestão sem quantidade

- **Data:** 2026-12-18
- **Módulo:** purchasing
- **Spec relacionada:** backend da Onda 2 `SPEC-03-RECOMMENDATIONS-PURCHASING` e `SPEC-04-RECEIPTS-PURCHASING` (não as specs de frontend de Fornecedores com os mesmos números); specs de frontend da Onda 2 (a escrever)
- **Tipo:** decisão

## Contexto
Sessão de design da Onda 2 (skill `series`, fase 3). O usuário aprovou só duas telas, Novo pedido e Receber pedido, mais o modal "Confirmar entrega" (`figma/LINKS.md`).

## Aprendizado
- O recebimento é **por entrega de fornecedor** (ou "Sem fornecedor"): itens do mesmo fornecedor só são recebidos juntos, com "Não veio" por item, data e hora no modal e uma confirmação. A spec 04 recebe item a item.
- Depois de confirmada, a edição é item a item (Corrigir valor, Cancelar recebimento).
- "Sugestão de Compras" **não mostra quantidade sugerida nem valor** ("não temos dados precisos"); a linha entra no pedido com a quantidade em branco. A spec 03 calcula `suggested_quantity`.
- Termos: "Estoque" (não "saldo projetado"), "Acaba em ~N dias" com a data prevista (não "cobertura").

## Como aplicar
Na fase 4, revisar as specs 03 e 04 (rota de entrega tudo ou nada, motivo do "Não veio", campos sugeridos fora) antes de escrever as specs de frontend. Resposta do usuário: o que "não veio" **fica pendente** para uma próxima entrega; "Concluir pedido" (ação nova, com motivo) cancela os pendentes e fecha o pedido.
