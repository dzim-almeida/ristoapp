# Pedidos viraram Compras; Pedido é o grupo de um fornecedor dentro da compra

- **Data:** 2026-12-18
- **Módulo:** purchasing
- **Spec relacionada:** [Purchasing 01 a 04](../../../specs/purchasing/README.md) (Revisão 1), [Inventory 55](../../../specs/inventory/completed/SPEC-55-PURCHASING-READS-INVENTORY.md) (Revisão 1)
- **Tipo:** decisão

## Contexto
Depois do design da Onda 2, o usuário mudou o nome "novamente" (a decisão 2 do acordo tinha trocado "compra" por "pedido"): a requisição é **Compra**, e dentro dela, com fornecedores diferentes, existem os **Pedidos**.

## Aprendizado
- **Compra** = o documento (`CP-NNNN`, rota `/purchases`, tabelas `purchases*`). **Pedido** = as linhas de um fornecedor dentro da compra; **derivado**, sem tabela nem código (decisão do usuário). A **entrega** é a tabela nova (`purchase_deliveries`).
- Concluir e Cancelar valem para a **compra inteira**; os botões ficam no fim da tela, no padrão do sistema.
- Os frames do Figma **continuam dizendo "Pedido"** e servem só de exemplo e base. Ao ler `Pedidos 01 a 06`, troque: "Pedido" do topo = Compra; cartão de fornecedor = Pedido.
- Spec aprovada que ainda não foi implementada pode ser renomeada por inteiro (identificadores, prosa e nome de arquivo) com uma nota "Revisão N" no topo; foi o caso das Purchasing 01 a 04. A concordância de gênero ("Feita", "Concluída") é texto de tela; os valores do enum não mudam.

## Como aplicar
Código e testes em inglês (`purchase`, `delivery`, `orders[]`); tela em PT-BR ("Compra", "Pedido"). Ao implementar ou escrever spec, use [`figma/REVISOES-ONDA-2.md`](../figma/REVISOES-ONDA-2.md) §1 como tabela de tradução.
