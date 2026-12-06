# Planejamento do CMV — proposta para validação

| Campo | Valor |
|-------|-------|
| Status | **Proposta, não aprovada.** Não é spec, não altera código |
| Data | 2026-12-06 |
| Relação | Revê o método de [`PROGRESSO-CONTAGEM-E-ETIQUETA.md`](./PROGRESSO-CONTAGEM-E-ETIQUETA.md) e as decisões 117 a 135 do [acordo](./ACORDO-CONTAGEM-E-ETIQUETA.md). Parte da [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) |

---

## 1. Objetivo

O CMV de um período é o **valor do consumo físico de insumos**, a custo médio do momento. Não é o CMV teórico (ficha × venda). A fórmula precisa:

1. ser **exata** onde há medição nas duas pontas;
2. ser **transparente** onde não há, marcando o que é estimado;
3. **nunca** criar ou destruir valor ao decompor o período (conservação).

Aceitamos uma fórmula não perfeita, desde que o resultado seja reproduzível e tenha propriedades provadas por teste.

## 2. Premissas

| # | Premissa |
|---|----------|
| P1 | O livro registra todas as movimentações valoradas: compra, contagem, leitura de etiqueta, produção, perda, descarte e ajuste manual |
| P2 | Uma contagem é uma **medição**. No instante dela, o saldo do livro é igual ao saldo físico, depois que a própria contagem lança a diferença |
| P3 | Compra entra pela data do recebimento |
| P4 | Entre duas medições, o consumo do bruto **não é rastreado linha a linha**. Ele é o resíduo da identidade (ADR-002, §2.3) |
| P5 | Vendas são informação auxiliar: pesam o rateio e dão o esperado. Não entram no valor |
| P6 | A OP **não baixa o bruto** (ADR-002, §2.3). O consumo previsto da OP é estimativa, fora do livro |

## 3. Identidade (exata nas medições)

Para um insumo `i`, com medições `m0 < m1` (instantes de medição do próprio insumo `i`):

```
CMV_i(m0, m1) = S0 + C − S1          (valores pelo livro)
              = − Σ valor(l)  para toda linha l em (m0, m1], tipo ∉ {compra, saldo inicial}
```

- `S0`: saldo valorado em `m0`. `S1`: saldo valorado em `m1`. `C`: compras em `(m0, m1]`.
- A igualdade vale porque, por P2, `S1` é o saldo do livro em `m1`, e a soma das linhas é a variação do saldo.
- **Estorno herda o tipo do original** (`inventory/services/ledger`, decisão 27). O estorno de uma compra fica fora do CMV, como deve. Verificado no código (`inventory/database/repository.py`, `ledger_totals`).

## 4. Decomposição da janela

Para cada janela `W = (m0, m1]` e insumo `i`, o CMV se divide em:

- **Linhas com data conhecida (K):** produção (`production_use`, `production_output` do semi), leitura de etiqueta (`label_use`), perdas (`waste`, incluindo perda do cozinheiro, descarte de vencido e perda do admin), ajuste manual (`stock_adjustment`) e estornos desses tipos.
- **Resíduo (R_W):** a parte que só a contagem fecha. Vem das linhas `count_consumption` e `count_surplus`, gravadas com a data do corte `m1` (decisão 130).

```
CMV_W = Σ_{K ∈ W} −valor(K)  +  R_W
R_W   = CMV_W − Σ_{K ∈ W} −valor(K)          (exato no total, sem data dentro de W)
```

O resíduo é **exato em total** e **desconhecido em data dentro da janela**. Isso é o que o rateio (§5) trata.

## 5. Período que não coincide com medições

Para um período `Q = [a, b]`:

```
CMV(Q) = Σ_{K com data em Q} −valor(K)  +  Σ_W R_W · w_W(Q)
```

- `w_W(Q)` é a fração de `R_W` atribuída a `Q`: a fração dos dias de `W` que caem em `Q`, ponderada pelas vendas esperadas por dia. Sem vendas, ponderação uniforme por dia. **Regra explícita**, não heurística escondida.
- **Status do período**, por insumo e no total:
  - **Medido:** as duas pontas de `Q` são medições do insumo. Cada janela de `Q` é inteira.
  - **Parcial:** uma ponta cai dentro de uma janela. Rateio pelo passo 5 acima.
  - **Estimado:** `Q` avança além da última medição. O resíduo diário é o último resíduo dividido pelos dias.

## 6. Exemplo numérico (verifica a identidade)

Insumo com custo médio de R$ 10,00/kg, sem outras entradas. Uso da OP de 30 kg é só estimativa (P6).

| Passo | Movimento | Kg | R$ |
|-------|-----------|----|----|
| `m0` | Saldo medido | 100 | 1.000 |
| dia 2 | Compra | +50 | +500 |
| dia 3 | Perda lançada pelo cozinheiro (K) | −5 | −50 |
| dia 3 | Uso estimado das OPs (fora do livro, P6) | (−30) | (−300) |
| `m1` | Contagem física | 105 | 1.050 |
| `m1` | Linha da contagem: `count_consumption` (R) | −40 | −400 |

- Identidade: `S0 + C − S1 = 1.000 + 500 − 1.050 = 450`.
- Soma das linhas: `50 + 400 = 450` ✓ (a perda de 50 e a contagem de 400).
- Decomposição: `uso estimado 300 + perda declarada 50 + não explicado 100 = 450`. O "não explicado" é a diferença entre o uso estimado e o que a contagem achou. **Não é furto** (acordo 117).

O CMV de `m0` a `m1` é **R$ 450,00, exato**, independente de quanto a OP estimou. A estimativa só muda a decomposição.

## 7. Resposta aos sete problemas

| # | Problema | Tratamento proposto | Efeito na fórmula |
|---|----------|---------------------|-------------------|
| 1 | **Dia de contagem variável** | Os cortes são instantes, não dias. O período é cortado por instante. O dia operacional (4h) só serve para atribuir linhas K | Nenhum dia fixo de contagem é exigido |
| 2 | **Contagens parciais em itens caros** | Hoje o corte é global (`complete_cuts`, por execução completa). Proposta: **corte por insumo**, usando as medições do próprio insumo (`last_counted_at` já existe no modelo). Insumo medido nas duas pontas tem CMV fechado. O total informa a **cobertura** (% do valor com as duas pontas) | Muda a decisão 119 (corte global) |
| 3 | **Rastreio do bruto** | Entre medições, o bruto é resíduo. O total está certo; a data, aproximada. Leituras e perdas lançadas reduzem o resíduo, e o que sobra é o que a contagem fecha | Sem mudança de fórmula; só de dados |
| 4 | **Perdas e desperdício** | Perdas lançadas são K, com data. A contagem não as repete: a identidade já as absorve. A decomposição mostra uso estimado, perda declarada e não explicado | Perda lançada não altera o total, só a decomposição |
| 5 | **Controle de período** | Período com status (Medido, Parcial, Estimado). Limite de 135 dias (`CMV_PERIOD_MAX_DAYS`) mantido | Nenhum CMV fechado sem medição nas pontas |
| 6 | **Falta de vendas** | Vendas só pesam o rateio e dão o esperado. Sem vendas: ponderação uniforme, marcada. Relatório refinado depende de vendas e mostra selo quando não há | Não afeta o valor, só a data e a decomposição |
| 7 | **Arquitetura** | Hoje o CMV lê as linhas do livro a cada consulta (`cmv.py`, `_read_lines`). Proposta: gravar um **snapshot por medição**, por insumo: saldo, compras, K por tipo e resíduo, na validação. A consulta soma snapshots e rateia só as pontas | Migração nova. Custo G |

## 8. Decisões que preciso de você

| ID | Decisão | Situação |
|----|---------|----------|
| **D1** | Corte **por insumo** (substitui o corte global da decisão 119) | **Pendente.** O usuário pediu para entender a diferença entre os CMVs e o que é o corte. Explicado na sessão; aguarda confirmação |
| **D2** | **Ajuste manual** (`stock_adjustment`, que volta com a Movimentações do admin) entra como componente **"ajustes"** | **Aprovada (2026-12-06).** Entra no CMV como componente e serve para resolver divergências |
| **D3** | **Pesagem do pote inteiro na contagem** fica (é a medição do semi de lote inteiro). **Leitura** continua sendo baixa total, sem quantidade | **Aprovada (2026-12-06).** Pesagem irregular sugere **emissão de nova etiqueta** na resolução de pendências, com opção de imprimir |
| **D4** | Rateio do resíduo: vendas esperadas por dia; sem vendas, uniforme; sempre marcado | **Adiada.** O usuário quer aprofundar depois |
| **D5** | Período sem as duas pontas aparece **Estimado**, sem CMV fechado | **Aprovada (2026-12-06)** |
| **D6** | Instante da medição: o **corte** é o primeiro envio (hoje) ou a **validação** da medição do insumo? | **Aprovada (2026-12-06):** validação |

## 8.1 Regras novas informadas pelo usuário (2026-12-06)

- **Etiqueta não lida** é divergência encontrada pela **validade**, quando o lote vence e entra em conflito com a contagem. Se a etiqueta **não for encontrada na contagem**, ela saiu do restaurante sem leitura, e **o validador da contagem indica o caminho**. Hoje o código baixa essa etiqueta automaticamente (`write_off.py`, decisão 111), o que muda com essa regra.
- **Pote inteiro com pesagem irregular:** a resolução de pendências sugere emitir **nova etiqueta**, com opção de imprimir.
- **Perda do cozinheiro e descarte de vencido** gravam no livro como **Perda**, e toda ação do cozinheiro que grava no livro exige **PIN**.
- **Movimentações do admin** volta à versão anterior, com Saída, Perda e Ajuste manual.

## 9. Propriedades a provar (testes)

Cada propriedade vira teste automatizado, com geração aleatória de sequências de movimentações (se a suíte tiver `hypothesis`; senão, casos gerados com semente fixa).

| # | Propriedade |
|---|-------------|
| T1 | **Identidade:** em toda medição, `S0 + C − S1 = CMV`, com arredondamento de centavos declarado |
| T2 | **Aditividade:** para `m1` medição de `i`, `CMV(m0, m2) = CMV(m0, m1) + CMV(m1, m2)` |
| T3 | **Conservação:** para qualquer partição de um período em subperíodos, a soma dos subperíodos é igual ao período |
| T4 | **Neutralidade:** compra, saldo inicial e estorno deles não alteram o CMV |
| T5 | **Estorno de medição:** desfazer a contagem devolve o CMV ao valor anterior |
| T6 | **Independência por insumo:** medir o insumo A não altera o CMV do insumo B |
| T7 | **Cobertura monótona:** medir mais um insumo nunca reduz a cobertura |
| T8 | **Sinal:** CMV negativo por insumo é permitido (sobra) e gera alerta, não bloqueio |
| T9 | **Independência do uso estimado:** trocar a estimativa de uso da OP não altera o CMV, só a decomposição (P6) |
| T10 | **Contagem parcial:** um período com medição só em uma ponta não tem status Medido |

## 10. Limites declarados no relatório

- Não é CMV teórico: é consumo físico valorado.
- Entre medições, a **data** do consumo é aproximada; o **total** é exato.
- Custo médio: a valoração muda com compras. A identidade vale no valor do livro.
- Sobra e erro de leitura entram no resíduo, sem ser separados.
- Período sem medição nas pontas não tem CMV fechado.

## 11. O que não foi verificado

- A fórmula não foi rodada com dados reais. O exemplo do §6 é aritmético e deve virar caso de teste.
- Não verifiquei se a suíte atual já usa `hypothesis` para T1 a T10.
- Não medi o impacto de D1 na tela de relatório nem no tempo de consulta.

## 12. Exemplos conferidos (casos de teste de referência)

Todos com custo médio fixo, para isolar a identidade. Dias são operacionais; o dia 1 é o corte inicial, e o corte do dia `d` fecha a janela `(d_anterior, d]`. Pela regra de corte, a linha da contagem com data do corte pertence à janela que ela fecha.

### 12.1 Carne (R$ 40/kg): contagem completa, parcial e completa

| Dia | Evento | Livro (kg) | Livro (R$) |
|---|---|---|---|
| 1 | Contagem completa C1: física 100 kg | 100 | 4.000 |
| 3 | Compra de 50 kg | 150 | 6.000 |
| 5 | Perda lançada: 5 kg | 145 | 5.800 |
| 8 | Contagem parcial P (carne incluída): física 120 kg; lança −25 kg (−1.000) | 120 | 4.800 |
| 10 | Compra de 40 kg | 160 | 6.400 |
| 15 | Contagem completa C2: física 130 kg; lança −30 kg (−1.200) | 130 | 5.200 |

- **Janela 1 (1 a 8):** `4.000 + 2.000 − 4.800 = 1.200`. Linhas: perda 200 + contagem 1.000 = 1.200 ✓
- **Janela 2 (8 a 15):** `4.800 + 1.600 − 5.200 = 1.200`. Linhas: contagem 1.200 ✓
- **Período 1 a 15:** `4.000 + 3.600 − 5.200 = 2.400` = 1.200 + 1.200 ✓. Selo Medido.
- **Período 1 a 8:** 1.200, Medido (fechado pela parcial).
- **Período 9 a 15:** 1.200, Medido.
- **Período 5 a 10:** perda 200 inteira + `1.000 × 4/7 ≈ 571,43` (janela 1, dias 5 a 8) + `1.200 × 2/7 ≈ 342,86` (janela 2, dias 9 e 10). Total **1.114,29**, Parcial, com rateio uniforme.
- **Sem a parcial:** o período 1 a 8 teria só 200, sem CMV fechado. O total 1 a 15 continua 2.400.

### 12.2 Queijo (R$ 60/kg): só contagens completas

| Dia | Evento | Livro (kg) | Livro (R$) |
|---|---|---|---|
| 1 | Contagem completa C1: física 40 kg | 40 | 2.400 |
| 4 | Compra de 20 kg | 60 | 3.600 |
| 6 | Uso da OP, cerca de 10 kg, **só estimativa** (fora do livro) | 60 | 3.600 |
| 9 | Perda lançada: 2 kg | 58 | 3.480 |
| 12 | Compra de 10 kg | 68 | 4.080 |
| 15 | Contagem completa C2: física 50 kg; lança −18 kg (−1.080) | 50 | 3.000 |

- **Período 1 a 15:** `2.400 + 1.800 − 3.000 = 1.200` = perda 120 + contagem 1.080 ✓. Selo Medido.
- **Período 5 a 10:** perda 120 inteira + `1.080 × 6/14 ≈ 462,86`. Total **582,86**, Estimado (sem medição no período).
- Decomposição do 1.200: perda 120, uso estimado da OP 600, não explicado 480.

### 12.3 Dois itens somados

| Item | Saldo inicial (dia 1) | Compras | Saldo final (dia 15) | CMV 1 a 15 | Selo |
|---|---|---|---|---|---|
| Carne | 4.000 | 3.600 | 5.200 | 2.400 | Medido |
| Queijo | 2.400 | 1.800 | 3.000 | 1.200 | Medido |
| **Total** | **6.400** | **5.400** | **8.200** | **3.600** | Medido |

- Identidade do total: `6.400 + 5.400 − 8.200 = 3.600` ✓.
- Componentes: perdas 320 (200 + 120); contagens 3.280 (2.200 + 1.080). Soma 3.600 ✓.
- Não explicado total: 1.480 (1.000 + 480).
- **Período 1 a 8 (restaurante):** carne 1.200 (Medido) + queijo 540 (`1.080 × 7/14`, Estimado) = **1.740**, selo Parcial, cobertura por CMV `1.200 ÷ 1.740 ≈ 69%`.
- **Período 5 a 10 (restaurante):** 1.114,29 + 582,86 = **1.697,15**, Parcial.

Somar os CMVs dos itens dá o CMV do restaurante. CMV % e selo do total não são somas: precisam de regra própria (ver §13).

## 13. Cobertura e período comum (em discussão)

**Problema.** O relatório pede um período único para todos os itens. Com os mesmos dados do §12, a cobertura muda só com a escolha do período:

| Período pedido | Carne | Queijo | Cobertura por CMV | Selo |
|---|---|---|---|---|
| 1 a 15 | Medido, 2.400 | Medido, 1.200 | 100% | Medido |
| 1 a 8 | Medido, 1.200 | Estimado, 540 | 69% | Parcial |
| 8 a 15 | Medido, 1.200 | Estimado, 737,14 | 62% | Parcial |
| 10 a 15 | Parcial, 1.028,57 | Estimado, 462,86 | 0% | Estimado |

O período 10 a 15 aparece como **Estimado** com cobertura zero, embora o livro esteja completo. Não há medição do dia 10 para nenhum dos dois itens, então o CMV desse intervalo não é identificável. O problema é o período escolhido, não a qualidade dos dados.

**Opções para discutir**

| Opção | Como funciona | Vantagem | Desvantagem |
|---|---|---|---|
| **A. Período pedido, como está** | Período fixo; cada item é medido ou estimado dentro dele | Responde exatamente ao que foi pedido | Relatórios em datas sem contagem ficam quase sempre estimados |
| **B. Janelas fechadas** | O relatório lista intervalos entre medições de cada item, sem forçar um período único | CMV sempre exato onde há medição | Cada item tem datas diferentes; o total soma janelas que não são a mesma |
| **C. Cobertura por valor de estoque** | Cobertura = valor do saldo medido ÷ valor do saldo total, no início do período | Não depende do período pedido; mede a qualidade da base | Não reflete o peso de cada item no CMV |
| **D. Híbrido** | Opção A para o total pedido, com a cobertura por CMV; e a lista das janelas fechadas para o CMV % | Mantém a resposta ao período e dá uma base comparável | Duas visões para o mesmo número |

**Decisões registradas (2026-12-06)**
1. **Janelas fechadas** como base do relatório. O CMV exato é a soma das janelas fechadas de cada item. O CMV % usa a receita do **intervalo comum** em que todos os itens estão fechados.
2. **Cobertura** deixa de ser um índice. O relatório mostra **"CMV fechado"** e **"CMV estimado"**, em valor e percentual. A cobertura por valor de estoque, se existir, fica como indicador de saúde da contagem, separado do CMV.
3. Um período **sem janela fechada** em nenhum item **não aparece** no relatório.

**Decisões de 2026-12-06, sobre as recomendações do usuário:**
4. **Pendência de cobertura resolvida pela rotina de fechamento** (ver recomendação, a confirmar): o relatório só usa datas de **fechamento comum** a todos os insumos ativos. Sem fechamento comum, o período não aparece.
5. **Comparação com vendas desativada por enquanto.** Saem do relatório: "esperado das vendas", rateio por vendas (fica a ponderação uniforme, se ainda houver rateio) e o CMV % sobre a receita, que depende de vendas. O CMV em R$ continua.

**Decisões 6 e 7 (2026-12-06):**
6. **Contagens parciais não fecham ciclo.** As diferenças que elas gravam continuam no total do ciclo, e só mudam a data dentro dele. O total do ciclo não muda com ou sem a parcial. Um insumo ativo sem medição no fechamento torna o ciclo incompleto, com pendência na validação.
7. **Comparação com vendas volta junto com o módulo de vendas**, e fica fora deste planejamento até lá.

**Modelo aprovado em 2026-12-06 (decisão 8):** ciclos com fechamento comum. A recomendação abaixo passa a ser a base do planejamento.

**Recomendação aprovada:**
- **Rotina de fechamento** para o cliente: uma data (ou dia da semana) fixa por ciclo, em que **todos os insumos ativos** são medidos. Contagens extras para itens caros podem acontecer em outros dias, mas só as medições nas datas de fechamento contam para o CMV.
- **Validação da contagem:** ao validar, o sistema indica quais insumos ficaram fora do fechamento do ciclo, como pendência para o validador, não como bloqueio.
- **Relatório por ciclo:** cada ciclo é um intervalo entre dois fechamentos consecutivos. O CMV em R$ é a soma dos itens. Não há rateio, não há visão diária e não há estimativa de período.
- **Efeito sobre o restante do documento:** com ciclos fixos, a decisão D4 (rateio) deixa de ser necessária, e a seção 13 vira uma regra de fechamento. Os snapshots da seção 7 ficam simples, porque os limites são sempre datas de fechamento.
- **Lançamento retroativo** em ciclo já fechado: o ciclo é marcado como "revisado em", com a data e o motivo.
- **CMV % suspenso** até o módulo de vendas voltar, por causa da desativação da comparação.

## 14. Aplicação do modelo (não iniciada)

**Status:** modelo aprovado. Nenhuma spec foi escrita e nenhum código foi alterado. Isso segue a regra desta sessão de planejamento.

**Efeito sobre as decisões anteriores**
- **D1 (corte por insumo):** substituída pelo fechamento comum. Não se aplica mais.
- **D4 (rateio):** deixa de ser necessária, porque o relatório só mostra ciclos fechados.
- **Decisão 119 (corte global no primeiro envio):** mantém-se a ideia de corte, mas o corte passa a ser a **validação do fechamento comum**.

**Passos previstos, em ordem**
1. **Revisar a ADR-002 e o acordo da Contagem:** decisões 94, 99, 105, 111, 119, 120, 123 e 138, e a regra de CMV (117, 130 a 135). Sem isso, o código não tem base de referência.
2. **Definir a rotina de fechamento com o cliente:** capacidade de contagem, dia fixo e tamanho do ciclo.
3. **Escrever as specs** (skill `spec`), uma por tema:
   - fechamento de ciclo, com pendência para insumo fora do fechamento;
   - relatório por ciclo, com "CMV fechado" e "CMV estimado", sem visão diária, sem rateio e com CMV % suspenso;
   - leitura de etiqueta como baixa total, sem quantidade, sobra nem devolução;
   - pesagem do pote irregular com sugestão de nova etiqueta;
   - perda do cozinheiro gravada no livro, com PIN em toda ação que grava;
   - descarte de vencido com justificativa e PIN;
   - Movimentações do admin de volta à versão anterior;
   - leitor com QR e Code 128, com formato de etiqueta definido;
   - checkbox na conclusão da OP;
   - etiqueta não lida tratada como divergência na validade e na contagem, com caminho escolhido pelo validador;
   - remoção dos termos "desperdício" e "cobertura".
4. **Implementar por spec**, com os casos da seção 12 como testes e as propriedades T1 a T10 da seção 9.
5. **Vendas:** fora até o módulo de vendas voltar.

**Dependências que precisam de confirmação do cliente**
- Tamanho do ciclo e dia de fechamento (passo 2).
- Quais insumos são "ativos" para o fechamento. Um insumo desativado sai da exigência, sem apagar o histórico.

## 15. Lista consolidada de decisões (2026-12-06)

Fechamento da análise de impacto e das 22 perguntas em lotes. Cada item foi respondido pelo usuário; as recomendações da análise só entram quando foram aceitas.

### 15.1 Perda e descarte
- Perda do cozinheiro **grava no livro**, com causa, justificativa e confirmação. Lançada pela linha do insumo, sem saldo visível.
- Perda de lote porcionado: porção inteira pela **etiqueta**; pote ou resto pela **quantidade**.
- Descarte de lote vencido: botão explícito em Lotes e Validade, com confirmação, justificativa e PIN.
- Correção ou cancelamento de perda: **só admin**, por estorno. Revisa a decisão 106.
- Cancelar OP com perda grava o bruto da ficha no livro.

### 15.2 Leitura, pote e semi
- Leitura de etiqueta é **baixa total**: sem quantidade, sem sobra e sem devolução pela leitura.
- Correção de leitura feita por engano: **estorno da linha**, pelo admin.
- Pote inteiro: a baixa acontece **só quando o pote acaba**. A contagem pesa o resto.
- Pesagem irregular (P5A): só quando o peso **passa do saldo**, com tolerância de **5% do saldo**. Irregular sugere etiqueta nova, com opção de imprimir.
- Semi **sem lote** aceita ajuste manual. Semi **com lote** só por etiqueta e estorno.

### 15.3 OP
- Baixa do semi pela leitura do QR, feita **em separado**, fora da OP.
- Concluir a OP exige o check "etiqueta lida". O check é declaração: a OP não depende da leitura em si.
- **Validade herdada da leitura: ignorada.** O lote novo segue a validade da ficha. Risco aceito.

### 15.4 Etiqueta não lida e vencida
- Não lida: **não bloqueia** a validação. Sai do livro, conta no CMV e pode ser corrigida por ajuste manual de **admin ou estoquista** (P11A), sem tela dedicada.
- Vencida sem baixa: o **validador classifica** como perda por validade ou saída sem leitura.
- Etiqueta "Usada" achada na contagem: pendência, corrigida pelo **estorno**.

### 15.5 Contagem e CMV
- CMV por **ciclos de fechamento comum**. O relatório mostra só ciclos fechados, com "CMV fechado". Sem CMV estimado, sem cobertura e sem visão diária.
- Corte no **primeiro envio** (P1A; revisa a decisão 119): a validação só confirma. Uma contagem errada validada depois já fechou o ciclo, e só o estorno corrige.
- Lançamento retroativo: **só entrada**. Perda e ajuste entram com a data de hoje.
- Estorno (P3A): entra com a **data de hoje** quando já houve contagem validada depois da linha original.
- Contagem tardia (P6D): usa a **data do fechamento** do ciclo.
- Contagem parcial atualiza o estoque, mas **não fecha ciclo**.
- Período sem janela fechada **não aparece**.
- Insumo inativo só é desativado com **saldo zero**. Se tiver saldo, o sistema pede que ele seja zerado antes.

### 15.6 Cozinheiro
- Não vê Movimentações nem "Minhas movimentações".
- Vê o Estoque só com **nome e unidade**, sem saldo. Lança perda a partir da linha do insumo, pela tela de insumos no aparelho (P7A).
- Todo lançamento que grava no livro fica **no aparelho**, com PIN. No app, só consulta.
- PIN (P9B): o cozinheiro **cria o próprio PIN**, como hoje. O admin não cadastra PIN.

### 15.7 Movimentações, vendas e leitor
- Movimentações do admin volta à **versão anterior**, sem a aba de perda declarada.
- Vendas: a comparação com o CMV sai do relatório; o código fica guardado e escondido. CMV % suspenso.
- Leitor: **QR apenas**, por enquanto. Código de barras entra depois, com configuração para escolher entre QR e código de barras.

### 15.8 Processo
- Retrabalho na **mesma branch** `feat/count-and-label`. Junção com a `develop` no fim.
- Biblioteca **`hypothesis`** autorizada, só como dependência de teste.

### 15.9 Revisões de decisões anteriores (para a ADR-003)

| Decisão anterior | Revisão |
|---|---|
| 122 | O cozinheiro vê nome e unidade de insumos |
| 106 | A cozinheira não corrige a própria perda |
| 96 | PIN só no aparelho |
| 7 (original) | A OP não depende de leitura, mas o check "etiqueta lida" bloqueia a conclusão |
| 111 | Etiqueta não lida sai do livro e conta no CMV |
| 119 | Corte no primeiro envio (P1A); a validação só confirma |
| 120 | Pote é baixado só ao acabar |

### 15.10 Pendências abertas
- Consequência do P9B (confirmada pelo usuário): cozinheiro sem PIN não lança nada no livro.
- P12B: a opção "ler como perda" (alternativa A) ficou anotada como caminho futuro. Confirmar que não entra agora.
- Redação da ADR-003 com as revisões de 15.9.
- Revisão do acordo da Contagem e nova rodada de Figma para as telas afetadas.
- Sessão de validação, para revisar esta lista contra o relatório de impacto e fechar o relatório final.
- Commit e push deste documento, quando o usuário pedir.

## 16. Respostas P1 a P12 (2026-12-06)

Lotes de perguntas da análise de impacto, respondidos no chat. As alternativas são as do próprio lote; as decisões acima que elas revisam estão nas linhas citadas.

| Pergunta | Tema | Resposta | Efeito no planejamento |
|---|---|---|---|
| P1 | Corte | A: corte no primeiro envio | Revisa a decisão 119 (ver 15.5) |
| P2 | Correção de etiqueta | A: estorno da leitura pelo admin; semi com lote não aceita ajuste manual | Confirma 15.2 |
| P3 | Data do estorno | A: data de hoje, quando já houve contagem validada depois da linha | Ver 15.5 |
| P4 | Perda do pote durante a medição | A: mesma proteção do bruto | Ver 15.2 e 15.5 |
| P5 | Pesagem irregular | A: irregular só quando o peso passa do saldo, com tolerância de 5% | Ajusta 15.2 |
| P6 | Fechamento com insumo faltando | D: contagem tardia com a data do fechamento | Ver 15.5 |
| P7 | Onde o cozinheiro lança perda | A: tela de insumos no aparelho, sem saldo | Ajusta 15.6 |
| P8 | Cancelar OP com perda quando o saldo do livro zerou | A: grava até o saldo que existe e avisa o resto | Complementa 15.1 |
| P9 | PIN | B: o cozinheiro cria o próprio PIN, como hoje | Ajusta 15.6; consequência em 15.10 |
| P10 | Leitor | C: cozinheiro só com câmera (QR); código digitado só para o admin | Confirma 15.7 |
| P11 | Ajuste manual | A: admin e estoquista | Ajusta 15.4 |
| P12 | Perda de semi pela etiqueta | B: perda só pela tela de lotes; "ler como perda" anotada como caminho futuro | Ver 15.10 |

Consequência do P9B confirmada: cozinheiro sem PIN não lança nada no livro. Pendências após este lote: confirmação do P12B quanto à nota sobre "ler como perda". As correções das seções 12.1, 13 e 14 continuam abertas.
