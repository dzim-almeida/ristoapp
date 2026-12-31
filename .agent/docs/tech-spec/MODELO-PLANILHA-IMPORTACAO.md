# Modelo de planilha — Importação de pratos e preparos

_Aprovado pelo usuário em 2026-12-30 · versão 2 do modelo (nomes novos, §7)._

Descreve o arquivo Excel que o sistema gera e lê. As regras de negócio estão no [acordo](./ACORDO-IMPORTACAO.md); aqui fica a estrutura que o exemplo aprovado tem. O arquivo de exemplo não é versionado.

## 1. Como o sistema identifica cada campo

- A aba oculta (`veryHidden`) `_ristoapp` guarda, em pares nas colunas A e B: `template` = `ristoapp-recipes`, `version` = `2`, `header_row` = `4`, `first_row` = `5`.
- Nas abas de preenchimento, a **linha 3 fica oculta** e traz a chave técnica de cada coluna (ex.: `lines.gross`). A leitura usa a chave, não o título visível nem a posição da coluna.
- Linha 1: título. Linha 2: explicação. Linha 4: cabeçalho. Dados a partir da linha 5. Painel congelado em `B5`.
- Colunas `*.auto_N` são calculadas pelo Excel, só para ajudar quem preenche. O sistema as ignora.
- O modelo baixado vem **sem as linhas de exemplo** e com as listas reais da empresa.

## 2. Identidade visual

| Elemento | Valor |
|----------|-------|
| Fonte | Arial |
| Cabeçalho obrigatório | Fundo `#DC2626`, texto branco, `*` no título |
| Cabeçalho opcional | Fundo `#475569`, texto branco |
| Cabeçalho automático | Fundo `#E2E8F0` |
| Cor da aba | `#DC2626` nas abas de preenchimento; `#CBD5E1` em Modo de preparo e Listas; `#0F172A` em Comece aqui |

Abas, nesta ordem: Comece aqui (protegida), Preparos, Pratos, Insumos, Conservação, Modo de preparo, Listas (protegida), `_ristoapp`.

## 3. Abas de preenchimento

### Preparos

Explicação (linha 2): "Molhos, massas, bases e tudo que a cozinha prepara e guarda no estoque. Uma linha por preparo, com as quantidades do lote inteiro." Linhas de dados: 5 a 204.

| Col. | Chave | Título | Tipo | Validação no Excel | Dica da célula | Largura |
|---|---|---|---|---|---|---|
| A | `productions.name` | Nome do preparo * | Obrigatório | Até 120 letras | Como vai aparecer no RistoApp. Não pode repetir o nome de outra ficha ou insumo. | 32 |
| B | `productions.category` | Categoria * | Obrigatório | Lista `categorias_producao` | Escolha uma categoria do grupo Preparos. | 25 |
| C | `productions.control_unit` | Unidade * | Obrigatório | Lista `kg,L,un` | kg, L ou un: a unidade em que o preparo é guardado no estoque. | 11 |
| D | `productions.yield_quantity` | Quantidade produzida * | Obrigatório | Número de 0,001 a 999999,999 | Quanto o lote rende, na unidade escolhida. Ex.: 8 (kg). | 16 |
| E | `productions.portions` | Porções do lote | Opcional | Inteiro de 1 a 9999 | Quantas porções o lote rende. Vazio vale 1. | 13 |
| F | `productions.prep_time_minutes` | Tempo de preparo (min) | Opcional | Inteiro de 0 a 5999 | Minutos inteiros. 1 h 30 vira 90. | 16 |
| G | `productions.labor_cost` | Mão de obra do lote (R$) | Opcional | Número de 0 a 9999999 | Valor em reais do lote inteiro. | 17 |
| H | `productions.losses_cost` | Perdas do lote (R$) | Opcional | Número de 0 a 9999999 | Valor em reais do lote inteiro. | 15 |
| I | `productions.min_stock` | Estoque mínimo | Opcional | Número de 0 a 999999,999 | Na unidade do preparo. Pode ficar vazio e ser definido depois no Estoque. | 13 |
| J | `productions.max_stock` | Estoque máximo | Opcional | Número de 0,001 a 999999,999 | Maior que o mínimo. Pode ficar vazio. | 13 |
| K | `productions.description` | Descrição | Opcional | Até 1000 letras | Observações da ficha. Até 1.000 letras. | 48 |
| L | `productions.auto_12` | Conferência | Automático | — | — | 34 |

Fórmulas da linha 5:

- **Conferência**

  ```text
  =IF(TRIM(A5)="","",IF(COUNTIF('Preparos'!$A$5:$A$204,A5)+COUNTIF('Pratos'!$A$5:$A$204,A5)>1,"Nome repetido",IF(COUNTIF(Listas!$A$5:$A$18,A5)>0,"Já existe no Estoque",IF(B5="","Falta a categoria",IF(C5="","Falta a unidade",IF(D5="","Falta a quantidade produzida",IF(COUNTIF('Insumos'!$A$5:$A$2004,A5)=0,"Falta lançar os insumos",IF(COUNTIF('Conservação'!$A$5:$A$604,A5)=0,"Falta a conservação",IF(AND(I5<>"",J5<>"",J5<=I5),"Máximo deve passar do mínimo","Pronto")))))))))
  ```

### Pratos

Explicação (linha 2): "O que é vendido ao cliente. Uma linha por prato. Se a ficha rende mais de 1 prato, diga quantos: o RistoApp divide para você." Linhas de dados: 5 a 204.

| Col. | Chave | Título | Tipo | Validação no Excel | Dica da célula | Largura |
|---|---|---|---|---|---|---|
| A | `dishes.name` | Nome do prato * | Obrigatório | Até 120 letras | Como vai aparecer no RistoApp. Não pode repetir o nome de outra ficha. | 32 |
| B | `dishes.category` | Categoria * | Obrigatório | Lista `categorias_pratos` | Escolha uma categoria do grupo Pratos. | 22 |
| C | `dishes.menu_price` | Preço de venda (R$) * | Obrigatório | Número de 0,01 a 9999999 | Preço de 1 prato. Não é dividido pelo rendimento. | 17 |
| D | `dishes.batch_dishes` | Rende quantos pratos | Opcional | Inteiro de 1 a 9999 | Quantos pratos saem com os insumos que você lançou. Vazio vale 1. | 16 |
| E | `dishes.markup` | Markup | Opcional | Número de 0,01 a 999,99 | Vazio vale 2,80. | 10 |
| F | `dishes.serving_container` | Recipiente de serviço | Opcional | Até 80 letras | Onde o prato é servido ou enviado. Ex.: Marmita 500 ml. | 24 |
| G | `dishes.prep_time_minutes` | Tempo de preparo (min) | Opcional | Inteiro de 0 a 5999 | Minutos inteiros. 1 h 30 vira 90. | 16 |
| H | `dishes.labor_cost` | Mão de obra (R$) | Opcional | Número de 0 a 9999999 | Valor da ficha inteira. O RistoApp divide pelo rendimento. | 15 |
| I | `dishes.additional_costs` | Gastos adicionais (R$) | Opcional | Número de 0 a 9999999 | Embalagem, gás e outros, da ficha inteira. O RistoApp divide pelo rendimento. | 16 |
| J | `dishes.description` | Descrição | Opcional | Até 1000 letras | Observações da ficha. Até 1.000 letras. | 48 |
| K | `dishes.auto_11` | Conferência | Automático | — | — | 34 |

Fórmulas da linha 5:

- **Conferência**

  ```text
  =IF(TRIM(A5)="","",IF(COUNTIF('Preparos'!$A$5:$A$204,A5)+COUNTIF('Pratos'!$A$5:$A$204,A5)>1,"Nome repetido",IF(B5="","Falta a categoria",IF(C5="","Falta o preço de venda",IF(COUNTIF('Insumos'!$A$5:$A$2004,A5)=0,"Falta lançar os insumos",IF(N(D5)>1,"Pronto: será dividido por "&D5,"Pronto"))))))
  ```

### Insumos

Explicação (linha 2): "O que vai em cada ficha. Uma linha por insumo. Um prato pode usar um preparo desta planilha: escolha pelo nome." Linhas de dados: 5 a 2004.

| Col. | Chave | Título | Tipo | Validação no Excel | Dica da célula | Largura |
|---|---|---|---|---|---|---|
| A | `lines.recipe` | Ficha * | Obrigatório | Lista `fichas` (só avisa) | Escolha o preparo ou o prato que você cadastrou nas outras abas. | 32 |
| B | `lines.item` | Insumo ou preparo * | Obrigatório | Lista `insumos` (só avisa) | Escolha um insumo do Estoque ou um preparo desta planilha. | 32 |
| C | `lines.unit` | Unidade * | Obrigatório | Lista `unidades` | kg, g, L, ml ou un. | 11 |
| D | `lines.gross` | Quantidade bruta * | Obrigatório | Número de 0,001 a 999999,999 | Antes de limpar e aparar. | 14 |
| E | `lines.net` | Quantidade líquida | Opcional | Número de 0,001 a 999999,999 | Depois de limpar e aparar. Preencha esta ou o fator de correção. | 14 |
| F | `lines.correction_factor` | Fator de correção | Opcional | Número de 1 a 99,99 | A partir de 1,00. Vazio, vale o do cadastro do insumo. | 12 |
| G | `lines.auto_7` | Unidade no estoque | Automático | — | — | 12 |
| H | `lines.auto_8` | Conferência | Automático | — | — | 34 |

Fórmulas da linha 5:

- **Unidade no estoque**

  ```text
  =IF(B5="","",IFERROR(INDEX(Listas!$B$5:$B$18,MATCH(B5,Listas!$A$5:$A$18,0)),IFERROR(INDEX('Preparos'!$C$5:$C$204,MATCH(B5,'Preparos'!$A$5:$A$204,0)),"")))
  ```
- **Conferência**

  ```text
  =IF(AND(A5="",B5=""),"",IF(A5="","Falta a ficha",IF(COUNTIF('Preparos'!$A$5:$A$204,A5)+COUNTIF('Pratos'!$A$5:$A$204,A5)=0,"Ficha não está nas abas",IF(B5="","Falta o insumo",IF(AND(A5=B5,COUNTIF('Preparos'!$A$5:$A$204,B5)>0),"A ficha não pode usar ela mesma",IF(COUNTIF(Listas!$A$5:$A$18,B5)+COUNTIF('Preparos'!$A$5:$A$204,B5)=0,"Insumo não cadastrado",IF(C5="","Falta a unidade",IF(D5="","Falta a quantidade bruta",IF(N(E5)>N(D5),"Líquida maior que a bruta",IF(AND(E5<>"",F5<>""),IF(ABS(D5/E5-F5)>0.01,"Líquida e fator não batem","Pronto"),"Pronto"))))))))))
  ```

### Conservação

Explicação (linha 2): "Como cada preparo é guardado e por quanto tempo. Todo preparo precisa de ao menos uma linha; a primeira é o modo padrão." Linhas de dados: 5 a 604.

| Col. | Chave | Título | Tipo | Validação no Excel | Dica da célula | Largura |
|---|---|---|---|---|---|---|
| A | `shelf_lives.recipe` | Preparo * | Obrigatório | Lista `producoes` (só avisa) | Escolha um preparo da aba Preparos. | 32 |
| B | `shelf_lives.mode` | Modo de conservação * | Obrigatório | Lista `modos` | Escolha um modo ativo da sua empresa. | 24 |
| C | `shelf_lives.value` | Prazo | Opcional | Inteiro de 1 a 8760 | Número inteiro. Vazio, vale o prazo padrão do modo. | 10 |
| D | `shelf_lives.unit` | Horas ou dias | Opcional | Lista `horas,dias` | Preencha junto com o prazo. | 13 |
| E | `shelf_lives.auto_5` | Prazo padrão do modo | Automático | — | — | 16 |
| F | `shelf_lives.auto_6` | Prazo máximo | Automático | — | — | 16 |

Fórmulas da linha 5:

- **Prazo padrão do modo**

  ```text
  =IF(B5="","",IFERROR(INDEX(Listas!$H$5:$H$7,MATCH(B5,Listas!$F$5:$F$7,0)),"Modo não cadastrado"))
  ```
- **Prazo máximo**

  ```text
  =IF(B5="","",IFERROR(INDEX(Listas!$I$5:$I$7,MATCH(B5,Listas!$F$5:$F$7,0)),"Modo não cadastrado"))
  ```

### Modo de preparo

Explicação (linha 2): "Opcional. Uma linha por passo, na ordem em que a cozinha faz." Linhas de dados: 5 a 1004.

| Col. | Chave | Título | Tipo | Validação no Excel | Dica da célula | Largura |
|---|---|---|---|---|---|---|
| A | `steps.recipe` | Ficha * | Obrigatório | Lista `fichas` (só avisa) | Escolha o preparo ou o prato. | 32 |
| B | `steps.text` | Passo * | Obrigatório | Até 2000 letras | Um passo por linha. Até 2.000 letras. | 90 |
| C | `steps.auto_3` | Ordem | Automático | — | — | 9 |

Fórmulas da linha 5:

- **Ordem**

  ```text
  =IF(A5="","",COUNTIF(A$5:A5,A5))
  ```

## 4. Aba Listas

Cabeçalho na linha 4, dados a partir da 5. Só leitura.

| Col. | Conteúdo |
|---|---|
| A | Insumos do Estoque |
| B | Unidade no estoque |
| C | Categorias de Pratos |
| D | Categorias de Preparos |
| E | Unidades |
| F | Modos de conservação |
| G | Temperatura |
| H | Prazo padrão |
| I | Prazo máximo |
| K | Auxiliar: nomes das abas Preparos e Pratos, em sequência (lista `fichas`) |
| L | Auxiliar: insumos do Estoque seguidos dos preparos deste arquivo (lista `insumos`) |

Nomes definidos no exemplo (o fim de cada intervalo depende do tamanho das listas da empresa):

```text
categorias_producao = Listas!$D$5:$D$6
categorias_pratos = Listas!$C$5:$C$9
modos = Listas!$F$5:$F$7
unidades = Listas!$E$5:$E$9
producoes = OFFSET('Preparos'!$A$5,0,0,MAX(1,COUNTIF('Preparos'!$A$5:$A$204,"?*")),1)
fichas = OFFSET(Listas!$K$5,0,0,MAX(1,COUNTIF(Listas!$K$5:$K$404,"?*")),1)
insumos = OFFSET(Listas!$L$5,0,0,MAX(1,COUNTIF(Listas!$L$5:$L$218,"?*")),1)
```

## 5. Texto da aba Comece aqui

- Importar pratos e preparos
- Preencha as abas em vermelho, salve e envie o arquivo em Fichas Técnicas > Importar fichas.
- Passo a passo
- 1 · Preparos · Cadastre o que a cozinha prepara e guarda: molhos, massas, bases. Se não tiver, deixe a aba vazia.
- 2 · Pratos · Cadastre o que é vendido ao cliente. Se a ficha rende 8 pratos, escreva 8 em "Rende quantos pratos".
- 3 · Insumos · Diga o que vai em cada ficha, uma linha por insumo. A ficha e o insumo saem das listas.
- 4 · Conservação · Diga como cada preparo é guardado: refrigerado, congelado ou quente.
- 5 · Modo de preparo · Se quiser, escreva os passos de cada ficha, um por linha.
- Como ler as cores
- Aa · Obrigatório · Título vermelho com *. Sem esse campo, a ficha não entra.
- Aa · Opcional · Título cinza-escuro. Pode ficar vazio.
- Aa · Automático · Título cinza-claro. A planilha preenche sozinha; não digite aqui.
- Antes de enviar
- ! · Insumo fora da lista · Cadastre no Estoque e baixe o modelo de novo. A importação não cria insumos.
- ! · Prato que rende mais de 1 · Lance as quantidades da ficha inteira. O preço de venda continua sendo o de 1 prato.
- ! · Ficha que já existe · É ignorada: a importação só cadastra fichas novas.
- ! · Limites · Até 200 fichas e 5 MB por arquivo, em Excel (.xlsx). Não renomeie as abas.

## 6. O que foi conferido

- Recalculada no LibreOffice sem erro de fórmula; 11 erros propositais apontados pela coluna Conferência.
- **Não verificado:** abertura no Excel.
- Os intervalos das fórmulas citam o tamanho das listas do exemplo (`$A$5:$A$18`, 14 insumos). O gerador precisa calculá-los.
- **Revisto em 2026-12-30** ([verificação](./VERIFICACAO-IMPORTACAO.md), achados 4 e 15): a Conferência de Ingredientes só recusa a ficha que usa ela mesma quando o nome é de uma produção, e as quantidades usam o formato "Geral". As duas mudanças foram recalculadas no LibreOffice.

## 7. Versões

| Versão | O que mudou | O sistema lê? |
|--------|-------------|---------------|
| 1 | Modelo aprovado em 2026-12-30, com as abas "Produções" e "Ingredientes" | Não: `IMPORT_TEMPLATE_INVALID`, a mesma mensagem do modelo em blocos |
| 2 | Nomes da [ADR-005](../inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md) do `inventory`: "Preparos", "Insumos", "Preço de venda", "Recipiente de serviço". Chaves, limites e aparência iguais | Sim |
