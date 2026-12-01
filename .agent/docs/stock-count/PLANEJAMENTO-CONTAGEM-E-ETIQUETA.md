# Planejamento final — baixa pela contagem e pela etiqueta

_2026-11-30 · Modelo e recomendações **aprovados pelo usuário**. **Nada disto está implementado.** Revisto no mesmo dia com três correções do usuário: corte do CMV (119), quantidade no lote inteiro (120) e fim do Ajuste do semi (121); e com o modo operacional e o que o cozinheiro vê (122 a 128). Em 2026-12-01, com as etiquetas no estorno (129) o CMV por período (130 a 135) e as lacunas das telas (136 a 141)._

Reúne o planejamento num só lugar. Não cria regra: o detalhe está no [acordo da contagem e da etiqueta](./ACORDO-CONTAGEM-E-ETIQUETA.md) (decisões 81 a 141) e na [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md). Os números entre parênteses são as decisões. Os exemplos são fictícios.

> O acordo está **fechado** e a ADR-002, **aceita**. O [planejamento anterior](./PLANEJAMENTO-BAIXA.md), o [acordo da baixa](./ACORDO-BAIXA.md) e a [ADR-001](./adr/ADR-001-CONTAGEM-COMO-DONA-DA-BAIXA.md) foram substituídos.

---

## 1. Resumo

**Problema.** O cliente não quer que as vendas baixem o estoque. Hoje só elas baixam o que vai ao prato final.

**Solução.** Imitar a rotina da cozinha, que usa o Suflex:

- o **bruto** (e a revenda) sai **só pela contagem semanal**;
- o **semi-preparado** sai **na leitura da etiqueta**, na hora, com a pessoa identificada;
- a **OP** registra a produção, gera as etiquetas e **estima** o consumo, sem mexer no bruto;
- **estimativa, perda declarada e vendas só explicam** a diferença.

**Ganho.** Cada insumo tem uma regra de baixa, a produção nunca trava por saldo e a gerência vê quanto saiu, quanto era esperado e quanto ficou sem explicação.

**Custo.** O saldo do bruto só vale logo após contar, e a série é grande: 29 specs propostas.

## 2. O fluxo

```mermaid
flowchart TD
  subgraph Bruto
    C[Compra] --> EB[Estoque de bruto<br/>parado até contar]
    EB --> K[Contagem semanal<br/>única baixa]
  end
  subgraph Semi[Semi-preparado]
    O[OP concluída<br/>lote e etiquetas] --> ES[Estoque de semi]
    ES --> Q[Leitura da etiqueta<br/>baixa na hora]
    ES --> F[O que faltou<br/>na contagem]
  end
  subgraph Explica[Só explicam, não baixam]
    E[Estimativa das OPs]
    P[Perda declarada]
    V[Vendas]
  end
  O -.-> E
  K --> R[Relatório da semana]
  Q --> R
  F --> R
  E -.-> R
  P -.-> R
  V -.-> R
```

| Momento | Bruto e revenda | Semi-preparado |
|---------|-----------------|----------------|
| Compra | Entra | — |
| Abrir a OP | Nada muda | Nada muda |
| Concluir a OP | Só estima | Entra, com lote, validade e etiquetas |
| Ler a etiqueta | — | Sai na hora: porção inteira, ou quantidade no lote inteiro |
| Declarar perda | Só explica | — (vencido usa o descarte, que já existe) |
| Contagem semanal | **Única baixa** | Confere as etiquetas e pesa os potes de lote inteiro; o que faltou sai |
| Importar vendas | Só compara | Só compara |

## 3. O que muda

| Tema | Hoje | Depois |
|------|------|--------|
| Vendas | Baixam o estoque | Só análise (118) |
| OP | Reserva, bloqueia e baixa a quantidade da ficha | Registra e estima (88 a 90) |
| Custo do lote | Quantidade da ficha × custo médio, gravada como uso real | O mesmo cálculo, assumido como custo da ficha (84) |
| Semi na cozinha | Separar, devolver, concluir | Ler a etiqueta (94) |
| Contagem | Só mostra a diferença | Baixa bruto e etiquetas que faltaram (109, 111) |
| Movimentações do bruto | Entrada, Saída, Perda e Ajuste | Só Entrada, com data do recebimento (102, 104) |
| Movimentações do semi | Saída, Perda e Ajuste | Nenhuma: corrige-se devolvendo a etiqueta ou na contagem (121) |
| Estoque | Reservado, livre e separado | Saldo e "contado há X dias" |
| Cozinheiro | Vê saldo no estoque, nos lotes e na OP | Vê só as porções dos semi-preparados (122) |
| Corrigir uma leitura | Devolver o separado | Ler a etiqueta de novo e devolver (123 a 125) |

## 4. Uma semana, passo a passo

**Início:** tomate 20 kg a R$ 8,00, refrigerante 48 un a R$ 3,00, molho e base zerados.

| Saldo no sistema | Tomate | Refrigerante | Molho | Base |
|---|---|---|---|---|
| Início | 20 kg | 48 un | 0 | 0 |
| S1 Compra 10 kg por R$ 80,00 | 30 kg | 48 | 0 | 0 |
| S2 Abre a OP do molho | 30 kg | 48 | 0 | 0 |
| S3 Conclui: 5 kg em 10 porções | 30 kg | 48 | 5 kg | 0 |
| S4 Lê 4 porções para o almoço | 30 kg | 48 | 3 kg | 0 |
| S5 Lê 1 porção, que depois queima | 30 kg | 48 | 2,5 kg | 0 |
| S6 Lê 2 porções **dentro** da OP da base | 30 kg | 48 | 1,5 kg | 0 |
| S7 Conclui a OP da base: 4 kg | 30 kg | 48 | 1,5 kg | 4 kg |
| S8 Salada usa 6 kg, saem 20 refrigerantes | 30 kg | 48 | 1,5 kg | 4 kg |
| S9 Conta: 16 kg, 28 un e todas as etiquetas | 30 kg | 48 | 1,5 kg | 4 kg |
| S10 Compra de 5 kg por R$ 40,00, depois do envio | 35 kg | 48 | 1,5 kg | 4 kg |
| S11 Valida | **21 kg** | **28 un** | 1,5 kg | 4 kg |

- **S2 e S3.** Não há reserva nem checagem de saldo. O lote de molho nasce a R$ 12,80/kg (8 kg × R$ 8,00 ÷ 5 kg). O tomate **não** baixa; a OP guarda "estimado: 8 kg".
- **S4 a S6.** No aparelho, o cozinheiro escolhe o nome, digita o PIN uma vez e lê as etiquetas. Cada leitura baixa na hora. Queimar depois não muda nada: uso e perda ficam juntos.
- **S6 e S7.** Ler dentro da OP liga o molho à base, que herda a menor validade.
- **S8.** Nada é registrado. O sistema fica com 30 kg e a prateleira com 16 kg até a contagem.
- **S10.** A Entrada informa quando o produto chegou. Como foi depois da medição e do envio, o sistema a deixa fora da conta e do CMV da semana, sem perguntar.
- **S11.** O admin marca o atestado de compras e valida. Baixam 14 kg de tomate e 20 refrigerantes, tudo ou nada. A prateleira tem 16 + 5 = 21 kg.

### Prova da semana

| | |
|---|---|
| Bruto contado (14 kg e 20 un) | R$ 172,00 |
| − Semi produzido (molho 64,00 e base 12,80) | −R$ 76,80 |
| + Semi que saiu (2 kg, 0,5 kg e 1 kg de molho) | R$ 44,80 |
| **CMV** | **R$ 140,00** |
| Estoque inicial + compras − estoque final, no corte | 304,00 + 80,00 − 244,00 = **R$ 140,00** |

A compra de 5 kg chegou depois do corte e é da semana seguinte (119).

### O relatório que a gerência recebe

| Insumo | Saiu | Estimado das OPs | Esperado das vendas | Perda declarada | Não explicado |
|--------|------|------------------|---------------------|-----------------|---------------|
| Tomate | 14 kg | 8 kg | 5,6 kg | 0 | **0,4 kg** (2,9%, verde) |
| Refrigerante | 20 un | 0 | 20 un | 0 | **0** |
| Molho | 3,5 kg | 1 kg | 2 kg | 0 | **0,5 kg** (14,3%, âmbar) |

O molho não explicado é a porção queimada: sem botão de perda, ela aparece aqui. "Não explicado" é pista, nunca acusação de furto.

## 5. As regras

### 5.1. Leitura da etiqueta (94 a 101)

- **Porção:** uma leitura baixa a etiqueta inteira.
- **Lote inteiro:** a leitura pede a quantidade, até o saldo do lote. A etiqueta segue guardada até zerar (120).
- **Quem leu:** no aparelho, nome e PIN uma vez por diálogo, que fecha após 60 s sem leitura. No app, o usuário logado.
- **Já usada:** pergunta se quer devolver (5.2).
- **Recusa:** etiqueta trocada, sem impressão confirmada ou vencida. A vencida oferece o descarte do lote.
- **Sobra de porção:** gera etiqueta nova no mesmo lote, com a mesma validade, e a quantidade volta ao estoque.
- **Semi sem lote** não tem etiqueta: só a contagem o baixa, por quantidade.
- **Não há ajuste manual do semi** (121). Em lote porcionado, o saldo é sempre a soma das etiquetas em estoque.

### 5.2. Modo operacional (122 a 128)

O aparelho é de todos e não guarda quem está usando. Por isso tudo começa pela etiqueta.

**Devolver**

1. O cozinheiro toca em Ler etiqueta, informa nome e PIN e lê a etiqueta que está na mão.
2. O sistema mostra: "Porção 3 de 10 de Molho. Lida por Ana às 14:10. **Devolver ao estoque?**"
3. Confirma, e a porção volta a "Guardada". Ficam os dois nomes.

| Regra | Como fica |
|-------|-----------|
| Quem | Qualquer cozinheiro, com o próprio PIN; no app, o usuário logado |
| Prazo | 12 h da leitura. Depois, só o admin, com senha |
| Lote inteiro | Escolhe Tirar ou Devolver, a leitura e a quantidade |
| OP aberta | Devolve e lê a certa |
| OP concluída | Também devolve. Custo e validade impressa do lote novo não mudam; marca "origem corrigida" e oferece "Ler a etiqueta certa". Se ela vence antes do lote novo, o admin é avisado |
| Recusa | Lote vencido, leitura com sobra já etiquetada ou anterior a uma contagem já validada |
| Ler duas vezes seguidas | Só avisa "já lida agora"; no diálogo existe Desfazer |
| Etiqueta devolvida que some | Na contagem: "devolvida por João e não encontrada" |

**Movimentações**

| | Aparelho | App do cozinheiro |
|---|---|---|
| Nome | Movimentações | Minhas movimentações |
| Mostra | Ações de todos os cozinheiros, últimas 12 h, com filtro por nome | Só as dele, 7 dias |
| Para ver | Sem PIN | Logado |

Traz leituras, devoluções, sobras, produções concluídas, perdas declaradas e descartes. Nunca bruto em estoque, saldo, custo ou R$.

**O que o cozinheiro vê**

| Tela | Conteúdo |
|------|----------|
| Estoque | Não vê. A busca dá só nome e unidade |
| Lotes e Validade | "7 de 10 porções de 0,5 kg", validade e qual usar primeiro |
| Lote inteiro | Etiqueta e validade, sem os kg |
| OP | Quantidade da receita e porções já lidas |

**Menu do aparelho:** Ler etiqueta, Produções, Lotes e Validade, Movimentações e Fichas. Há som de baixa e de recusa, e a conclusão da OP pede "Confira as etiquetas lidas".

### 5.3. OP (88 a 93)

- Não reserva, não bloqueia e não exige saldo.
- A conclusão cria lote e etiquetas pelo custo da ficha. Sem nenhum custo conhecido, o insumo conta zero e a OP marca "custo incompleto".
- Semi da receita: lê-se na OP. Sem leitura, conclui e marca "origem não informada".
- **Cancelar sem uso:** devolve antes as etiquetas lidas na OP. **Com perda:** o bruto da ficha vira perda declarada.
- Rendimento baixo, validade por modo e porcionamento não mudam.

### 5.4. Perda declarada do bruto (105 a 107)

Só explica; não baixa. Exemplo: na quarta estragam 2 kg de tomate e o cozinheiro declara com PIN. No domingo a contagem mostra que saíram 16 kg, e o relatório lê 8 (OPs) + 5,6 (vendas) + **2 (perda)** + 0,4 não explicado. Sem a declaração, seriam 2,4 kg não explicados.

Até a validação, quem declarou corrige. Depois, só o admin. Perda maior que a saída real gera alerta.

### 5.5. Contagem (108 a 115)

1. O estoquista mede o bruto, lê **todas** as etiquetas e pesa os potes de lote inteiro, no fechamento. O primeiro salvamento de cada insumo guarda o saldo daquele instante (o marco).
2. O admin resolve as pendências e valida. O sistema grava tudo ou nada.

| Obrigatório resolver | Só avisa |
|----------------------|----------|
| Outra contagem ou estorno no meio: recontar | OP aberta no corte ou concluída durante a medição; insumo recontado depois do corte |
| Sobra acima da tolerância | Consumo real mais de 15% abaixo do estimado: compra não lançada? |
| Etiqueta já usada achada na geladeira: devolver pela contagem ou justificar | Entradas lançadas depois do marco |
| Atestado de compras | |

- **Etiqueta que faltou:** guardada no marco, não lida e ainda guardada na validação. Sai como "saída sem leitura". Etiqueta criada ou devolvida depois do marco não conta como falta.
- **Pote de lote inteiro:** vale o peso contra o saldo do lote no marco. Falta é "saída sem leitura"; sobra segue a tolerância.
- **Estorno:** o admin estorna a contagem inteira, com senha. A etiqueta que a contagem baixou volta a "Guardada", e a que ela devolveu volta a "Usada" (129). Recusa se uma contagem posterior já baixou algum dos insumos, se uma etiqueta devolvida já foi lida de novo ou descartada, ou se um lote ficaria negativo.
- **Contagem completa** = todo o bruto, todas as etiquetas e os potes pesados. Só ela fecha o CMV da semana; as demais mostram "parcial: faltam N insumos".

### 5.6. CMV (85, 117 e 119)

> **CMV** = bruto contado − semi produzido + semi que saiu + descartes − sobras

É o mesmo que estoque inicial + compras − estoque final. **Fecha no corte, o primeiro envio da contagem.** O que acontece entre o envio e a validação é da semana seguinte: com a OP do molho e 1 kg lido na segunda, a semana continua em R$ 140,00. Sem o corte, daria R$ 88,80.

Só aparece fechado quando as duas pontas são contagens completas; as do meio podem ser parciais.

### 5.7. CMV por período (130 a 135)

Dia, semana, quinzena, mês ou datas livres, até 366 dias. O selo diz a precisão:

| Selo | Quando | O que é |
|------|--------|---------|
| **Exato** | As duas pontas são contagens completas | Soma do livro |
| **Rateado** | Uma ponta cai dentro de uma semana já fechada | Os dias somam exatamente o CMV da semana |
| **Estimado** | Há dia depois da última contagem completa | Média da última semana; muda ao fechar |

A tela mostra quantos dias não são exatos e o valor deles.

**Por dia.** O semi lido, os descartes e as devoluções têm dia certo. O resto da semana é dividido pelos dias: pelas vendas, se lançadas dia a dia; senão, em partes iguais. Na semana de R$ 140,00, R$ 32,00 são da quarta e R$ 108,00 são rateados:

| Seg | Ter | Qua | Qui | Sex | Sáb | Dom | Total |
|---|---|---|---|---|---|---|---|
| 8,64 | 10,80 | 44,96 | 15,12 | 21,60 | 25,92 | 12,96 | **R$ 140,00** |

Serve para ver tendência, não para cobrar um dia.

**Data do fato.** Cada linha do livro guarda quando o fato aconteceu: a contagem, no corte; a compra, no recebimento; a leitura, na hora. Por isso a contagem enviada no dia 31 e validada no dia 1º fica no mês certo. O dia vira às 4 h. Saldo e custo médio seguem a ordem de gravação, como hoje.

**Para fechar exato:** contagem completa no último dia do mês (a rotina mensal no dia 31 já cai nele) e no dia 15, para a quinzena. O CMV em % do faturamento aparece quando as vendas cobrem o período inteiro.

**Limite.** Contar menos não muda a quantidade, mas pode mudar o valor se o preço mudar no meio (C28).

## 6. Casos especiais

Simulados por um script, fora do repositório, que compara o livro com o estoque físico. São as regras, não o sistema.

| # | Situação | Resultado |
|---|----------|-----------|
| C2 | 0,5 kg de molho sem leitura, etiquetas conferidas | CMV R$ 140,00: a conferência corrige |
| C3 | O mesmo, sem conferir | CMV R$ 133,60: somem R$ 6,40, e a etiqueta vence como perda falsa |
| C4 | 3 kg de tomate desviados | Não explicado sobe para 3,4 kg |
| C5 | OP usou 1 kg a mais que a ficha | Aparece como não explicado |
| C6 | Tomate não contado | CMV R$ 28,00, errado: por isso "parcial" |
| C7 | OP aberta na contagem, 5 kg já retirados | +R$ 40,00 numa semana, −R$ 40,00 na outra |
| C8 | Compra mais cara depois da OP | R$ 12,00 de diferença de preço caem no CMV |
| C9 | OP sem saldo no sistema e compra nunca lançada | Não bloqueia. CMV −R$ 64,00, com aviso |
| C10 | Compra recebida antes da medição, lançada depois | A data do recebimento a inclui |
| C11 | Duas contagens abertas do mesmo insumo | A segunda exige recontagem |
| C12 | OP cancelada com perda de 8 kg | CMV R$ 64,00, explicado pela perda declarada |
| C13 | Etiqueta de 1 kg com sobra de 0,4 kg | CMV R$ 7,68: a sobra volta ao lote |
| C14 | OP concluída e 1 kg lido entre o envio e a validação | R$ 140,00 na semana e R$ 12,80 na seguinte |
| C15 | Pote de 5 kg: 1 kg lido, 0,5 kg sem leitura, pesado 3,5 kg | R$ 19,20: o peso acha o que não foi digitado |
| C16 | Porção lida por engano em OP concluída, achada na geladeira | R$ 0,00: a contagem devolve a etiqueta |
| C17 | Lote de 10 porções: lê 2, desfaz 1, sobra de 0,2 kg e falta 1 | Saldo e etiquetas iguais: 4,2 kg |
| C18 | OP aberta: lê a porção errada, devolve, lê a certa e conclui | R$ 0,00 de efeito |
| C19 | O mesmo com a OP já concluída | R$ 0,00 de efeito |
| C20 | Lê 0,5 kg, usa, devolve sem a etiqueta, e ela falta na contagem | R$ 6,40, no nome de quem devolveu |
| C21 | Lote inteiro: lê 2 kg e devolve 1 kg | R$ 12,80 |
| C22 | Etiqueta usada achada na contagem e devolvida antes de validar | A pendência some, sem devolver duas vezes |
| C23 | Devolver depois de o custo médio mudar | Entra pelo custo médio do momento, e a conta fecha |
| C24 | Estorno de contagem que baixou uma etiqueta e devolveu outra | Saldo e etiquetas iguais: 4,5 kg |
| C25 | Estorno com a etiqueta devolvida já lida de novo | Recusado |
| C26 | Compra de 5 kg recebida antes do corte e lançada depois da validação | 14 kg na semana em vez de 19; os 5 kg aparecem na seguinte |
| C27 | Semana dividida por dia | A soma dos dias dá R$ 140,00 |
| C28 | Duas semanas com a contagem do meio parcial e compra mais cara | R$ 249,60, contra R$ 225,33 com o meio completo; a mesma quantidade |
| C29 | Contagem enviada no último dia e validada no mês seguinte | Fica no mês certo |
| C30 | Estorno da contagem do meio | As duas janelas viram uma, de R$ 152,80 |
| C31 | Dia depois da última contagem, com R$ 12,80 lidos | R$ 28,23 estimado |

C1 é a semana do capítulo 4.

## 7. Quem faz o quê

| Papel | Muda |
|-------|------|
| Cozinheiro, no aparelho | Lê e devolve etiquetas, etiqueta sobra, declara perda e consulta Movimentações. Vê só porções. Sai a separação |
| Cozinheiro, no app | O mesmo, como usuário logado, com "Minhas movimentações" |
| Estoquista | Mede o bruto, lê as etiquetas e pesa os potes na contagem. Continua sem ver valores e não valida |
| Admin | Resolve pendências, valida, estorna e lê o relatório |

## 8. Condições e limites

| Condição | Sem ela |
|----------|---------|
| Contar **todo** o bruto toda semana | CMV distorcido |
| Ler **todas as etiquetas** e pesar os potes toda semana | Perda falsa e CMV menor |
| **Lançar as compras** antes de validar | Consumo e CMV menores que o real |

- **A gerência descobre na contagem.** O bruto é rastreado por período, sem dia nem pessoa. Item caro pode ser contado todo dia sem mudar o modelo.
- **O alerta de mínimo do bruto** só é confiável logo após contar.
- **Sem vendas**, o insumo de uso direto no prato aparece inteiro como não explicado. A baixa funciona mesmo assim.
- **Uma foto do QR também devolve.** A contagem pega a etiqueta que não está na geladeira.
- **O relatório vale o que valem as fichas.** Espere diferenças maiores nas primeiras semanas.
- **Compra nunca lançada** só aparece se o consumo real ficar abaixo do estimado ou houver sobra. Fora disso, resta o atestado.
- **Compra lançada depois da validação** e recebida antes do corte: a semana fecha com consumo menor, e a seguinte compensa.

## 9. Valores provisórios

| Valor | Começa em |
|-------|-----------|
| Tolerância da sobra | 1% do saldo do marco, mínimo de 5 g ou ml; zero para unidade |
| Faixas do não explicado | Verde até 5%, âmbar até 15%, vermelho acima |
| Aviso de consumo abaixo do estimado | 15% |
| "Contado há X dias" | Normal até 7, âmbar até 14, vermelho depois |
| Diálogo de leitura sem uso | 60 s |
| Devolver a etiqueta | 12 horas |
| Movimentações | 12 horas no aparelho, 7 dias no app |
| Virada do dia | 4 h da manhã |

Fixos no código. Calibrar com o cliente antes da produção.

## 10. Entrega

Série única: uma branch, um commit por spec e um PR para a `develop`. As vendas e a OP param de baixar **no mesmo PR** em que a contagem passa a baixar.

| Bloco | Specs | Resultado |
|-------|-------|-----------|
| Estoque | Inventory 28 a 31 e 33 | Livro da contagem, recebimento e perda declarada, leitura e devolução, contrato da OP, leituras do cozinheiro |
| Produção | Production 20 | OP sem reserva nem bloqueio |
| Leituras | Sales 20, Tech-spec 17 e 18 | Vendas só análise; uso direto ou só em sub-receita; ficha sem estoque para o cozinheiro |
| Contagem | Stock-Count 15 a 18, 23 e 25 | Marco e etiquetas, validar, estorno, relatório, CMV por período, rotina completa |
| Aparelho | Operational 09 | Leitura, devolução e perda com PIN; movimentações |
| Telas | Transactions 20, Inventory 32 e 34, Production 21, Tech-spec 19, Sales 21, Stock-Count 19 a 21, 24 e 26, Operational 10 | Tudo visível |
| Fechamento | Stock-Count 22 | Remoção das tabelas de reserva e separação, dados de demonstração e docs |

São 29 specs; a ordem e as dependências estão na §5 do acordo. Oito specs de tela pedem Figma antes: Inventory 32 e 34, Production 21, Stock-Count 19, 20, 21 e 24 e Operational 10. A Inventory 28 existente é do modelo anterior e está suspensa.

### 10.1. Telas

| Ação | Telas |
|------|-------|
| **Criar (6)** | Ler etiqueta; Declarar perda; Movimentações (aparelho); Minhas movimentações; Relatório da contagem; CMV por período |
| **Refatorar, produção** | Visão Geral; Nova Produção; Detalhe da OP (com concluir e cancelar); Lotes e Validade; Detalhe do lote |
| **Refatorar, contagem** | Visão Geral; Progresso; Medição; Conferência; Resultado; formulário e detalhe da Rotina |
| **Refatorar, estoque e fichas** | Visão Geral do estoque; Detalhe do insumo; Movimentações (com a aba "Perdas declaradas"); Ficha técnica |
| **Refatorar, vendas** | Histórico; Novo lançamento; Conferência; Detalhe |
| **Menus** | App do cozinheiro sem Estoque; menu do aparelho |
| **Remover (2)** | Separação, com os diálogos dela; Divergências de vendas |

Ordem para o Figma: **1. Cozinha** (Ler etiqueta, perda, movimentações, OP, lotes e menu do aparelho); **2. Contagem** (medição, conferência, resultado e progresso); **3. Gerência** (relatório, CMV e perdas declaradas); **4. Ajustes** (estoque, movimentações, vendas, rotina e fichas).

Regras das telas que o levantamento acrescentou:

- **Rotina "Todos os insumos"** (136): sem ela, um insumo novo fora dos grupos deixaria a semana parcial.
- **Ficha técnica** sem nível de estoque para o cozinheiro (137).
- **Perdas declaradas** em Movimentações (138).
- **Devolução pelo admin** no detalhe do lote, com senha (139).
- **Aviso de validade** nos alertas da Produção (140).
- **QR aberto pela câmera comum** mostra o lote e nunca baixa nada (141).

## 11. O que falta

| Ponto | Com quem | Trava? |
|-------|----------|--------|
| Ritmo de importação das vendas (P17) | Cliente | Não |
| Valores provisórios (P23) | Cliente | Não |
| Passa de 1.000 insumos? (P25) | Cliente | Só a Stock-Count 25 |
| Telas no Figma | Projeto | Só as oito specs de tela |
| Reescrever a Inventory 28, a primeira spec | Usuário autoriza | Sim, para começar a implementar |

Resolvidos em 2026-11-30: decisões [P] aprovadas e leitura semanal de todas as etiquetas confirmada (P18).

**Fora desta série:** botão "foi perda" na leitura, saldo estimado, perda por pessoa, importação de compras por XML, tendência entre semanas e tolerâncias configuráveis.

## 12. Glossário

| Termo | Significado |
|-------|-------------|
| Bruto | Insumo comprado. Revenda é o bruto vendido como vem |
| Semi-preparado | Feito por uma OP, com lote, validade e etiqueta |
| Marco | Saldo do sistema no instante em que o insumo foi medido |
| Estimado | Quantidade da ficha nas OPs concluídas |
| Esperado | Consumo calculado pelas vendas e pelas fichas |
| Não explicado | Saiu − estimado − esperado − perda declarada |
| Devolver | Ler uma etiqueta já usada e voltá-la ao estoque |
| Saída sem leitura | Etiqueta guardada no sistema que não estava na geladeira |
| Contagem completa | Todo o bruto, todas as etiquetas e os potes pesados |
| Corte | Primeiro envio da contagem, onde o CMV da semana fecha |
| Janela | Período entre dois cortes completos |
| Data do fato | Quando aconteceu, e não quando foi gravado |
| Lote inteiro | Lote com uma etiqueta só, que sai por quantidade |
