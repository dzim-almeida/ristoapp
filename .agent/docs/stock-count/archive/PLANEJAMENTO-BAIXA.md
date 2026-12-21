# Baixa de estoque por contagem — como o sistema vai se comportar

> **Arquivado em 2026-12-10.** Substituído pelo funcionamento atual. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../SUMMARY.md); decisões: [COMO-FUNCIONA.md](../COMO-FUNCIONA.md).

> **Substituído (2026-11-30)** pelo [planejamento da contagem e da etiqueta](../COMO-FUNCIONA.md). Descreve o modelo anterior. O [PDF da proposta](anexos/Proposta_e_Riscos_Baixa_por_Contagem.pdf) também é do modelo anterior.

_2026-11-30 · Roteiro de validação do planejamento aprovado. **Nada disto está implementado.**_

Este documento explica o planejamento e serve para validá-lo passo a passo. Não cria regra: em caso de diferença, vale o [acordo da baixa](ACORDO-BAIXA.md) (decisões 38 a 80) e a [ADR-001](adr/ADR-001-CONTAGEM-COMO-DONA-DA-BAIXA.md).

**Como validar.** Cada passo tem um código: **S** (semana simulada), **E** (caso especial), **T** (tela) e **A** (ponto que a simulação abriu). Para mudar algo, responda pelo código, por exemplo "E7 muda: ...". Os números entre parênteses são as decisões do acordo. Os exemplos são fictícios.

| Parte | Conteúdo |
|-------|----------|
| 1 a 3 | O que muda e quem baixa cada coisa |
| 4 | Uma semana inteira, com os saldos a cada passo |
| 5 | Dezoito casos especiais |
| 6 | O que cada papel vê |
| 7 a 9 | CMV, análise e valores provisórios |
| 10 | **Pontos que a simulação abriu e que precisam de você** |
| 11 a 14 | Limites, entrega, evolução e glossário |

---

## 1. Resumo

O cliente não quer que as vendas baixem o estoque. Hoje elas são a única baixa do que vai ao prato final. O planejamento dá um dono a cada consumo:

- a **OP** continua baixando o insumo que vira semi-preparado, como hoje;
- a **saída de serviço** (QR + PIN) baixa o semi-preparado usado no prato final ou perdido;
- a **contagem** baixa o consumo direto do bruto e da revenda;
- as **vendas** só servem para comparar o consumo com o esperado.

## 2. O que muda

| Tema | Hoje | Depois |
|------|------|--------|
| Lançar vendas | Baixa o estoque e gera divergências | Só análise. Não mexe no estoque |
| Validar contagem | Só mostra a diferença; o ajuste é item a item | Baixa bruto e revenda de uma vez |
| Referência da contagem | Saldo da abertura da rodada | Saldo do momento em que cada item foi medido |
| Movimento durante a contagem | Aceite sem explicação | Admin diz se foi antes ou depois da medição |
| Erro em contagem validada | Nova contagem corretiva | Estorno da contagem inteira, e corretiva |
| Semi-preparado no prato final | Baixado pela venda | Saída de serviço por QR |
| Separação para OP | QR, consumida na conclusão | Igual, mas a OP não leva o que é do serviço |
| OP: reserva, bloqueio, custo, validade | — | **Não muda** |
| Aviso de vendas atrasadas | Aparece na conferência | Sai. Entra "contado há X dias" |

## 3. Quem baixa o quê

```mermaid
flowchart LR
  C[Compra] -->|entra| L[(Livro-razão)]
  O[Conclusão da OP] -->|vira semi-preparado| L
  S[Saída de serviço<br/>QR + PIN] -->|uso ou perda| L
  K[Contagem validada] -->|consumo direto| L
  M[Movimentações manuais] --> L
  L --> CMV[Consumo e CMV]
  V[Vendas] -.->|só comparação| A[Análise]
  K -.-> A
```

| Linha no livro | Quem grava | Entra no CMV |
|----------------|-----------|--------------|
| Consumo por contagem | Validação da contagem | Sim |
| Sobra de contagem | Validação da contagem, com justificativa se passar da tolerância | Desconta |
| Uso no serviço | Saída de serviço | Sim |
| Perda | Saída de serviço, OP cancelada com perda, descarte de lote ou Movimentações | Sim, rotulada |
| Saída manual | Movimentações | Sim |
| Virada da OP (insumo → semi) | Conclusão da OP | Não: o custo passa para o lote |
| Compra e saldo inicial | Movimentações e cadastro | Não |
| Ajuste manual | Movimentações | Não; aparece à parte como "ajustes" |

Estornos descontam da linha que desfazem (38, 39).

---

## 4. Uma semana, passo a passo

**Início:** tomate 20 kg a R$ 8,00 (bruto), refrigerante 48 un a R$ 3,00 (revenda), molho e base de lasanha zerados (semi-preparados). O tomate vai para o molho e também direto para a salada.

| Saldo no sistema | Tomate | Refrigerante | Molho | Base |
|---|---|---|---|---|
| Início | 20 kg | 48 un | 0 | 0 |
| S1 Compra | 30 kg | 48 | 0 | 0 |
| S2 Abre a OP | 30 kg (8 reservados) | 48 | 0 | 0 |
| S3 Conclui a OP | 22 kg | 48 | 5 kg | 0 |
| S4 Separa para o serviço | 22 kg | 48 | 5 kg (2 separados) | 0 |
| S5 Confirma o uso | 22 kg | 48 | 3 kg | 0 |
| S6 Confirma a perda | 22 kg | 48 | 2,5 kg | 0 |
| S7 OP da base | 22 kg | 48 | 1,5 kg | 4 kg |
| S8 Serviço usa bruto e revenda | 22 kg | 48 | 1,5 kg | 4 kg |
| S10 Mede | 22 kg | 48 | 1,5 kg | 4 kg |
| S11 Compra depois da medição | 27 kg | 48 | 1,5 kg | 4 kg |
| S13 Valida | **21 kg** | **28 un** | 1,5 kg | 4 kg |

### S1. Chega uma compra
O admin ou o estoquista lança a Entrada: 10 kg de tomate por R$ 80,00. Igual a hoje. **Saldo: 30 kg a R$ 8,00.**

### S2. A cozinha abre a OP do molho
A ficha pede 8 kg de tomate para 5 kg de molho. O sistema confere o saldo livre, abre a OP e **reserva 8 kg**. Sem saldo livre, não abre. Igual a hoje (79).

### S3. A cozinha conclui a OP, com PIN
Rendeu 5 kg, em 10 porções de 0,5 kg com etiqueta. O sistema baixa 8 kg de tomate (R$ 64,00) e cria o lote de molho a R$ 12,80/kg, com validade. Igual a hoje. **Não entra no CMV:** o valor está no lote.

### S4. Almoço: o cozinheiro abre uma saída de serviço
Escolhe o nome no aparelho e lê o QR de 4 porções. Elas ficam separadas para o **serviço** e nenhuma OP pode levá-las (63, 64). **O estoque ainda não baixa.**

### S5. Confirma como uso, com o próprio PIN
O sistema grava a saída de 2 kg de molho (R$ 25,60), no lote certo e no nome dele (65, 67). **Entra no CMV.** Antes de confirmar, ele poderia devolver qualquer porção.

### S6. Uma porção queimou
Nova saída de serviço, com uma porção, destino **perda**, causa Queima, PIN. Grava R$ 6,40 como perda. **Entra no CMV, rotulada.** É outra saída porque cada uma tem um destino só (65).

### S7. A cozinha usa molho em outra receita
Separa 2 porções para a **produção** e conclui a OP da base de lasanha (4 kg). A OP consome 1 kg de molho (R$ 12,80), e o lote da base herda a menor validade, como hoje. **Não entra no CMV.**

### S8. O serviço usa tomate e vende refrigerante
A salada usa 6 kg de tomate, e saem 20 refrigerantes. **Nada é registrado:** o sistema mostra 22 kg e 48 un, e a prateleira tem 16 kg e 28 un. Essa defasagem até a próxima contagem faz parte do modelo. O insumo mostra "contado há X dias" (55).

### S9. O admin importa as vendas da semana
O sistema calcula o esperado pelas fichas (5,6 kg de tomate e 20 refrigerantes) e guarda. **O estoque não muda** (59, 60).

### S10. Fechamento: o estoquista conta
Mede 16 kg de tomate e 28 refrigerantes. Ao salvar **cada item**, o sistema guarda o saldo daquele instante, o **marco**: 22 kg e 48 un (42). A contagem cega continua sem mostrar saldo. O molho também é contado (1,5 kg): confere.

### S11. Chega uma compra depois da medição
Entrada de 5 kg de tomate por R$ 40,00. **Saldo: 27 kg.** Para a contagem, é um movimento depois do marco.

### S12. O admin abre a conferência e resolve as pendências

| Pendência | Resposta no exemplo |
|-----------|---------------------|
| Entrada de 5 kg depois da medição do tomate (47) | "Depois da medição" |
| Bruto em OP aberta (48) | Não aparece: não há OP aberta |
| Sobra acima da tolerância (49) | Não aparece: só houve falta |
| Atestado de compras (51) | Marca "Todas as compras da janela estão lançadas" |

Enquanto houver pendência, "Validar e baixar" fica desabilitado, e o servidor também recusa.

### S13. Valida e baixa
O sistema grava, tudo ou nada: tomate −6 kg (R$ 48,00) e refrigerante −20 un (R$ 60,00). **Saldos: 21 kg e 28 un**, iguais à prateleira (16 kg + 5 kg da compra). O custo médio não muda (41, 46, 52).

### S14. O resultado mostra a variação

| Insumo | Consumo | Esperado pelas vendas | Variação |
|--------|---------|-----------------------|----------|
| Tomate | 6 kg | 5,6 kg | +7,1% (âmbar) |
| Refrigerante | 20 un | 20 un | 0% (verde) |

A variação é pista, não acusação (73, 74).

### Prova da semana

| | |
|---|---|
| Uso do molho no serviço | R$ 25,60 |
| Perda do molho | R$ 6,40 |
| Consumo direto do tomate | R$ 48,00 |
| Consumo do refrigerante | R$ 60,00 |
| **CMV** | **R$ 140,00** (R$ 133,60 sem o desperdício) |
| Estoque inicial + compras − estoque final | 304,00 + 120,00 − 284,00 = **R$ 140,00** |

As duas contas batem. A mesma simulação foi executada em um script, fora do repositório.

---

## 5. Casos especiais

### Contagem

| # | Situação | O que o sistema faz |
|---|----------|---------------------|
| **E1** | Duas contagens abertas com o mesmo tomate, as duas medindo 16 kg | A primeira validada baixa 6 kg. A segunda **exige recontar** o tomate. Nunca baixa duas vezes (47) |
| **E2** | A compra do S11 já estava na prateleira quando o tomate foi medido, e só o lançamento atrasou | O admin responde "antes". A referência vira 27 kg e o consumo, **11 kg**. Se respondesse "depois", seriam 6 kg |
| **E3** | Havia OP aberta com 8 kg reservados, e 5 kg já tinham saído da prateleira na medição | O sistema sugere 6 kg (o máximo possível), o admin corrige para 5 e a contagem baixa **1 kg**. A OP baixa os 8 ao concluir (48) |
| **E4** | Físico de 22,2 kg contra marco de 22 kg | Sobra de 200 g, dentro da tolerância (1% = 220 g). Grava com a etiqueta "dentro da tolerância" (50) |
| **E5** | Físico de 25 kg contra marco de 22 kg | Sobra de 3 kg: pendência. Lançar a compra que faltava, recontar, excluir com justificativa, ou aceitar com justificativa e marcação (49) |
| **E6** | Sobra aceita em insumo sem custo médio | Recusa: é preciso lançar a Entrada, que traz o custo (41) |
| **E7** | O livro mudou enquanto o item era medido em parcelas | O salvamento é recusado e o item é medido de novo. Nenhum saldo é revelado (43) |
| **E8** | Digitou 1,6 kg em vez de 16 e validou: baixou 20,4 kg | O admin estorna a contagem inteira, com senha. Saldo e custo voltam, e faz-se uma corretiva (56, 58) |
| **E9** | Quer estornar, mas uma contagem posterior já baixou um dos insumos | Recusa e mostra quais. É preciso estornar a mais nova antes (57) |
| **E10** | A contagem não encontrou diferença | Nenhuma linha no livro. "Contado há 0 dias" é atualizado (55) |
| **E11** | O molho contado não confere com o sistema | Só mostra a diferença. A correção é o ajuste manual de hoje (45). **Ver A1** |

### Saída de serviço

| # | Situação | O que o sistema faz |
|---|----------|---------------------|
| **E12** | Leu 4 porções e usou 3 | **Antes** de confirmar, o cozinheiro devolve uma. **Depois**, só o admin estorna a saída inteira, com senha, e ela é refeita (70) |
| **E13** | Ninguém confirmou em 12 horas | Vai para a lista do admin, que confirma como uso, confirma como perda ou devolve (69) |
| **E14** | O lote venceu com a saída aberta | Só pode sair como perda (68) |
| **E15** | Outro cozinheiro tenta confirmar com o PIN dele | Recusa: o PIN é de quem abriu (67) |
| **E16** | Retirou sem ler o QR | O sistema não sabe. Aparece como diferença na contagem do molho (E11) |

### OP e vendas

| # | Situação | O que o sistema faz |
|---|----------|---------------------|
| **E17** | Concluir a OP sem saldo suficiente no sistema | **Bloqueia**, como hoje, e lista o que falta (79) |
| **E18** | As vendas foram importadas de 1 a 30, e a contagem é semanal | Cada semana fica "sem comparação": o total do mês não se divide por dia (61). Estoque e baixa não são afetados |

---

## 6. O que cada papel vê

| # | Papel | Muda |
|---|-------|------|
| **T1** | Cozinheiro, no aparelho | Ganha a saída de serviço. Abrir, ler e devolver usam o nome, sem PIN; confirmar pede PIN |
| **T2** | Cozinheiro, no app | Também faz a saída de serviço, confirmada por quem está logado. Continua vendo o estoque até a segunda entrega |
| **T3** | Estoquista | Mede como hoje. Se o livro mudar no meio, mede o item de novo. Continua sem ver valores e não valida |
| **T4** | Admin, conferência | Painel de pendências, atestado e o botão "Validar e baixar" |
| **T5** | Admin, resultado | Variação contra o esperado e estorno da contagem. "Ajustar estoque" só no semi-preparado |
| **T6** | Admin, análise | Tela nova, só leitura, de uma janela entre contagens |
| **T7** | Admin, saídas vencidas | Lista nova para resolver |
| **T8** | Todos, Estoque | "Contado há X dias" com cor |
| **T9** | Admin, Vendas | Saem baixa, divergências e resolução. Cancelar um lançamento pede só justificativa |
| **T10** | Movimentações | Dois rótulos da contagem ("Consumo por contagem", "Sobra de contagem") e os da saída de serviço. O card "Saídas" soma o consumo por contagem e desconta a sobra |

T4 a T8 e as telas da saída de serviço ainda precisam de desenho no Figma.

## 7. CMV

> **CMV** = uso no serviço + consumo por contagem + perdas + Saídas manuais − sobras − estornos

- Perda aparece separada, para mostrar o CMV com e sem desperdício.
- O consumo entra na data da **validação** (40). O mês só fecha com uma contagem de fechamento. **Ver A2.**
- O painel de CMV não faz parte desta série; a definição fica fixada agora.

## 8. Análise de consumo

Cada insumo é julgado pela classe que a ficha define (72):

| Classe | Exemplo | Como é julgado |
|--------|---------|----------------|
| Só em sub-receita | Farinha usada só em massa | Sem vendas: o consumo da contagem deveria ser perto de zero |
| Uso direto em prato final | Tomate da salada | Contra o esperado pelas vendas |
| Revenda | Refrigerante | Contra o esperado pelas vendas |

A tela mostra a janela, a cobertura de vendas, o percentual explicado, a tabela por insumo, os maiores resíduos em reais, o semi-preparado contra o esperado e atalhos (74). Perda por pessoa vem na segunda entrega (78). Sem vendas, só a primeira classe é julgada (75).

## 9. Valores provisórios

| Valor | Hoje no plano | Decisão |
|-------|---------------|---------|
| Tolerância da sobra | 1% do saldo, mínimo de 5 g ou ml; zero para unidade | 50 |
| Faixas da variação | Verde até 5%, âmbar até 15%, vermelho acima | 73 |
| "Contado há X dias" | Normal até 7, âmbar até 14, vermelho depois | 55 |
| Vencimento da saída de serviço | 12 horas | 69 |

São fixos no código, a calibrar com o cliente antes da produção.

---

## 10. Pontos que a simulação abriu

Apareceram ao montar este documento. Os dois primeiros mexem no número do CMV, e **nenhum está decidido**.

| # | Ponto | Exemplo | Recomendação |
|---|-------|---------|--------------|
| **A1** | **Semi usado sem ler o QR pode sumir do CMV.** A correção pela contagem é um Ajuste, que fica fora do CMV (39, 45) | Faltam 0,5 kg de molho; o Ajuste de R$ 6,40 não conta como consumo, e a prova da semana deixa de bater | Na **falta** do semi, o atalho abrir uma **Saída**, que entra no CMV. Na sobra, continua Ajuste |
| **A2** | **Validar no dia seguinte joga o consumo para outro mês** (40) | Conta dia 31, valida dia 1º: o consumo cai no mês novo | Guardar na contagem a data da medição e usá-la na análise e no futuro painel de CMV. O livro não muda |
| **A3** | **Descartar ou dar perda de lote vencido fecha todas as separações do lote**, inclusive as de uma saída aberta | Uma saída aberta fica sem as porções | Tratar na Inventory 29: a saída perde essas porções e avisa; vazia, é encerrada |
| **A4** | **Retirar insumo antes de abrir a OP no sistema** | Saem 8 kg, conta-se, e a OP só é aberta depois: a contagem baixa 8 e a OP baixa 8 de novo | Não há como detectar antes. Orientar "abrir a OP antes de retirar". O erro aparece como sobra na contagem seguinte |

## 11. Limites do modelo

- O bruto é rastreado por **período entre contagens**, não por pessoa.
- Entre contagens, o saldo do bruto fica acima do real: alertas de mínimo e a abertura de OP usam esse saldo.
- Compra menor que o consumo, não lançada, não deixa sinal no item; só o atestado responsabiliza.
- O que sai sem ler o QR não deixa rastro de autor.
- Contar com a cozinha em uso distorce a medição: a orientação é contar no fechamento (44).
- Insumos caros pedem rotina diária, que já existe (80).

## 12. Entrega

Série única: uma branch, um commit por spec, um PR para a `develop` (77). As vendas param de baixar e a contagem passa a baixar **no mesmo PR**.

```mermaid
flowchart LR
  I28[1 Inventory 28] --> I29[2 Inventory 29]
  I28 --> SC15[5 Stock-Count 15] --> SC16[6 Stock-Count 16] --> SC17[7 Stock-Count 17]
  S20[3 Sales 20] --> SC18[8 Stock-Count 18]
  TS17[4 Tech-spec 17] --> SC18
  SC16 --> SC18
  I29 --> O09[9 Operational 09] --> O10[16 Operational 10]
  I29 --> I30[11 Inventory 30]
  I28 --> T20[10 Transactions 20]
  S20 --> S21[12 Sales 21]
  SC16 --> SC19[13 Stock-Count 19]
  SC17 --> SC20[14 Stock-Count 20]
  SC18 --> SC20
  SC18 --> SC21[15 Stock-Count 21]
```

| Etapa | Specs | Resultado |
|-------|-------|-----------|
| Fundação | Inventory 28 | O livro aceita e estorna uma contagem |
| Saída de serviço | Inventory 29, Operational 09 | QR, PIN, uso e perda |
| Vendas e fichas | Sales 20, Tech-spec 17 | Vendas sem baixa; classes |
| Contagem | Stock-Count 15 a 18 | Marco, pendências, baixa, estorno, análise |
| Telas | Transactions 20, Inventory 30, Sales 21, Stock-Count 19 a 21, Operational 10 | Tudo visível |
| Fechamento | Stock-Count 22 | Dados de demonstração e documentação |

São 17 specs. Só a [Inventory 28](../../../specs/inventory/completed/SPEC-28-COUNT-LEDGER-INVENTORY.md) está escrita e aguarda aprovação. O backend pode começar sem o Figma.

## 13. Segunda entrega e evolução

**Segunda entrega, em acordo próprio (78):** cozinheiro sem ver estoque, aba das próprias movimentações, estorno das próprias baixas, perda do bruto com PIN, perda por pessoa na análise.

**Evolução possível** para o plano original (sacola para tudo, OP sem reserva nem bloqueio), se OPs forem bloqueadas com frequência com insumo na prateleira, se a cozinha concluir OPs com atraso, ou se o cliente exigir nunca bloquear. Caminho na [ADR-001](adr/ADR-001-CONTAGEM-COMO-DONA-DA-BAIXA.md) §6.

**Fora do escopo:** painel de CMV, tendência entre contagens, saldo estimado, contagem do semi por QR, resolução em lote, tolerâncias configuráveis, importação de compras por XML.

**A confirmar com o cliente:** o ritmo de importação das vendas (P17, caso E18) e os valores provisórios (P15).

## 14. Glossário

| Termo | Significado |
|-------|-------------|
| Bruto | Insumo comprado. Revenda é o bruto vendido como vem |
| Semi-preparado | Feito por uma OP, com lote, validade e etiqueta |
| Marco | Saldo do sistema no instante em que o item foi medido |
| Consumo direto | Bruto ou revenda usado sem passar por OP |
| Saída de serviço | Retirada de semi-preparado para o prato final ou perda, por QR e PIN |
| Virada | Bruto transformado em semi-preparado pela OP |
| Janela | Período entre a contagem anterior do insumo e a atual |
| Sobra | Físico acima do sistema |

## 15. Como chegamos aqui

1. A [análise](anexos/Analise_Baixa_de_Estoque_por_Contagem.md) fechou um plano em nove rodadas.
2. A conferência contra o código achou quatro falhas: baixa em dobro, custo da OP, falta de estorno e livro sem a data do fato.
3. Comparadas as alternativas, foi escolhida a que mantém a OP e evolui a separação, com caminho para o plano original.
4. A ADR-001 e o acordo da baixa foram aprovados em 2026-11-30.
