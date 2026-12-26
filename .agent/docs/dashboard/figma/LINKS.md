# Dashboard — frames no Figma

_2026-12-26 · Três propostas da tela principal do Painel (`/painel`), desktop 1280, para o usuário escolher uma. Estados, tablet e celular ficam para depois da escolha._

Arquivo: `uQ1EIUdvEy6pG1Uu570cXb` · página **Painel • 3 propostas (26-12-2026)** (`2171:2297`). As outras páginas do arquivo não foram alteradas.

Conteúdo: o exemplo da [especificação, §10](../ESPECIFICACAO-DO-MODULO.md#10-exemplo-completo) (Novembro · 2 ciclos · 26/10 a 03/12, comparado com outubro), com os nomes da §3.1.

## Frames

| Frame | node-id | Link | Ideia |
|-------|---------|------|-------|
| Proposta A · Seções por pergunta | `2171:2346` | [abrir](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2171-2346) | Segue a organização aprovada (VISÃO §10), em cards: números principais, Onde foi gasto, O que pesou, Por que encareceu e Como evoluiu. É a evolução direta do Figma atual. |
| Proposta B · A conta do período | `2171:2498` | [abrir](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2171-2498) | O bloco Previsto e gasto abre a página como uma conta (previsto + perdas + não explicado = CMV do período). Os passos 1 a 5 abaixo explicam cada parte. |
| Proposta C · Evolução primeiro | `2171:2650` | [abrir](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2171-2650) | O resultado por ciclo abre a página, e os números principais são abas que trocam a medida do gráfico. Os demais blocos vêm como tabelas compactas com linha de total. |
| Filtro aberto (serve às três) | `2171:2802` | [abrir](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2171-2802) | Um só filtro: Por ciclo, Por mês e Ciclo em aberto. As datas e os ciclos ficam dentro do campo, a comparação fica ao lado, e a mensagem do período aparece no fim da lista. |
| Componentes do Painel | `2171:2298` | [abrir](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2171-2298) | Os componentes locais usados nas propostas, como instâncias. |

Acima de cada frame, no canvas, há uma nota com a ideia e os dados fictícios.

## Dados fictícios

O exemplo só traz os 2 ciclos de novembro. Para mostrar a comparação, as propostas acrescentam outubro com valores coerentes com a variação do exemplo: CMV % de 30,8%, gasto acima do previsto de 8,4% do CMV e estoque de R$ 20.200 em 26/10.

| Contagem | Ciclo | Estoque contado | CMV | CMV % | Gasto acima do previsto | Onde aparece |
|----------|-------|-----------------|-----|-------|--------------------------|--------------|
| CT-0012 · 12/10 | 28/09 a 12/10 | R$ 19.800 | R$ 14.600 | 30,5% | 8,0% do CMV | Gráficos de A e C; tabela de C |
| CT-0015 · 26/10 | 12/10 a 26/10 | R$ 20.200 | R$ 15.200 | 31,1% | 8,8% do CMV | Gráficos de A e C; tabela de C |
| Outubro (soma) | 28/09 a 26/10 | R$ 20.200 | R$ 29.800 | 30,8% | 8,4% do CMV | Linha de comparação de B |

Também são cálculos sobre os dados do exemplo, e não métricas novas: a divisão de cada barra de A e B entre o previsto pelas fichas e o que ficou acima dele (CMV % × gasto acima do previsto em % do CMV), e "R$ 810,50 a mais" nos 3 maiores aumentos de preço (soma da diferença paga).

## Componentes

**Reaproveitados** (copiados da página "Painel • Versão final (07-12-2026)", `1913:1251`): menu lateral (`Aside - LeftSidebar`), barra superior com breadcrumb (`Header - TopBar`) e rodapé (`GlobalFooter`).

**Equivalentes aos Base\* do sistema**, desenhados com os tokens do `style.css`:

| Na proposta | Componente do código |
|-------------|----------------------|
| Cards dos números principais | `BaseStatCard` |
| Cards dos blocos | `BaseCard` (raio 16, `shadow-card`) |
| Tabelas, com cabeçalho, linhas e linha de total | `BaseTable` |
| Selo Lucrativo, Equilibrado e Alerta (componente local `BaseBadge · Selo do prato`) | `BaseBadge` pill e uppercase |
| Link "Ver todos ›" (componente local `BaseLink · Ver todos`) | `BaseLink` |
| Campo do período e lista aberta | `BaseSelect` |
| Escolha do mês na lista aberta | `BaseSegmentedControl` |
| Mensagem do período e notas | `BaseAlert` (tom neutro) |

**Novos** (nenhum componente existente serve):

| Componente | Para quê | Onde |
|------------|----------|------|
| `PainelVariacao` (Ruim, Bom, Neutra) | Seta e valor da variação contra o período de comparação: a cor diz se é bom ou ruim, e a seta e o valor dizem quanto | A, B, C |
| `Painel / Cabeçalho da página (B compacto)` | Título e filtro único, com as datas e os ciclos dentro do campo e a comparação ao lado | A, B, C e filtro |
| Barra de composição do CMV | Previsto (verde), perdas (vinho) e não explicado (contorno vinho tracejado) numa barra | A, B |
| Conta do período | Extrato em A; quatro caixas com `+` e `=` em B (como o `CycleCmvCard` da Contagem) | A, B |
| Gráfico de CMV % por ciclo, com a faixa do mês de comparação | A e C (barras simples em C, com o CMV % do mês tracejado); barra empilhada dentro da tabela em B | A, B, C |
| Abas de números que comandam o gráfico | Um número por vez no gráfico | C |

**Cores:** só os tokens do `style.css`, mais as duas cores de gráfico aprovadas no GC (`1765:1641`, opção B): vinho `#991B1B` (o mesmo `--rs-danger-text`) e verde `#4B806C`, que ainda não é token. Na implementação, o verde vira um token novo, como `--rs-chart-expected`.

## Pontos fortes e fracos

| Proposta | Ponto forte | Ponto fraco |
|----------|-------------|-------------|
| A | Familiar, segue à risca a organização aprovada, e cada pergunta tem a sua resposta | É a mais longa (2529 px), e o gráfico só aparece no fim |
| B | Conta a história do período numa conta que fecha na tela, e liga cada bloco a uma parte dela | Concentra muito no topo, e a ordem das seções muda a organização aprovada |
| C | Mostra se melhorou ou piorou logo no início, e as tabelas compactas cabem mais na tela | O gráfico tem poucos ciclos num mês só, e a aba Vendas não comanda o gráfico |

## Em aberto

1. **Linhas de total repetem números principais.** Grupos e insumos (CMV, estoque final e compras), Previsto e gasto (CMV do período) e Fornecedores (compras recebidas) fecham a conta na linha de total. Manter as linhas de total ou tirar os números repetidos?
2. **Cor do valor nos números principais.** Segui o P1-A: o valor e a variação ficam vinho quando pioraram. Pode pesar com CMV % e gasto acima do previsto juntos em vinho. Pintar só a variação?
3. **Perdas por causa com 6 linhas.** As causas são um conjunto fixo, e a soma precisa fechar R$ 1.500. Por isso, não segui o limite de 5 itens.
4. **Mês de comparação.** A, B e C mostram outubro esmaecido ou numa faixa à parte. Isso fica dentro do "um filtro, um período", ou é visto como um segundo tempo na tela?
5. **Preço dos insumos.** O exemplo só traz aumentos. Falta decidir como as baixas aparecem: na mesma lista, depois dos aumentos, ou em abas Aumentos e Baixas.
