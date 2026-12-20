# Índice — aprendizados do módulo `purchasing`

Regra de manutenção: `@/rules/session-learnings.md` §4.

| Aprendizado | Área | Quando abrir |
|-------------|------|--------------|
| [Design de Fornecedores parou nas três telas principais; os estados ficam para a implementação](./2026-12-18-suppliers-design-stops-at-main-screens.md) | design · frontend | Ao escrever a spec de frontend de Fornecedores ou revisar as specs 52/53 depois do design |
| [`structuredClone` falha em valores reativos do Vue; copie com função própria](./2026-12-18-vue-reactive-proxies-break-structuredclone.md) | frontend · testes | Ao guardar cópia (baseline) de valores de formulário ou montar mocks de erro da API em testes |
| [Design aprovado da Onda 2 contradiz as specs 03 e 04: entrega por fornecedor e sugestão sem quantidade](./2026-12-18-orders-design-diverges-from-wave2-specs.md) | design · backend · frontend | Ao revisar as specs Purchasing 03/04 depois do design e ao escrever as specs de frontend da Onda 2 |
| [Pedidos viraram Compras; Pedido é o grupo de um fornecedor dentro da compra](./2026-12-18-purchase-and-order-vocabulary.md) | negócio · backend · frontend | Ao escrever specs ou código de Compras e ao ler os frames do Figma, que ainda dizem "Pedido" |
| [A resposta da entrega chega antes de o registro fechar: monte o editor com as linhas do registro](./2026-12-19-response-arrives-before-the-record-closes.md) | frontend · verificação | Ao montar um formulário em andamento ao lado de dados do cache que o envio troca, e ao verificar telas de Compras no navegador |
| [Frame mostra dados que a API não devolve, e enum fechado de outra feature quebra com origem nova](./2026-12-18-frame-fields-missing-from-api.md) | design · frontend · contrato | Ao escrever specs de frontend a partir de frames e ao criar origem, tipo ou status novo no backend |
| [Design da Onda 3: recorrência virou "Lista de compra" e os frames seguem o sistema implementado](./2026-12-19-wave3-design-follows-implemented-system.md) | design · negócio · backend | Ao revisar as specs Purchasing 10 a 13 depois do design e ao abrir uma sessão de design |
| [Campo do frame que a leitura aprovada não tem: confira o contrato antes de dizer "já está na resposta"](./2026-12-19-design-field-without-contract-check-first.md) | design · backend · contrato | Na volta do design (fase 4), ao revisar as specs de backend a partir dos frames e ao ler tabelas de divergência |
| [Frame aprovado, lista de textos aprovados e decisões leves podem se contradizer](./2026-12-19-approved-texts-vs-edited-frame.md) | design · specs · frontend | Na fase 4, ao escrever specs de frontend a partir de frames que o usuário editou depois da sessão de design |
| [A cor da marca é vermelha: gráfico com "marca" e "perigo" lado a lado fica de uma cor só](./2026-12-19-brand-color-is-red-like-danger.md) | frontend · design | Ao implementar barras, legendas ou selos que usam `brand` ao lado de `danger` |
