# Dashboard — Histórico de alterações

## 2027-01-01 — União com a `develop` antes do PR
**Módulos afetados:** stock-count, inventory (só um teste), dashboard (documentos).
### Alterado
- As specs do Painel que eram Stock-Count 70 e 71 passam a 73 e 74: a `develop` já usava esses números (modo medição e reabertura de grupo).
- `useHandheld`, do modo medição, fica em `shared/composables/useScreen`, com as outras larguras de tela.
- Migração `cb5e74e014fd`: só une as duas pontas, sem operação.
### Corrigido
- O teste da troca de unidade comparava o ano pelo relógio do servidor. Falhava entre 21h e meia-noite de 31/12, em São Paulo.

## 2026-12-31 — Lote 4: ajustes de UX e UI (backend e frontend)
**Módulos afetados:** dashboard. Itens 1 a 21 da [revisão](./REVISAO-UX-LOTE-4.md), aprovados pelo usuário.
### Adicionado
- O cartão do CMV diz quanto ele foi do faturamento, quando todas as vendas do período estão lançadas (decisão 27).
- "Voltar para o Painel" abre a página no bloco de onde a pessoa saiu, mesmo que ela troque o período na lista.
### Alterado
- No celular, os links têm área de toque maior, e o cartão de uma linha leva inteiro ao insumo, prato ou fornecedor. Nas listas, o filtro e a ordem ficam lado a lado.
- Campo do período: em tela baixa, só as opções rolam, e a explicação fica sempre visível.
- "Preço dos insumos" com menos de cinco linhas ocupa a altura do cartão por igual.
- Resultado por mês lista até 12 meses, e as linhas fecham com o total (decisão 28).
- Nomes iguais aos do resto do sistema: "Saúde" na lista de pratos, "Em % do faturamento" em Resultado por ciclo, "Por ciclo" e "Por mês" no campo do período. O título da página tem 24 px.
### Corrigido
- O aviso de vendas diz quais dias faltam, e o botão abre Lançar vendas já com eles.
- Preço dos insumos: sem nada para comparar, a frase deixou de dizer que nenhum preço mudou.
- Lista "Grupos e insumos": a coluna "% do CMV" não sai mais do cartão.
- Os números do topo não são mais cortados entre 640 e 768 px.
- Fornecedores: "N insumos custaram mais que em outro fornecedor" conta cada insumo uma vez só, e não uma vez por fornecedor.
- "Grupos e insumos": valor de R$ 1 milhão ou mais não quebra em duas linhas, a conta do Total usa a largura toda no celular, e a barra de Preparos mostra a parte que saiu.
- Mapa do estoque sem nomes cortados, e prato de custo perto de zero sem cobrir o "R$ 0" do eixo.

## 2026-12-31 — Dashboard 15: páginas "Ver todos" e fechamento do lote 3 (frontend)
**Módulos afetados:** dashboard (frontend), auth (a guarda compara com a rota nova da primeira página).
### Adicionado
- Quatro páginas dentro do Painel: "Grupos e insumos", "Pratos", "Preço dos insumos" e "Fornecedores", com busca, filtros, ordem e 20 linhas por página. Tudo fica no endereço: um link copiado abre a mesma lista.
- Insumos também por grupo; cada grupo leva aos insumos dele. Em Fornecedores, quem cobrou acima do menor preço abre os insumos e o preço do outro.
- Os links "Ver todos" dos blocos passam a aparecer, e "Voltar para o Painel" mantém o período.
### Alterado
- O endereço `/painel` é o mesmo, mas a rota da primeira página passou a se chamar `painel-visao-geral`; `painel` é a rota-mãe.
- Estoque contado: no tablet e no celular o mapa fica embaixo do total, na largura toda, como no Figma. Espaço entre seções e título do celular também seguem os frames.
- Com a tela de 1024 px e o menu aberto, os quatro números ficam dois a dois, sem rótulo cortado.
- "Resultado por ciclo": com muitos ciclos, a linha não passa mais por cima dos rótulos.

## 2026-12-31 — Dashboard 14: Como evoluiu (frontend)
**Módulos afetados:** dashboard (frontend).
### Adicionado
- "Resultado por ciclo": o CMV % e o previsto pelas fichas em linhas, com a área do que passou do previsto, e o período anterior tracejado ao lado. Sem vendas, o CMV de cada ciclo em barras, com os dias.
- Ciclo sem CMV % diz o motivo no lugar do ponto e na tabela.
- A tabela dos ciclos, do mais novo ao mais antigo, com a soma de cada mês e o total. Cada linha abre o ciclo na Contagem.
- Com mais de 12 ciclos, "Resultado por mês": um ponto por mês e os 5 meses mais novos na tabela.

## 2026-12-31 — Dashboard 13: Por que encareceu (frontend)
**Módulos afetados:** dashboard (frontend).
### Adicionado
- "Preço dos insumos": as cinco mudanças que mais custaram ou economizaram, com o preço de antes e o de agora e com o que se compara ("Comparado com outubro").
- "Fornecedores": o anel e a lista dos cinco maiores, "Outros" e "Sem fornecedor", com o link de cada um.
- "Pago acima do menor preço": quanto, quem cobrou mais e quanto o outro cobrou, só quando houve.

## 2026-12-31 — Dashboard 12: Gráfico de pratos (frontend)
**Módulos afetados:** dashboard (frontend).
### Adicionado
- O gráfico "Pratos": o CMV % na horizontal, o custo na vertical, a cor pela faixa da API e o tamanho pelo que foi vendido. Prato acima de 50% fica numa faixa própria.
- Com o mouse, a dica do prato ou a lista dos que estão no mesmo ponto; no toque, o prato aparece embaixo do gráfico; pelo teclado, as setas andam pelos pratos. Abrir leva à ficha técnica ou ao insumo de revenda.
- Quantos pratos ficaram fora do gráfico, por falta de custo ou de preço.

## 2026-12-31 — Dashboard 11: O que pesou, grupos e insumos (frontend)
**Módulos afetados:** dashboard (frontend).
### Adicionado
- A tabela "Grupos e insumos": a conta de cada grupo por escrito, a barra do que saiu e do que ficou, o CMV e a parte dele no total; "Outros N grupos", Total e o que está fora do CMV.
- Abrir um grupo mostra os 5 insumos de maior CMV, com link para cada um. A busca só acontece ao abrir.
- CMV negativo avisa: "Contou mais do que deveria haver. Revise a contagem."

## 2026-12-31 — Dashboard 10: Onde foi gasto (frontend)
**Módulos afetados:** dashboard (frontend).
### Adicionado
- "CMV do período por caminho": as faixas de vendas, produção, perdas, ajustes e do que ninguém explicou; no celular, uma barra dividida com a lista.
- Sem vendas para comparar, a linha de Vendas diz o motivo e o resto vira "Saída sem registro".
- "Perdas por causa", com o link para Movimentações já filtrada; com o ciclo em aberto, na seção "Perdas".

## 2026-12-31 — Dashboard 09: a página, os números, os avisos e o Estoque contado (frontend)
**Módulos afetados:** dashboard (frontend).
### Adicionado
- `/painel` deixou de ser provisória: título, período, quatro números e o estoque contado por grupo, em lista e em mapa.
- Avisos: ciclo em aberto, primeira contagem, ciclos fora dos dados e o motivo de faltar o CMV %, com o botão que resolve.
- Estados de carregando, erro da página, erro de um bloco e período sem ciclo completo.

## 2026-12-31 — Dashboard 08: campo do período (frontend)
**Módulos afetados:** dashboard (frontend). O campo ainda não aparece em `/painel`: entra na Dashboard 09.
### Adicionado
- Um campo escolhe o período: último ciclo, últimos 3 ciclos, mês, últimos 3 meses, ano ou ciclo em aberto. Cada mês diz quantos ciclos tem.
- "Personalizado": primeira e última contagem, com a quantidade de ciclos completos entre elas.
- No celular, a lista sobe de baixo. Tudo funciona pelo teclado.

## 2026-12-31 — Dashboard 07: base das telas (frontend)
**Módulos afetados:** dashboard (frontend). Sem mudança visível: `/painel` continua com a tela provisória.
### Adicionado
- Leitura das oito rotas do Painel, com a resposta conferida, e o período guardado no endereço: um link copiado abre igual.
- Formatos do Painel (reais inteiros, percentuais, datas), cores por sentido e os nomes das telas de destino.

## 2026-12-31 — Dashboard 02 e 03: ajustes da revisão de código (backend)
**Módulos afetados:** dashboard e stock-count (backend). Sem mudança no contrato da API.
### Corrigido
- `GET /cmv` e `GET /items` respondiam erro 500 se uma contagem completa fosse estornada durante a requisição.
### Alterado
- `GET /items` não consulta mais as vendas.

## 2026-12-31 — Fim do lote 2: vendas religadas (Stock-Count 62)
**Módulos afetados:** stock-count (backend).
### Alterado
- O Painel passa a responder CMV %, "Vendas" no caminho e gasto acima do previsto, sem mudança no código dele.

## 2026-12-31 — Dashboard 06: o exemplo completo (testes)
**Módulos afetados:** dashboard (testes e documentos).
### Adicionado
- Um restaurante de teste com o novembro da especificação §10. As respostas da API batem com a tabela aprovada, com e sem vendas.

## 2026-12-31 — Dashboard 05: `GET /dashboard/purchases`, `/prices` e `/suppliers` (backend)
**Módulos afetados:** dashboard (backend). Sem migração.
### Adicionado
- Preço dos insumos, agora e antes, com a diferença paga na quantidade do período.
- Fornecedores do período, com o que foi pago acima do menor preço de outro. O total é o das "Compras recebidas" de `GET /cmv`.

## 2026-12-31 — Dashboard 04: `GET /dashboard/dishes/chart` e `GET /dashboard/dishes` (backend)
**Módulos afetados:** dashboard (backend). Sem migração.
### Adicionado
- Custo, CMV % e quantidade vendida de cada prato ativo e item de revenda. As quantidades somam só os ciclos com vendas confiáveis, e a resposta diz quantos entraram. Sem nenhum, vale a ficha de hoje.

## 2026-12-31 — Dashboard 03: `GET /dashboard/items` (backend)
**Módulos afetados:** dashboard (backend). Sem migração.
### Adicionado
- Os insumos do período ou de um grupo, com busca, ordem e página. A soma dos insumos é a linha do grupo em `GET /cmv`.

## 2026-12-31 — Dashboard 02: `GET /dashboard/cmv` (backend)
**Módulos afetados:** dashboard (backend). Sem migração.
### Adicionado
- Os quatro números do topo, o estoque contado, o caminho do CMV, as perdas por causa, os grupos e o resultado por ciclo, por mês e do período.
- As vendas do período, com o que falta. Enquanto a comparação está desligada, a resposta é a forma sem vendas.

## 2026-12-31 — Dashboard 01: módulo do Painel e `GET /dashboard/periods` (backend)
**Módulos afetados:** dashboard (backend). Sem migração.
### Adicionado
- Módulo só de leitura, do Admin, com a regra dos períodos: mês do ciclo, ciclos fora por contagem incompleta, período anterior e ciclo em aberto.
- `GET /api/v1/dashboard/periods`: as opções do campo e o período escolhido, com as datas e o que ficou fora.
