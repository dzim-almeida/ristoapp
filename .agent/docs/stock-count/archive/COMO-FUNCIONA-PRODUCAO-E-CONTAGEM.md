# Como vão funcionar a produção e a contagem no RistoApp

> **Arquivado em 2026-12-10.** Substituído pelo funcionamento atual. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../SUMMARY.md); decisões: [COMO-FUNCIONA.md](../COMO-FUNCIONA.md).

_2026-12-01 · Modelo aprovado. **Ainda não implementado.**_

Explica o novo modelo para quem vai usar o sistema: cozinha, estoque e gerência. Os exemplos são fictícios, e os textos de tela são ilustrativos. As regras completas estão no [planejamento](../COMO-FUNCIONA.md) e no [acordo](../ACORDO-CONTAGEM-E-ETIQUETA.md); em caso de diferença, vale o acordo.

| Parte | Para quem |
|-------|-----------|
| 1 e 2. A ideia e quem participa | Todos |
| 3. Produção | Cozinha |
| 4. Uso das etiquetas | Cozinha |
| 5. Contagem | Estoque e gerência |
| 6. O que a gerência recebe | Gerência |
| 7 a 9. Uma semana, dúvidas e rotina | Todos |

---

## 1. A ideia

Há dois tipos de insumo, e cada um sai do estoque de um jeito:

| | Insumo bruto | Semi-preparado |
|---|---|---|
| O que é | O que se compra: tomate, farinha, refrigerante | O que a cozinha produz: molho, massa, base |
| Como entra | Pela compra | Pela produção concluída |
| Como sai | **Só na contagem semanal** | **Na hora, ao ler a etiqueta** |

Tudo o mais só **explica**: a estimativa das produções, as perdas declaradas e as vendas. Nada disso mexe no estoque.

```mermaid
flowchart LR
  C[Compra] --> B[Bruto]
  B --> K[Contagem semanal]
  O[Produção concluída] --> S[Semi-preparado<br/>com etiquetas]
  S --> Q[Leitura da etiqueta]
  S --> K
  K --> R[Relatório da gerência]
  Q --> R
  O -. estimativa .-> R
  P[Perda declarada] -.-> R
  V[Vendas] -.-> R
```

**Por que assim.** A cozinha não para para registrar cada tomate que pega. Ela registra o que produz e o que abre. Uma vez por semana, a contagem mostra o que saiu de verdade, e o sistema compara com o que era esperado.

## 2. Quem participa

| Quem | O que faz | O que vê |
|------|-----------|----------|
| **Cozinheiro** | Produz, lê etiquetas, devolve, declara perda | Porções dos semi-preparados. Nunca o estoque, custos ou valores |
| **Estoquista** | Lança compras e conta | Estoque, sem valores na contagem |
| **Admin** | Confere, valida, estorna e lê o relatório | Tudo |

Na cozinha há um **aparelho compartilhado**. Ele não guarda quem está usando: o cozinheiro se identifica com nome e PIN ao abrir a ação. No celular ou computador próprio, vale quem está logado.

---

## 3. Produção

### 3.1. Abrir

O cozinheiro escolhe o que vai produzir e a quantidade. O sistema mostra as quantidades da receita e, para os semi-preparados, **qual lote usar primeiro**.

Não reserva insumo e **não impede a produção por falta de saldo**.

### 3.2. Produzir

O bruto sai da prateleira sem registro.

Se a receita leva um semi-preparado, o cozinheiro **lê a etiqueta dele dentro da produção**. A porção sai na hora, e o sistema sabe de onde veio a validade.

> Exemplo: a base de lasanha leva 1 kg de molho. O cozinheiro lê duas porções de 0,5 kg dentro da produção da base.

### 3.3. Concluir

1. Informa quanto rendeu e como guardou: em **porções** (uma etiqueta para cada) ou **lote inteiro** (uma etiqueta só).
2. Confere as etiquetas lidas. Se leu alguma por engano, devolve ali mesmo.
3. Confirma com o PIN.

O sistema cria o lote, calcula a validade e imprime as etiquetas. A validade é a **menor** entre a da receita e a dos semi-preparados lidos.

| O que acontece | O que não acontece |
|----------------|--------------------|
| O semi-preparado entra no estoque | O bruto **não** baixa |
| O lote recebe o custo da receita | A produção **não** trava |
| O sistema guarda a estimativa do bruto | A estimativa **não** muda o estoque |

Concluir sem ler o semi-preparado da receita é possível, mas o lote fica marcado "origem não informada".

### 3.4. Cancelar

| Motivo | O que acontece |
|--------|----------------|
| Não usou | Devolve antes as etiquetas lidas na produção |
| Deu errado e perdeu | Nada volta. O bruto da receita vira perda declarada |

---

## 4. Uso das etiquetas

### 4.1. Ler para usar

No aparelho: **Ler etiqueta** → nome e PIN (uma vez) → lê quantas precisar. Um som confirma cada baixa.

| Como foi guardado | O que sai |
|-------------------|-----------|
| **Porção** | A etiqueta inteira |
| **Lote inteiro** | A quantidade digitada. A mesma etiqueta vale até o pote acabar |

> Pote de 5 kg de molho: lê e digita 1 kg. Restam 4 kg, com a mesma etiqueta.

A leitura não separa uso de perda: se a porção queimar depois, não há o que registrar.

### 4.2. Sobrou parte de uma porção

Etiquetar sobra: informa quanto sobrou, e o sistema imprime uma etiqueta nova, **com a mesma validade**. No lote inteiro não é preciso.

### 4.3. Leu por engano

Basta **ler a mesma etiqueta de novo**:

> "Porção 3 de 10 de Molho. Lida por Ana às 14:10. Devolver ao estoque?"

- **Quem devolve:** qualquer cozinheiro, com o próprio PIN. Ficam os dois nomes.
- **Até quando:** 12 horas. Depois, só o admin.
- **Durante a leitura:** a lista na tela tem "Desfazer".
- **Produção já concluída:** também pode. O lote novo mantém a validade impressa, e o sistema oferece ler a etiqueta certa. Se ela vencer antes do lote novo, o admin é avisado.
- **No lote inteiro:** escolhe Devolver, a leitura e a quantidade.
- **Não dá para devolver:** lote vencido, porção que já teve sobra etiquetada ou leitura anterior a uma contagem validada.

### 4.4. Etiqueta vencida

Não pode ser usada. O sistema oferece o **descarte do lote**, que sai como perda.

### 4.5. Estragou um insumo bruto

Declarar perda: insumo, quantidade, causa e PIN. **Não muda o estoque.** Serve para a gerência saber por que faltou quando a contagem chegar.

### 4.6. Movimentações

| | No aparelho | No app do cozinheiro |
|---|---|---|
| Mostra | O que todos os cozinheiros fizeram nas últimas 12 h | Só o que ele fez, em 7 dias |
| Para ver | Sem PIN | Logado |

Leituras, devoluções, sobras, produções, perdas e descartes, sempre sem saldo nem valor.

---

## 5. Contagem

### 5.1. Antes

- Lançar **todas as compras**, com a data e a hora em que chegaram.
- Concluir as produções abertas, quando possível.
- Contar no **fechamento**, com a cozinha parada.

### 5.2. Contar

| O que | Como |
|-------|------|
| Insumo bruto e revenda | Mede ou conta a quantidade |
| Porções | Lê **todas** as etiquetas da geladeira |
| Pote de lote inteiro | Lê a etiqueta **e pesa** |
| Semi-preparado sem etiqueta no sistema | Informa a quantidade |

A contagem cega continua: o estoquista não vê o saldo. Achou um pote sem etiqueta? Em geral é uma produção que ninguém concluiu: conclua a produção.

### 5.3. Enviar

O **envio fecha a semana**. O que acontecer depois (produção, leitura, compra) já é da semana seguinte, mesmo que o admin só valide no outro dia.

### 5.4. Conferir e validar

O admin resolve o que o sistema aponta:

| Precisa resolver | O que faz |
|------------------|-----------|
| Há mais na prateleira do que no sistema, acima da tolerância | Lança a compra que faltou, reconta, exclui o item com justificativa ou aceita com justificativa |
| Etiqueta já usada, mas achada na geladeira | Devolve pela contagem ou justifica |
| Outra contagem ou um estorno mexeu no mesmo insumo | Reconta |
| Compras | Marca "Todas as compras estão lançadas" |

E recebe avisos que não impedem: produção aberta, produção concluída durante a contagem, insumo recontado depois do envio, compra lançada depois da medição e consumo muito abaixo do estimado (sinal de compra esquecida).

Ao validar, o sistema acerta tudo de uma vez:

| Situação | O que o sistema faz |
|----------|---------------------|
| Bruto a menos | Baixa a diferença: é o consumo da semana |
| Etiqueta que não apareceu | Sai como "saída sem leitura" |
| Pote mais leve | Sai a diferença |
| Etiqueta devolvida que sumiu | Sai com o nome de quem devolveu |
| Sobra aceita | Entra no estoque |

### 5.5. Contou errado

- **Antes de validar:** reconta o item.
- **Depois:** o admin **estorna a contagem inteira**, com senha, e faz outra. As etiquetas voltam à situação anterior. Não dá para estornar se uma contagem posterior já mexeu nos mesmos insumos, se uma etiqueta devolvida por ela já saiu de novo ou se um lote ficaria negativo.

Não existe ajuste manual de estoque. Para acertar um insumo só, faz-se uma **contagem avulsa** dele.

---

## 6. O que a gerência recebe

### 6.1. O que não foi explicado

> **Não explicado** = saiu − estimado pelas produções − esperado pelas vendas − perdas declaradas

| Insumo | Saiu | Produções | Vendas | Perda | Não explicado |
|--------|------|-----------|--------|-------|---------------|
| Tomate | 14 kg | 8 kg | 5,6 kg | 0 | **0,4 kg** |
| Refrigerante | 20 un | 0 | 20 un | 0 | **0** |
| Molho | 3,5 kg | 1 kg | 2 kg | 0 | **0,5 kg** |

As cores ajudam: verde até 5% do que saiu, âmbar até 15% e vermelho acima.

"Não explicado" é uma **pista, não uma acusação**. Pode ser perda não declarada, receita desatualizada, erro de medição, produção não registrada ou desvio.

Sem as vendas, a baixa funciona igual, mas o insumo usado direto no prato fica sem comparação.

### 6.2. O CMV da semana

| | |
|---|---|
| Bruto que saiu na contagem | R$ 172,00 |
| − Semi-preparado produzido | −R$ 76,80 |
| + Semi-preparado que saiu | R$ 44,80 |
| **CMV** | **R$ 140,00** |

O produzido é descontado porque o bruto dele já está na primeira linha e o que sobrou ainda está na geladeira. Descartes somam, e sobras da contagem descontam; nesta semana não houve. A conta bate com a tradicional: estoque inicial + compras − estoque final.

O CMV da semana só aparece fechado quando **tudo** foi contado nesta contagem e na anterior. Contagem parcial mostra "parcial".

---

## 7. Uma semana na prática

| Dia | O que acontece | Muda o estoque? |
|-----|----------------|-----------------|
| Segunda | Chegam 10 kg de tomate | Sim: o tomate vai de 20 para 30 kg |
| Terça | Produz 5 kg de molho, em 10 porções. A receita pede 8 kg de tomate | Sim: entram 5 kg de molho. O tomate **continua em 30 kg** |
| Quarta | Lê 5 porções para o serviço; uma queima | Sim: o molho vai a 2,5 kg |
| Quinta | Lê 2 porções dentro da produção da base e conclui 4 kg | Sim: o molho vai a 1,5 kg e entram 4 kg de base |
| A semana toda | A salada usa 6 kg de tomate e saem 20 refrigerantes | Não |
| Domingo | Conta 16 kg de tomate, 28 refrigerantes e todas as etiquetas, e envia | Não |
| Segunda | O admin valida | Sim: baixam 14 kg de tomate e 20 refrigerantes |

O tomate do molho e o da salada saem **juntos**, na contagem. O relatório separa: 8 kg das produções, 5,6 kg das vendas e 0,4 kg sem explicação.

---

## 8. E se...?

| Situação | Resposta |
|----------|----------|
| Esquecer de ler uma etiqueta? | A contagem percebe que ela não está na geladeira e dá a saída. Não se sabe quem usou |
| Usar o pote e não digitar? | O peso na contagem mostra a diferença |
| Produzir sem abrir no sistema? | O semi-preparado fica sem etiqueta, e o bruto aparece como não explicado |
| A produção usar mais que a receita? | A diferença aparece como não explicado |
| Esquecer de lançar uma compra? | O consumo sai menor. O sistema avisa se ficar muito abaixo do estimado ou se houver sobra; fora disso, não percebe |
| Lançar a compra depois de validar? | A semana fecha com consumo menor, e a seguinte compensa |
| Uma produção ficar aberta na contagem? | O CMV da semana sai maior, e o da seguinte, menor |
| Não contar um insumo? | O CMV fica "parcial" |
| Faltar saldo no sistema para produzir? | A produção segue normalmente |
| Alguém devolver uma etiqueta que já usou? | Na contagem ela não aparece e sai com o nome de quem devolveu |
| O estoque mínimo avisar errado no meio da semana? | Pode acontecer com o bruto: o saldo dele só vale logo após contar |

## 9. Rotina

| Quando | Quem | O quê |
|--------|------|-------|
| Toda compra | Admin ou estoquista | Lançar com data e hora de chegada |
| Toda produção | Cozinheiro | Abrir, ler os semi-preparados, concluir e etiquetar |
| Todo uso de semi-preparado | Cozinheiro | Ler a etiqueta |
| Toda perda de bruto | Cozinheiro | Declarar |
| Toda semana | Admin | Importar as vendas |
| Toda semana, no fechamento | Estoquista | Contar todo o bruto, ler todas as etiquetas e pesar os potes |
| Após a contagem | Admin | Conferir, validar e ler o relatório |

Itens caros podem ser contados todo dia, sem mudar nada no modelo.

**Três hábitos sustentam o resultado:** lançar as compras, ler as etiquetas e contar tudo.

## 10. O que muda em relação a hoje

| Hoje | No novo modelo |
|------|----------------|
| A venda baixa o estoque | A venda só compara |
| A produção reserva, bloqueia e baixa o bruto | A produção registra e estima |
| A cozinha separa e devolve | A cozinha lê a etiqueta |
| A contagem só mostra a diferença | A contagem acerta o estoque |
| O ajuste é manual, item a item | Corrige-se devolvendo a etiqueta ou contando |
| O cozinheiro vê o estoque | Vê só as porções |

## 11. Limites

- O bruto é acompanhado por **período**, não por pessoa nem por dia.
- Uso e perda do semi-preparado ficam juntos.
- O relatório vale o que valem as receitas. Nas primeiras semanas, espere diferenças maiores.
- O mês só fecha exato com uma contagem completa no último dia.
- Os prazos (12 h, 7 dias) e as faixas de cor são iniciais e serão calibrados com o uso.
