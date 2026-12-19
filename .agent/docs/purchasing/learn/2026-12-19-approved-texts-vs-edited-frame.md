# Frame aprovado, lista de textos aprovados e decisões leves podem se contradizer: confira os três antes da spec de frontend

- **Data:** 2026-12-19
- **Módulo:** purchasing
- **Spec relacionada:** [Purchasing 15](../../../specs/purchasing/completed/SPEC-15-FRONT-PURCHASE-LISTS-PURCHASING.md) (Q-F1), [Purchasing 18](../../../specs/purchasing/completed/SPEC-18-FRONT-OVERVIEW-PURCHASING.md) (Q-F3)
- **Tipo:** armadilha

## Contexto
Ao escrever as specs de frontend da Onda 3, três fontes "aprovadas" falavam da mesma tela: os frames (com `get_metadata`, que traz o texto de cada camada), a lista "Textos propostos (aprovados com as telas)" do `LINKS.md` e as decisões leves do `REVISOES-ONDA-3.md`, aceitas em bloco. O frame "Listas de compra 01" mostra a última compra **da lista** e os fornecedores na linha; a decisão leve 8 tirou a "última compra da lista" da Purchasing 10. O frame "Visão Geral 01", que o usuário editou depois ("vale como está"), mostra os cartões sem legenda nem atalho; a lista de textos e a decisão 6 pedem os dois.

## Aprendizado
- A tabela de divergências do `LINKS.md` cobre o que o frame **muda** nas specs de backend; ela não pega o que o frame **mostra** e uma decisão leve posterior tirou, nem o texto aprovado que o usuário apagou do frame ao editá-lo.
- A lista de textos aprovados é registrada na sessão de design, **antes** das edições do usuário no arquivo; o frame é o estado final. Nenhuma das duas vence sozinha: é pergunta.
- O `get_metadata` basta para o inventário (cada camada de texto tem o texto como nome), mesmo com a imagem bloqueada pelo proxy.

## Como aplicar
Na fase 4, para cada tela: (1) liste os textos do frame pelo `get_metadata`; (2) cruze com a lista de textos aprovados e com as decisões leves; (3) confira cada campo contra o schema da spec de backend. O que divergir vira pergunta numerada na spec de frontend (3 opções e 1 recomendação), sem escrever a parte afetada como certa. Relacionado: [campo do frame sem contrato](./2026-12-19-design-field-without-contract-check-first.md).
