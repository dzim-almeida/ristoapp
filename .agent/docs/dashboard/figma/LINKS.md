# Dashboard — frames no Figma

_2026-12-26 · **Escolhida: Proposta D · Visual**, com o filtro aberto. É a versão do Painel (`/painel`) que segue para os ajustes finais. Desktop 1280; tablet e celular ficam para depois dos ajustes._

Arquivo: `uQ1EIUdvEy6pG1Uu570cXb` · página **Painel • 3 propostas (26-12-2026)** (`2171:2297`). As outras páginas do arquivo não foram alteradas.

Conteúdo: o exemplo da [especificação, §10](../ESPECIFICACAO-DO-MODULO.md#10-exemplo-completo) (Novembro · 2 ciclos · 26/10 a 03/12, comparado com outubro), com os nomes da §3.1.

## Frames em uso

| Frame | node-id | Link | Ideia |
|-------|---------|------|-------|
| Proposta D · Visual | `2196:2530` | [abrir](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2196-2530) | A organização aprovada, com gráfico onde ele responde mais rápido e tabela só onde o número exato importa. Inspirada no D1 (`1913:1251`) e no P1 (`1677:1513`). Todas as seções têm título com linha de apoio, e uma seção nova, "Estoque contado", vem antes das outras. Em "Onde foi gasto", o fluxo "CMV do período por caminho" ocupa a largura toda, com Perdas por causa logo abaixo; os dois cards têm título à esquerda e total à direita (27/12). |
| Filtro aberto · Proposta D | `2171:2802` | [abrir](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2171-2802) | Um só filtro: Por ciclo, Por mês (ano com setas e lista de meses, com "sem ciclo completo" nos meses vazios) e Ciclo em aberto. A mensagem do período fica no fim da lista. O fundo é o topo da D. |
| D · Para onde foi o CMV · fluxo | `2211:2607` | [abrir](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2211-2607) | **Escolhido (27/12).** Fluxo do CMV do período para vendas, produção, perdas e não explicado, com só o valor em R$ em cada caminho e sem destaque para nenhum. Sem comparação com períodos anteriores. Sem vendas, mesma forma: Vendas vazio e o resto como "Saída sem registro". |
| D · Composição do CMV (antigo placar) | `2215:2607` (linha `2213:2610`) | [abrir](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2215-2607) | **Escolhido (27/12).** Valor total do CMV à vista no cabeçalho, barra de composição e uma linha por parte com o valor em R$, sem linha de total no fim e sem destaque para nenhuma parte. Sem comparação com períodos anteriores. Com e sem vendas. |
| Componentes do Painel | `2171:2298` | [abrir](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2171-2298) | Os componentes locais usados nos frames, como instâncias. |

**Decisão de especificação pendente:** dividir o CMV em vendas e produção, e o nome "Saída sem registro", não estão na especificação. Os valores por caminho nos dois frames são fictícios. Por pedido do usuário (27/12), estes dois frames não mostram comparação com meses ou períodos anteriores; isso diverge da §2.3 da especificação, que prevê variação em CMV %, gasto acima do previsto e estoque, e precisa ser registrado nela.

Acima de cada frame, no canvas, há uma nota com a ideia e os dados fictícios.

## Descartadas

Na seção **Descartadas** (`2201:2567`), no fim da mesma página, só para consulta. Não são referência para a implementação. As seções abaixo de "Proposta D" descrevem as regras visuais e os componentes das três propostas originais; o que vale para a D está na seção dela e nas regras comuns.

| Frame | node-id | Ideia |
|-------|---------|-------|
| Proposta A · Seções por pergunta | `2171:2346` | A organização aprovada, em cards e tabelas |
| Proposta B · A conta do período | `2171:2498` | Previsto e gasto como conta no topo |
| B · Último ciclo | `2193:2485` | A B no último ciclo (09/11 a 03/12) |
| B · Sem vendas | `2193:3838` | A B para quem nunca lançou vendas |
| Proposta C · Evolução primeiro | `2171:2650` | Gráfico por ciclo no topo, com abas |
| D · Topo revisado e 3 alternativas do quadro do CMV | `2202:2567` | Medidor, "a cada R$ 100 vendidos" e ponte de outubro para novembro (os cards simples e a barra de Perdas por causa seguem na D) |
| D · Quadro do CMV com e sem vendas | `2204:2587` | Barra com chamadas, não aprovada |
| D · Gráfico principal do CMV · 3 opções | `2209:2592` | Barra com lupa, anel com o total no centro e lista de barras |
| D · Para onde foi o CMV · mais exemplos | `2212:2607` | Copo do CMV e mapa de calor por ciclo (o placar saiu para `2215:2607`) |

## Proposta D · cada bloco e o seu gráfico

| Bloco | Forma | Por quê |
|-------|-------|---------|
| Números principais | Cards simples (revisão de 26/12): CMV do período, Estoque contado, Compras recebidas e Perdas registradas, cada um com ícone, valor e uma linha de apoio. Só o estoque mostra variação (neutra) | O dono lê os quatro números de uma vez |
| Estoque contado (seção nova, antes de "Onde foi gasto") | Card em duas colunas: à esquerda, o valor em destaque (R$ 20.500, contagem de 03/12 · CT-0021) e o link para o detalhe; à direita, o mapa de blocos por grupo, em que a área de cada bloco é o valor: Carnes R$ 7.900 (38,5%), Bebidas R$ 4.500 (22,0%), Secos R$ 3.600 (17,6%), Laticínios R$ 2.400 (11,7%) e Hortifrúti R$ 2.100 (10,2%). Paleta própria, ligada aos alimentos: Carnes `#7A4E3A`, Bebidas `#1F7A87`, Secos `#C08A3E`, Laticínios `#E6C98C`, Hortifrúti `#B9D1A3`; texto branco nos dois primeiros e escuro nos demais (AA). Não repete o vinho das perdas nem o verde do previsto. Sem observação sobre Limpeza (retirada de propósito) | Mostra de uma vez onde está o dinheiro parado; os valores são o estoque final de cada grupo da especificação |
| CMV do período por caminho | Fluxo (27/12), com título "CMV do período por caminho", subtítulo "Vendas, produção, perdas e não explicado" e o total à direita: o CMV do período se abre em vendas, produção, perdas e não explicado, com a espessura de cada faixa pelo valor e só o valor em R$ em cada caminho, sem destaque nem comparação. Substitui a grade "a cada R$ 100 vendidos" | O dono vê de onde saiu o CMV sem ler números |
| Perdas por causa | Barra de composição com o total e a legenda (causa e valor). Cores por causa, com a nota "Cores identificam causas, não gravidade." | Composição, valor e categorias, sem detalhe a mais |
| Grupos e insumos | Tabela visual: cada linha tem a barra do que estava disponível (inicial + compras), dividida em "saiu" (CMV) e "ficou" (estoque final), com a conta escrita embaixo, mais CMV e % do CMV, linha de total e Limpeza à parte | Precisão de tabela com leitura de gráfico |
| Pratos | Matriz: CMV % do prato (eixo horizontal, com as faixas Lucrativo, Equilibrado e Alerta) × custo pela ficha (eixo vertical); o tamanho do círculo é a quantidade vendida, e cada prato tem rótulo com os três valores | Mostra de uma vez o prato caro e o prato em alerta |
| Preço dos insumos | Barras da diferença paga, com a variação em selo e "antes → agora" embaixo | Ordena pelo que custou mais |
| Fornecedores | Rosca das compras recebidas (R$ 43.400 no centro) com legenda em R$ e %, e um destaque para o pago acima do menor preço | Participação de cada um, e onde se pagou caro |
| Resultado por ciclo | Área entre o previsto pelas fichas (verde) e o CMV % (vinho), em % das vendas, com a diferença em pontos em cada ciclo, mais a tabela dos ciclos do período (essencial para abrir a contagem) | Evolução do previsto e do gasto juntos, como no "Teórico × Real" do P1 |

Componentes novos da D: grade de R$ 100 (waffle), barra de composição por categoria, medidor e ponte (alternativas), tabela visual com barra empilhada por linha, matriz de dispersão com faixas, rosca com legenda e gráfico de área entre duas linhas. Os valores da grade são o previsto, as perdas e o não explicado divididos pelas vendas (R$ 134.700), arredondados a R$ 0,10. A ponte (alternativa 3) é uma leitura nova: separa a alta do CMV % em previsto (+0,7 ponto) e acima do previsto (+0,5 ponto) e precisa de aprovação. Nos gráficos, o previsto por ciclo é calculado como CMV % × (1 − gasto acima do previsto em % do CMV); não é uma métrica nova.

## Regras visuais aplicadas nas três

- **Cor:** o valor dos números principais e dos totais fica em `--rs-text`. Só a variação leva vinho (piorou) ou verde (melhorou); o estoque tem variação neutra. O vinho fica para perda e piora, e o CMV do período não é vinho.
- **Gasto acima do previsto:** a variação fica junto do percentual: "9,7% do CMV · ↑ +1,3 ponto vs. outubro".
- **Não explicado:** hachura no mesmo vinho das perdas, na barra e no marcador.
- **Evolução:** linha com pontos rotulados e eixo ajustado aos dados (28% a 34%). O período de comparação aparece esmaecido e com rótulo no gráfico, mas não nas tabelas.
- **Grupos e insumos:** sempre em largura total (960), com a seta de abrir o grupo e a linha "Limpeza · fora do CMV / Estoque não contado; só as compras". A barra de % do CMV usa o azul `#6E91BE` da paleta do D1 (`1913:1251`), e o trilho representa 100%.
- **Preço dos insumos:** "Maior diferença paga primeiro", uma lista só, e a nota "Estes 3 insumos custaram R$ 810,50 a mais.".
- **Linhas de total e as 6 causas de perda** ficam.

## Dados fictícios

O exemplo só traz os 2 ciclos de novembro. Todas as contas abaixo fecham.

| Onde | O que é fictício |
|------|------------------|
| Gráficos de A, B e C | Ciclos de outubro: CT-0012 (28/09 a 12/10, CMV % 30,5%) e CT-0015 (12/10 a 26/10, 31,1%), coerentes com outubro em 30,8% |
| Filtro aberto | A quantidade de ciclos por mês, de janeiro a outubro |
| B · Último ciclo | Vendas de R$ 84.500 (24 dias) e estoque inicial de R$ 19.600 em 09/11. Também: compras de R$ 28.100 e previsto de R$ 24.290, com perdas de R$ 1.000 e não explicado de R$ 1.910. Ainda: grupos, causas de perda, pratos (mesmo custo e CMV % de novembro, com quantidades menores), preços e fornecedores. Da §10 vêm o CMV de R$ 27.200, o CMV % de 32,2%, o gasto acima do previsto de 10,7% e o estoque de R$ 20.500 |
| B · Sem vendas | O estoque contado de outubro no gráfico (R$ 19.800 e R$ 20.200) |

Também são cálculos sobre os dados do exemplo, e não métricas novas: "R$ 810,50 a mais" (soma da diferença paga dos 3 insumos) e, na C, a linha de total "Novembro · 2 ciclos" da tabela de ciclos.

## Componentes

**Reaproveitados** (copiados da página "Painel • Versão final (07-12-2026)", `1913:1251`): menu lateral, barra superior com breadcrumb e rodapé.

**Equivalentes aos Base\* do sistema**, desenhados com os tokens do `style.css`. Três deles precisam de extensão ou de componente novo:

| Na proposta | Componente do código | Precisa de |
|-------------|----------------------|------------|
| Cards dos números principais e números menores da B | `BaseStatCard` | Extensão: o ícone deixa de ser obrigatório, e o card ganha um espaço para a variação (`PainelVariacao`) e um tamanho compacto |
| Campo do período e lista aberta | `BaseSelect` | Componente novo ou extensão: o `BaseSelect` não tem grupos de opções ([aprendizado de 2026-12-12](../../_shared/learn/2026-12-12-select-has-no-groups-nor-multiselect.md)), nem ano com setas e grade de meses com um estado por mês |
| Tabelas, inclusive as compactas da C | `BaseTable` | Extensão: variante compacta (linhas de 7 px), linha de total, linha à parte (fora do CMV, sem fornecedor) e coluna com barra |
| Cards dos blocos | `BaseCard` | — |
| Selo Lucrativo, Equilibrado e Alerta | `BaseBadge` pill e uppercase | — |
| Link "Ver todos ›", "Ver pratos ›" etc. | `BaseLink` | — |
| Mensagem do período e notas | `BaseAlert` (tom neutro) | — |

**Novos** (nenhum componente existente serve):

| Componente | Para quê | Onde |
|------------|----------|------|
| `PainelVariacao` (Ruim, Bom, Neutra) | Seta e valor da variação contra o período de comparação | Todas |
| `Painel / Cabeçalho da página (B compacto)` | Título e filtro único, com as datas e os ciclos dentro do campo e a comparação ao lado | Todas |
| Barra de composição do CMV | Previsto (verde), perdas (vinho) e não explicado (hachura vinho) | A, B, C |
| Conta do período | Extrato em A; quatro caixas com `+` e `=` e links em B; uma linha de quatro colunas em C | A, B, C |
| Gráfico de linha por ciclo, com a faixa do período de comparação | CMV % por ciclo (estoque contado na B sem vendas) | A, B, C |
| Abas de números que comandam o gráfico | Uma medida por vez no gráfico | C |
| Barra de participação | Trilho de 100% com a barra azul (% do CMV) ou vinho (parte das perdas) | Todas |

**Cores:** só os tokens do `style.css`, mais três cores de gráfico já aprovadas: vinho `#991B1B` (o mesmo `--rs-danger-text`), verde `#4B806C` (GC `1765:1641`) e azul `#6E91BE` (paleta do D1). O verde e o azul ainda não são tokens e entram no `style.css` na implementação.

## Pontos fortes e fracos

| Proposta | Ponto forte | Ponto fraco |
|----------|-------------|-------------|
| A | Familiar, segue à risca a organização aprovada, e cada pergunta tem a sua resposta | A mais longa (cerca de 3100 px), e a evolução só aparece no fim |
| B | O resultado e a conta do período no topo, com links que levam a cada parte. Funciona no último ciclo e sem vendas sem mudar a estrutura | Da metade para baixo fica igual à A, e o card do topo é alto |
| C | Mostra cedo se melhorou ou piorou, e as tabelas compactas cabem mais na tela | No último ciclo, o gráfico terá só dois pontos; as abas são um componente novo |

## Em aberto

1. **B sem vendas:** o gráfico mostra o estoque contado por ciclo, porque o CMV % não existe sem vendas e o CMV em R$ não se compara entre ciclos de durações diferentes. Está bom assim, ou sai o gráfico e fica só a tabela?
2. **Último ciclo:** com um ciclo só, o gráfico tem dois pontos (o ciclo anterior esmaecido e o atual). Vale manter o gráfico nesse caso?
3. **Aba selecionada da C:** usa o destaque do app (vermelho a 5%, com a borda inferior na cor da marca). Confirmar que não é lida como "ruim".
4. **Pratos na A e na B:** a tabela em largura total deixa espaço entre as colunas. A alternativa é pô-la ao lado de outro bloco, mas aí ela sai da seção dela.
