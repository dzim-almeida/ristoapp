# Painel — Revisão de UX e UI (lote 4)

_2026-12-31 · Itens 1 a 21 aprovados pelo usuário ("Aprovo sim") e implementados. O item 22 e a §2 ficaram fora._

> A coluna "Hoje" e as §§3 a 5 descrevem o Painel **antes** dos ajustes. O que foi feito está na §6.

**Resultado:** as telas estão fiéis ao Figma. A revisão achou 22 pontos, todos vistos no navegador. Os cinco primeiros informam errado ou escondem dado.

Como foi feito: aplicativo e banco locais, com oito restaurantes fictícios (novembro completo, sem vendas, vendas faltando, lançamento que cruza, muitos dados, contagem incompleta, primeira contagem e nenhuma contagem), em 1280, 1024, 768 e 390 px, com o menu.

## 1. Propostas, por impacto

Tamanho: **P** (pequeno), **M** (médio), **G** (grande). Nenhum é grande.

| # | Tela | Hoje | Proposta | Por que melhora | Tam. | Recomendação |
|---|------|------|----------|-----------------|------|--------------|
| 1 | Aviso de vendas | "Faltam vendas de 4 dias" não diz quais. "Lançar vendas" abre 04/12 a 30/12, e faltam 10/11 a 13/11 | "Faltam vendas de 4 dias: 10/11 a 13/11" e o botão "Lançar estes dias", já com as datas. Com vários trechos, o botão abre o primeiro | Hoje a pessoa lança o período errado, e o aviso continua lá. A tela de Vendas já faz assim | P | Agora |
| 2 | Fornecedores, caixa vermelha | "593 insumos custaram mais que em outro fornecedor", num restaurante que compra 45. Um insumo comprado de três fornecedores conta mais de uma vez | Contar cada insumo uma vez só. Muda a conta no backend | O número está errado, e o dono percebe | P | Agora |
| 3 | Preço dos insumos | "Nenhum insumo mudou de preço no período" aparece também quando não há compra anterior para comparar, como no primeiro ano de uso | "Nenhuma diferença de preço para mostrar. Só entram insumos comprados antes e agora, por preços diferentes." | A frase de hoje pode ser falsa: os preços subiram e a tela diz que não | P | Agora |
| 4 | Lista "Grupos e insumos" | Com valores de cinco dígitos, a coluna "% do CMV" fica fora da tela em 1280, 1366 e 1440 px. Em 1024 px, fica até no exemplo de novembro | Ajustar espaços e nomes para as sete colunas caberem | É pior que o Figma. Nada avisa que há mais uma coluna ao lado | P | Agora |
| 5 | Números do topo | Entre 640 e 740 px (tablet pequeno, ou notebook com zoom de 200%), "R$ 43.100" encosta na borda e os nomes são cortados | Dois números por linha até 768 px | O número principal fica legível | P | Agora |
| 6 | Números do topo | O CMV aparece só em R$. Para saber se foi alto, é preciso rolar até "Como evoluiu", no fim da página | Uma linha no cartão: "32,0% do faturamento". Só quando todas as vendas do período estão lançadas | Responde "gastei muito ou pouco?" na abertura, que é a primeira pergunta da especificação. **Muda a decisão 12** e a regra "CMV % só em Como evoluiu" | P | Agora |
| 7 | Páginas "Ver todos" | "Voltar para o Painel" volta ao topo. Quem estava em Preços rola quase 3.000 px de novo | Voltar ao ponto de onde saiu, como o botão do navegador já faz | Dá para conferir vários blocos sem se perder | P | Agora |
| 8 | Grupos e insumos | A partir de R$ 1 milhão, o valor quebra: "R$" em uma linha e "1.064.911" na outra | Coluna um pouco mais larga, sem quebra | Leitura limpa no período de um ano | P | Agora |
| 9 | Grupos e insumos | No celular, a conta do Total fica espremida em 4 a 6 linhas. Em 1024 px, há linha que começa com "·" | No celular, a conta ocupa a largura toda, como nas outras linhas. A quebra fica depois do "·" | O Total é a linha mais lida do bloco | P | Agora |
| 10 | Estoque contado | No celular, com muitos grupos, o mapa mostra "Co…", "Mas…", "Pre…" | Bloco pequeno fica sem nome quando ele não cabe. A lista embaixo tem cor, nome e valor | Nome cortado não informa e polui | P | Agora |
| 11 | Grupos e insumos | Na linha Preparos, a barra parece uma caixa vazia: a parte que saiu é fina demais | Largura mínima de 6 px para a parte cheia | Mostra que houve saída, como no Figma | P | Agora |
| 12 | Preço dos insumos | Com menos de cinco linhas, sobra um vazio de até metade do cartão no computador | Distribuir as linhas na altura do cartão, que continua igual ao vizinho | Os dois cartões ficam equilibrados | P | Agora |
| 13 | Filtros das listas | No celular, a primeira linha só aparece a 503 px do topo | Os dois campos de seleção lado a lado | Uma linha a mais na primeira tela | P | Agora |
| 14 | Resultado por mês | A tabela mostra 5 meses, mas o "Total do ano" soma todos, sem avisar | Mostrar todos os meses, até 12. O Figma também mostra 5. Por ciclo, a tabela já chega a 18 linhas. **Muda a D3 da Dashboard 14** | A soma das linhas fecha com o total | P | Agora |
| 15 | Nomes | Lista de pratos: a coluna "Situação" mostra Lucrativo ou Alerta. Em Fichas Técnicas, isso se chama "Saúde", e "Situação" é Ativa ou Inativa | "Saúde". O Figma diz "Situação" | Mesmo nome para a mesma coisa | P | Agora |
| 16 | Nomes | "Em % das vendas de cada ciclo". Vendas, Contagem e CMV por período dizem "Faturamento" | "Em % do faturamento de cada ciclo" (ou "de cada mês"). O Figma diz "vendas" | "Vendas" também é quantidade nesta tela | P | Agora |
| 17 | Campo do período | "CICLOS" e "MESES" | "POR CICLO" e "POR MÊS", como no Figma | Diz que são duas formas de escolher | P | Agora |
| 18 | Campo do período | Em tela de 768 px de altura, a lista corta a última opção, e a explicação do pé só aparece rolando. Com 900 px úteis, tudo cabe | Deixar o pé fixo, como já é no celular, e rolar só as opções | Quem usa notebook vê a explicação e percebe que há mais opções | P | Agora |
| 19 | Celular, todos os blocos | A área de toque dos links tem 15 a 20 px de altura ("Ver todos os preços", nomes de insumos e fornecedores) | 44 px nos links do pé dos cartões e a maior altura possível nos nomes, sem mudar o visual | Menos toque errado | P | Agora |
| 20 | Gráfico de pratos | Prato de custo perto de zero cobre o "R$ 0" do eixo | Manter a bolinha inteira dentro do gráfico | O eixo fica legível | P | Agora |
| 21 | Título das páginas | O Painel usa 28 px, como no Figma. As outras telas do sistema usam 24 px | Usar 24 px também no Painel. **Aqui o Figma e o sistema discordam: o usuário decide** | O título não muda de tamanho ao trocar de tela | P | Agora |
| 22 | Números do topo | Os quatro cartões não levam a lugar nenhum. A especificação (§3.2) previa um destino para cada um | Tocar no cartão leva ao bloco que explica o número, na mesma página | No celular a página tem mais de 5.000 px | M | Depois |

## 2. Fazer depois ou não fazer

| Assunto | Situação | Recomendação |
|---------|----------|--------------|
| "Voltar para Contagem" e "Voltar para Estoque", quando a pessoa veio do Painel | Levam ao outro módulo, sem o período. O botão do navegador volta certo, com a posição e o grupo aberto. Mexe em cinco módulos (M) | Depois |
| "Ver CMV por período" abre todos os ciclos, e não só os do período | A tela da Contagem não tem filtro de datas (M) | Depois |
| CMV % negativo: o número fica por cima da data no gráfico, e o Total diz "160,0% abaixo" | Só acontece com erro grande de contagem (P) | Depois |
| Erro 409 no console ao validar uma contagem | Ver §3 (P, na Contagem) | Depois |
| Margem do tablet: 24 px no sistema, 32 px no Figma | Mudar só o Painel quebraria o padrão das outras telas | Não fazer |

## 3. Investigações pedidas

- **409 ao validar uma contagem:** reproduzido. A validação dá certo. Logo depois, a tela de conferência ainda pergunta pelas pendências (`GET …/pendings`) de uma contagem que já fechou, e o servidor recusa. O pedido de recontagem e o cancelamento já evitam isso (`leaveWith`, em `ReviewView.vue`); a validação não. **O usuário não percebe nada:** o resultado abre com "Contagem validada. O estoque foi baixado.".
- **401 em `/auth/refresh` na primeira visita:** esperado. Sem sessão, a pergunta "já estou logado?" recebe "não", e a tela de login abre.
- **Lista do período em 900 px de altura:** com 900 px úteis cabe inteira. Num notebook de 768 px ela corta, e pouco indica que rola (item 18).

## 4. O que está bom e não deve mudar

- Cores, textos, medidas e ordem dos blocos iguais nos 15 frames comparados lado a lado: 1 a 7, 10, 10-2, 11, 11-1, 12, 13, 13-1 e 14.
- O caminho até a causa: do Painel ao grupo e ao insumo em dois cliques. Voltar pelo navegador mantém período, posição e grupo aberto.
- A conta escrita embaixo de cada grupo, e "Saída sem registro" para quem não lança vendas.
- Ciclo sem CMV % diz o motivo no próprio gráfico. Doze ciclos cabem no computador e no celular.
- Carregando com a forma da tela. Um bloco com erro não derruba os outros.
- Estados sem contagem, primeira contagem e mês vazio: claros e com o próximo passo.
- Teclado do começo ao fim. A verificação automática de acessibilidade (axe) não achou falha em seis telas, inclusive de contraste.
- O gráfico de pratos com 80 pratos, no mouse, no toque e no teclado.

## 5. Não verificado

- Leitor de tela de verdade: só a estrutura que ele lê foi conferida.
- Celular e tablet físicos, Safari e Firefox: só Chromium, com tamanhos simulados.
- Frames 6-1, 8, 9, 10-1, 14-1, 14-2 e 14-3: as situações foram vistas no navegador, mas não comparadas lado a lado com o desenho nesta revisão.
- A causa de perda "Vencida", em lilás: nenhum dos restaurantes de teste a tem.
- Datas das perdas em Movimentações: o limite já anotado na Dashboard 10 (lançamento retroativo) continua.
- As propostas: as imagens "depois" são simulações feitas no navegador, e não código.

## 6. Situação dos itens

Implementados em 2026-12-31, com nota de revisão nas specs. Onde a tela passou a diferir do Figma: [`figma/LINKS.md`](./figma/LINKS.md).

| Item | Situação | Specs | Como ficou, quando difere da proposta |
|------|----------|-------|----------------------------------------|
| 1 | Implementado | 09 | — |
| 2 | Implementado | 05, 13 | — |
| 3 | Implementado | 13, 15 | — |
| 4 | Implementado | 15 | Vale também para a visão "Por grupo" |
| 5 | Implementado | 09 | Com valores de sete dígitos, dois por linha até 1024 px |
| 6 | Implementado | 09 | Sem a linha quando o CMV é negativo |
| 7 | Implementado | 09, 15 | Volta ao bloco da lista, e não ao ponto exato: o período pode ter mudado, e com ele a altura da página |
| 8 | Implementado | 11 | Coluna mais larga só a partir de 1280 px. Abaixo disso, a conta precisa do espaço |
| 9 | Implementado | 11 | Vale também para "Outros" e para os grupos fora do CMV |
| 10 | Implementado | 09 | — |
| 11 | Implementado | 11 | — |
| 12 | Implementado | 13 | — |
| 13 | Implementado | 15 | A partir de 380 px de largura. Abaixo, empilhados, para não cortar o texto |
| 14 | Implementado | 14 | — |
| 15 | Implementado | 15 | — |
| 16 | Implementado | 14 | — |
| 17 | Implementado | 08 | — |
| 18 | Implementado | 08 | — |
| 19 | Implementado | 09 a 15 | Nomes de fornecedores no bloco: 28 px, a altura da linha |
| 20 | Implementado | 12 | — |
| 21 | Implementado | 08, 09, 15 | — |
| 22 | Fora, por decisão do usuário | — | Depois |

**Visto durante a implementação, fora dos 21 itens e sem correção:**

- Lista "Fornecedores" com nomes muito longos: em 1024 e 768 px a tabela rola para o lado.
- Lista "Pratos": em 1024 px a tabela passa 5 px da largura.
- "Preço dos insumos" sem nenhuma linha: sobra espaço embaixo da frase, porque o cartão tem a altura do vizinho.
