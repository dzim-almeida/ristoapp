# Planejamento do CMV — proposta para validação

> **Arquivado em 2026-12-10.** O modelo de ciclos está em COMO-FUNCIONA (§5.6) e na ADR-003. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../SUMMARY.md); decisões: [ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md](../adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md).

| Campo | Valor |
|-------|-------|
| Status | **Modelo de ciclos aprovado em 2026-12-06.** Parâmetros de fechamento e ADR-003 pendentes. Não é spec, não altera código |
| Data | 2026-12-06 |
| Relação | Revê o método de [`PROGRESSO-CONTAGEM-E-ETIQUETA.md`](PROGRESSO-CONTAGEM-E-ETIQUETA.md) e as decisões 117 a 135 do [acordo](../ACORDO-CONTAGEM-E-ETIQUETA.md). Parte da [ADR-002](../adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) |

---

## 1. Objetivo

O CMV de um período é o **valor do consumo físico de insumos**, a custo médio do momento. Não é o CMV teórico (ficha × venda). A fórmula precisa:

1. ser **exata** dentro de cada ciclo, porque o ciclo começa e termina em medições comuns a todos os insumos ativos;
2. **não mostrar** número sem fechamento: ciclo incompleto não aparece, e não existe CMV estimado;
3. **nunca** criar ou destruir valor ao somar ciclos (conservação).

Aceitamos uma fórmula não perfeita, desde que o resultado seja reproduzível e tenha propriedades provadas por teste.

## 2. Premissas

| # | Premissa |
|---|----------|
| P1 | O livro registra todas as movimentações valoradas: compra, contagem, leitura de etiqueta, produção, perda, descarte e ajuste manual |
| P2 | Uma contagem é uma **medição**. No instante dela, o saldo do livro é igual ao saldo físico, depois que a própria contagem lança a diferença |
| P3 | Compra entra pela data do recebimento |
| P4 | Entre duas contagens, o consumo do bruto **não é rastreado linha a linha**. Ele é o resíduo da identidade (ADR-002, §2.3) |
| P5 | Vendas ficam **fora do relatório** enquanto o módulo de vendas estiver suspenso (decisões 5 e 7). Não entram no valor do CMV |
| P6 | A OP **não baixa o bruto** (ADR-002, §2.3). O consumo previsto da OP é estimativa, fora do livro, e só serve para explicar a diferença (§6) |

## 3. Identidade (exata nas medições)

Para um insumo `i`, com fechamentos comuns `m0 < m1` (§13):

```
CMV_i(m0, m1) = S0 + C − S1          (valores pelo livro)
              = − Σ valor(l)  para toda linha l em (m0, m1], tipo ∉ {compra, saldo inicial}
```

- `S0`: saldo valorado em `m0`. `S1`: saldo valorado em `m1`. `C`: compras em `(m0, m1]`.
- A igualdade vale porque, por P2, `S1` é o saldo do livro em `m1`, e a soma das linhas é a variação do saldo.
- **Estorno herda o tipo do original** (`inventory/services/ledger`, decisão 27). O estorno de uma compra fica fora do CMV, como deve. Verificado no código (`inventory/database/repository.py`, `ledger_totals`).

## 4. Decomposição do ciclo

Para cada ciclo `W = (m0, m1]` e insumo `i`, o CMV é a soma das linhas de `W` que não são compra nem saldo inicial:

```
CMV_W = Σ_{l ∈ W} −valor(l)        (exato, sem rateio)
```

- **Linhas de uso (K):** produção (`production_use`, `production_output` do semi), leitura de etiqueta (`label_use`), perdas (`waste`, incluindo perda do cozinheiro, descarte de vencido e perda do admin), ajuste manual (`stock_adjustment`) e estornos desses tipos. Cada uma tem a data em que foi lançada.
- **Linhas de contagem:** `count_consumption` e `count_surplus`. Cada uma tem a data da contagem que a gravou. A decisão 130 (linha no corte) está revisada: ver D7 em §8.

Como toda linha tem data, o consumo do bruto entre contagens também tem data, e a soma das linhas de um ciclo é o CMV do ciclo.

## 5. Ciclos no lugar do rateio

O rateio do resíduo (versão anterior, com status Medido, Parcial e Estimado) **foi removido**. Com linhas datadas e ciclos fechados por medições comuns (§13), não há resíduo a ratear. Por isso não existem status Parcial nem Estimado, e os dias de um período não são proporcionais.

A unidade do relatório é o **ciclo**, não o período pedido. Um período mostra os ciclos fechados que estão dentro dele.

## 6. Exemplo numérico (verifica a identidade)

Insumo com custo médio de R$ 10,00/kg, sem outras entradas. O uso da OP de 30 kg é só estimativa (P6) e serve apenas para explicar a diferença. Não entra no CMV.

| Passo | Movimento | Kg | R$ |
|-------|-----------|----|----|
| `m0` | Saldo do fechamento | 100 | 1.000 |
| dia 2 | Compra | +50 | +500 |
| dia 3 | Perda lançada pelo cozinheiro (K) | −5 | −50 |
| dia 3 | Uso estimado das OPs (fora do livro, P6) | (−30) | (−300) |
| `m1` | Contagem física de fechamento | 105 | 1.050 |
| `m1` | Linha da contagem: `count_consumption` | −40 | −400 |

- Identidade: `S0 + C − S1 = 1.000 + 500 − 1.050 = 450`.
- Soma das linhas: `50 + 400 = 450` ✓ (a perda de 50 e a contagem de 400).
- Explicação: `uso estimado 300 + perda declarada 50 + não explicado 100 = 450`. O "não explicado" é a diferença entre o uso estimado e o que a contagem achou. **Não é furto** (acordo 117).

O CMV de `m0` a `m1` é **R$ 450,00, exato**, independente de quanto a OP estimou. A estimativa só muda a explicação, não o número do relatório.

## 7. Resposta aos sete problemas

| # | Problema | Tratamento | Situação |
|---|----------|------------|----------|
| 1 | **Dia de contagem variável** | O ciclo é definido pela data do fechamento comum, não por contagem avulsa. Contagens extras de itens caros não fecham ciclo | Resolvido pela regra de ciclos (§13). Exige rotina de fechamento (§14, passo 2) |
| 2 | **Contagens parciais em itens caros** | A parcial atualiza o estoque e não fecha ciclo (§13, regra 2) | Resolvido. O corte por insumo foi **superado** |
| 3 | **Rastreio do bruto** | Entre contagens, o bruto é resíduo com a data da contagem que o fecha | Mantido. Sem mudança de fórmula |
| 4 | **Perdas e desperdício** | Perdas são linhas com data. Não mudam o total do ciclo, só a explicação | Mantido |
| 5 | **Controle de período** | Sem status Medido, Parcial ou Estimado. Ciclo fechado ou incompleto. Limite de 366 dias (`CMV_PERIOD_MAX_DAYS`) para o período pedido, como no código e na decisão 131 | Superado para o status. Limite a confirmar |
| 6 | **Falta de vendas** | Vendas ficam fora do relatório. Sem CMV % | Suspenso até o módulo de vendas voltar (decisões 5 e 7) |
| 7 | **Arquitetura** | Snapshot por fechamento (não por medição), com saldo, compras e linhas por tipo, na validação | Proposta, a decidir na ADR-003. Migração nova |

## 8. Decisões

| ID | Decisão | Situação |
|----|---------|----------|
| **D1** | Corte **por insumo** | **Superada.** Substituída pela regra de fechamento comum (§13) |
| **D2** | **Ajuste manual** (`stock_adjustment`, que volta com a Movimentações do admin) entra como componente **"ajustes"** | **Aprovada (2026-12-06).** Entra no CMV como componente e serve para resolver divergências |
| **D3** | **Pesagem do pote inteiro na contagem** fica (é a medição do semi de lote inteiro). **Leitura** continua sendo baixa total, sem quantidade | **Aprovada (2026-12-06).** Pesagem irregular sugere **emissão de nova etiqueta** na resolução de pendências, com opção de imprimir |
| **D4** | Rateio do resíduo | **Removida.** Com linhas datadas e ciclos fechados não há resíduo a ratear (§5) |
| **D5** | Período sem medição comum aparece como Estimado | **Superada.** Não existe CMV estimado (§15.5). Ciclo incompleto não aparece |
| **D6** | Instante da medição: o corte é o primeiro envio ou a validação? | **Revisada pela P1A:** o corte é o **primeiro envio** da contagem de fechamento. A validação só confirma |
| **D7** | Linha de contagem **parcial** é datada na data da contagem parcial, e não no corte (revisa a decisão 130) | **A confirmar.** Decorre da regra 2 de §13 e da datação das linhas em §4 |

## 8.1 Regras novas informadas pelo usuário (2026-12-06)

- **Etiqueta não lida** é divergência encontrada pela **validade**, quando o lote vence e entra em conflito com a contagem. Se a etiqueta **não for encontrada na contagem**, ela saiu do restaurante sem leitura, e **o validador da contagem indica o caminho**. Hoje o código baixa essa etiqueta automaticamente (`write_off.py`, decisão 111), o que muda com essa regra.
- **Pote inteiro com pesagem irregular:** a resolução de pendências sugere emitir **nova etiqueta**, com opção de imprimir.
- **Perda do cozinheiro e descarte de vencido** gravam no livro como **Perda**, e toda ação do cozinheiro que grava no livro exige **PIN**.
- **Movimentações do admin** volta a ter todas as funções anteriores, sem a aba de perda declarada (§15.7).

## 9. Propriedades a provar (testes)

Cada propriedade vira teste automatizado, com geração aleatória de sequências de movimentações usando `hypothesis`, autorizada como dependência de teste (§15.8).

| # | Propriedade |
|---|-------------|
| T1 | **Identidade:** em todo fechamento, `S0 + C − S1 = CMV`, com arredondamento de centavos declarado |
| T2 | **Aditividade:** para `m1` fechamento comum, `CMV(m0, m2) = CMV(m0, m1) + CMV(m1, m2)` |
| T3 | **Conservação:** o CMV de um período é igual à soma dos ciclos fechados que estão dentro dele |
| T4 | **Neutralidade:** compra, saldo inicial e estorno deles não alteram o CMV |
| T5 | **Estorno de medição:** desfazer a contagem de fechamento devolve o CMV do ciclo ao valor anterior, com o ciclo marcado como "revisado em" |
| T6 | **Independência por insumo:** uma parcial do insumo A não altera o CMV do insumo B |
| T7 | **Fechamento incompleto:** um ciclo em que algum insumo ativo não tem medição não aparece no relatório, e a validação aponta o insumo |
| T8 | **Sinal:** CMV negativo por insumo é permitido (sobra) e gera alerta, não bloqueio |
| T9 | **Independência do uso estimado:** trocar a estimativa de uso da OP não altera o CMV, só a explicação (P6) |
| T10 | **Parcial não fecha ciclo:** uma contagem parcial não cria ciclo fechado nem altera quais ciclos aparecem |
| T11 | **Contagem tardia (P6D):** uma contagem datada no dia do fechamento completa o ciclo incompleto, que passa a aparecer com essa data |
| T12 | **Estorno com data de hoje (P3A):** estorno em ciclo já validado entra com a data de hoje, e o ciclo fica marcado como "revisado em" |

## 10. Limites declarados no relatório

- Não é CMV teórico: é consumo físico valorado.
- Cada linha tem a data em que foi lançada. O consumo do bruto entre contagens é o resíduo, datado na contagem que o registra.
- Custo médio: a valoração muda com compras. A identidade vale no valor do livro. Com parcial em custo médio, o total de um ciclo pode mudar (§13, regra 2).
- Sobra e erro de leitura entram no resíduo, sem ser separados.
- Ciclo com insumo sem medição no fechamento não aparece.
- Sem CMV % enquanto as vendas estiverem suspensas.

## 11. O que não foi verificado

- A fórmula não foi rodada com dados reais. Os exemplos das §6 e §12 são aritméticos e devem virar casos de teste.
- `hypothesis` está autorizada (§15.8), mas ainda não instalada nem usada na suíte.
- A divergência de custo médio com parcial (R$ 85,00 com parcial, R$ 91,00 sem) veio da sessão de validação. Ainda não foi reproduzida no código.
- Não medi o impacto do fechamento comum na tela de relatório nem no tempo de consulta.
- Não verifiquei se `cmv.py` e `write_off.py` já tratam linhas de contagem parcial com data própria (decisão 130 revisada, D7).

## 12. Exemplos conferidos (casos de teste de referência)

Todos com custo fixo (R$ 40/kg e R$ 60/kg), para isolar a identidade. Os fechamentos comuns são nos dias 1, 8 e 15. Cada fechamento `d` fecha o ciclo `(d_anterior, d]`, e a linha datada no próprio dia de fechamento pertence ao ciclo que ela fecha. Com custo médio, os números mudam (ver a regra 2 da seção 13).

### 12.1 Carne (R$ 40/kg): fechamento, parcial no meio do ciclo e fechamento

| Dia | Evento | Livro (kg) | Livro (R$) |
|---|---|---|---|
| 1 | Fechamento C1: física 100 kg | 100 | 4.000 |
| 3 | Compra 50 kg | 150 | 6.000 |
| 5 | Perda lançada: 5 kg (−200) | 145 | 5.800 |
| 5 | Contagem parcial de carne: física 120 kg; lança −25 kg (−1.000). Não fecha ciclo | 120 | 4.800 |
| 8 | Compra 40 kg | 160 | 6.400 |
| 8 | Fechamento C2: física 130 kg; lança −30 kg (−1.200) | 130 | 5.200 |
| 10 | Compra 20 kg | 150 | 6.000 |
| 12 | Perda lançada: 4 kg (−160) | 146 | 5.840 |
| 15 | Fechamento C3: física 110 kg; lança −36 kg (−1.440) | 110 | 4.400 |

- **Ciclo 1 a 8:** `4.000 + 3.600 − 5.200 = 2.400`. Linhas: perda 200 + parcial 1.000 + contagem C2 1.200 = 2.400 ✓. Fechado.
- **Ciclo 8 a 15:** `5.200 + 800 − 4.400 = 1.600`. Linhas: perda 160 + contagem C3 1.440 = 1.600 ✓. Fechado.
- **Total 1 a 15:** `4.000 + 4.400 − 4.400 = 4.000` = 2.400 + 1.600 ✓.
- **Efeito da parcial:** sem ela, a diferença de 2.200 cairia toda no fechamento do dia 8. O total do ciclo 1 a 8 seria o mesmo (2.400), porque a parcial só mudou a data da linha dentro do ciclo. Isso vale só com custo fixo.

### 12.2 Queijo (R$ 60/kg): insumo sem medição no fechamento

| Dia | Evento | Livro (kg) | Livro (R$) |
|---|---|---|---|
| 1 | Fechamento C1: física 40 kg | 40 | 2.400 |
| 4 | Compra 20 kg | 60 | 3.600 |
| 7 | Perda lançada: 2 kg (−120) | 58 | 3.480 |
| 8 | Fechamento C2 **sem medição do queijo** | — | — |
| 9 | Contagem tardia do queijo, datada no dia 8 (P6D): física 50 kg; lança −8 kg (−480) | 50 | 3.000 |
| 12 | Compra 10 kg | 60 | 3.600 |
| 15 | Fechamento C3: física 46 kg; lança −14 kg (−840) | 46 | 2.760 |

- **Ciclo 1 a 8, antes da contagem tardia:** incompleto, pendência na validação. Não aparece no relatório.
- **Ciclo 1 a 8, depois da contagem tardia:** `2.400 + 1.200 − 3.000 = 600`. Linhas: perda 120 + contagem tardia 480 = 600 ✓. Fechado, com a data do fechamento.
- **Ciclo 8 a 15:** `3.000 + 600 − 2.760 = 840`. Linhas: contagem C3 840 ✓. Fechado.
- **Total 1 a 15:** `2.400 + 1.800 − 2.760 = 1.440` = 600 + 840 ✓.

### 12.3 Dois itens somados

| Item | Saldo inicial (dia 1) | Compras | Saldo final (dia 15) | CMV 1 a 15 |
|---|---|---|---|---|
| Carne | 4.000 | 4.400 | 4.400 | 4.000 |
| Queijo | 2.400 | 1.800 | 2.760 | 1.440 |
| **Total** | **6.400** | **6.200** | **7.160** | **5.440** |

- Identidade do total: `6.400 + 6.200 − 7.160 = 5.440` ✓.
- Por ciclo, somando os itens (sem rateio):

| Ciclo | Carne | Queijo | Total | Selo |
|---|---|---|---|---|
| 1 a 8 | 2.400 | 600 | 3.000 | Fechado |
| 8 a 15 | 1.600 | 840 | 2.440 | Fechado |
| 1 a 15 | 4.000 | 1.440 | 5.440 | Soma dos ciclos: 3.000 + 2.440 ✓ |

- O relatório mostra o CMV por ciclo fechado. Somar ciclos fechados dá o CMV do período. Não há CMV estimado: o ciclo 1 a 8 só aparece depois da contagem tardia do queijo.

## 13. Ciclos de fechamento comum (regra adotada)

**Problema que a regra resolve.** Com um período pedido e janelas por item, o mesmo livro dá resultados diferentes conforme a data escolhida. Um relatório de 1 a 8 no §12.2 mostraria o queijo como estimado, porque não há medição do queijo no dia 8. Com ciclos, um intervalo só aparece quando todos os insumos ativos foram medidos na mesma data.

**Regra**
1. **Fechamento comum.** Um ciclo é o intervalo entre dois fechamentos consecutivos. Em cada fechamento, todos os insumos ativos são medidos. Insumo inativo só sai do fechamento com saldo zero (§15.5).
2. **Parcial não fecha ciclo.** A contagem parcial atualiza o estoque e grava as diferenças na data em que foi feita, dentro do ciclo que a contém. Com custo fixo, o total do ciclo não muda; só a data das linhas muda (§12.1). Com custo médio, a parcial pode mudar o total: a sessão de validação mostrou R$ 85,00 com a parcial e R$ 91,00 sem ela. Isso revisa a decisão 6 de 2026-12-06 e precisa ser validado antes da ADR-003.
3. **Insumo sem medição no fechamento.** O ciclo fica incompleto e não aparece no relatório. A validação aponta o insumo como pendência, sem bloquear. Uma contagem tardia do insumo, datada no dia do fechamento (P6D), completa o ciclo (§12.2).
4. **Corte no primeiro envio** (P1A). A validação só confirma; não muda o corte. Uma contagem errada validada depois já fechou o ciclo, e só o estorno corrige.
5. **Relatório.** Mostra só ciclos fechados, em R$ e como "CMV fechado". É a soma dos itens, sem rateio, sem visão diária e sem estimativa. O CMV % fica suspenso até o módulo de vendas voltar. Período sem ciclo fechado não aparece.
6. **Lançamento em ciclo já fechado.** Lançamento retroativo só de entrada. Perda e ajuste entram com a data de hoje. O estorno entra com a data de hoje quando já houve contagem validada depois da linha original (P3A). O ciclo afetado fica marcado como "revisado em", com data e motivo.

A rotina de fechamento com o cliente (dia fixo e tamanho do ciclo) ainda precisa ser definida (§14, passo 2).

**Decisões substituídas por esta regra**
- Janelas fechadas (decisão 1) e cobertura como índice (decisão 2): substituídas pelo fechamento comum. Não existe "CMV estimado".
- Rateio (D4) e visão diária: removidos.
- Comparação com vendas (decisões 5 e 7): fora do relatório até o módulo de vendas voltar.
- Mantidas: período sem janela fechada não aparece (decisão 3) e o modelo de ciclos aprovado em 2026-12-06 (decisão 8).

## 14. Aplicação do modelo (não iniciada)

**Status:** modelo aprovado. Nenhuma spec foi escrita e nenhum código foi alterado. Isso segue a regra desta sessão de planejamento.

**Efeito sobre as decisões anteriores**
- **D1 (corte por insumo):** substituída pelo fechamento comum (§13).
- **D4 (rateio):** não existe mais. O relatório só mostra ciclos fechados.
- **Decisões 1 e 2 (janelas e cobertura):** substituídas por ciclos e "CMV fechado". Sem "CMV estimado".
- **Decisão 119 (corte global):** revisada pela P1A. O corte é o primeiro envio da contagem de fechamento.

**Passos previstos, em ordem**
1. **Revisar a ADR-002 e o acordo da Contagem:** decisões 94, 99, 105, 111, 119, 120, 123 e 138, e a regra de CMV (117, 130 a 135). Sem isso, o código não tem base de referência.
2. **Rotina de fechamento (definida em 2026-12-06):** toda segunda-feira, ciclo semanal, com parciais avulsas no meio da semana para itens caros (ADR-003, decisões 142 e 143). Falta confirmar com o cliente a capacidade de contagem na segunda.
3. **Escrever as specs** (skill `spec`), uma por tema:
   - fechamento de ciclo: medição de todos os insumos ativos na data de fechamento, corte no primeiro envio, pendência para insumo fora do fechamento e contagem tardia datada no fechamento;
   - relatório por ciclo: "CMV fechado" em R$, sem CMV estimado, sem visão diária, sem rateio e com CMV % suspenso;
   - leitura de etiqueta como baixa total, sem quantidade, sobra nem devolução;
   - pote: baixa só ao acabar; pesagem irregular quando o peso passa do saldo, com tolerância de 5% e sugestão de nova etiqueta;
   - perda do cozinheiro gravada no livro, lançada pela tela de insumos no aparelho (sem saldo), com PIN em toda ação que grava;
   - perda de semi pela tela de lotes (P12B);
   - cozinheiro sem PIN não lança no livro (P9B);
   - descarte de vencido com justificativa e PIN;
   - Movimentações do admin de volta à versão anterior, com ajuste manual para admin e estoquista (P11A);
   - leitor com QR, com código digitado só para o admin (P10C); código de barras depois, com configuração;
   - check "etiqueta lida" na conclusão da OP;
   - etiqueta não lida tratada como divergência na validade e na contagem, sem bloquear a validação;
   - remoção dos termos "desperdício" e "cobertura".
4. **Implementar por spec**, com os casos da seção 12 como testes e as propriedades T1 a T10 da seção 9.
5. **Vendas:** fora até o módulo de vendas voltar.

**Dependências que precisam de confirmação do cliente**
- Capacidade de contagem do cliente para a segunda-feira (passo 2). Ciclo semanal e dia já definidos.
- Quais insumos são "ativos" para o fechamento. Um insumo desativado sai da exigência só com saldo zero.

## 15. Lista consolidada de decisões (2026-12-06)

Fechamento da análise de impacto e das 22 perguntas em lotes. Cada item foi respondido pelo usuário; as recomendações da análise só entram quando foram aceitas.

### 15.1 Perda e descarte
- Perda do cozinheiro **grava no livro**, com causa, justificativa e confirmação. Lançada pela linha do insumo, sem saldo visível.
- Perda de semi pela **tela de lotes**, na linha do lote (P12B). A porção pela etiqueta fica como caminho futuro.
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
- Não lida: a validação **espera a classificação do validador** (Q4C, provisória; revisa a 154). Sai do livro conforme a classificação, conta no CMV e pode ser corrigida por ajuste manual de **admin ou estoquista** (P11A), sem tela dedicada.
- Vencida sem baixa: o **validador classifica** como perda por validade ou saída sem leitura.
- Etiqueta "Usada" achada na contagem: pendência, corrigida pelo **estorno**.

### 15.5 Contagem e CMV
- CMV por **ciclos de fechamento comum**. O relatório mostra só ciclos fechados, com "CMV fechado". Sem CMV estimado, sem cobertura e sem visão diária.
- Corte no **primeiro envio** (P1A; revisa a decisão 119): a validação só confirma. Uma contagem errada validada depois já fechou o ciclo, e só o estorno corrige.
- Lançamento retroativo: **só entrada**. Perda e ajuste entram com a data de hoje.
- Estorno (P3A): entra com a **data de hoje** quando já houve contagem validada depois da linha original.
- Contagem tardia (P6D): usa a **data do fechamento** do ciclo.
- Contagem parcial atualiza o estoque, mas **não fecha ciclo**.
- Período sem ciclo fechado **não aparece**.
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
| 130 | Linha de contagem datada no corte; a parcial passa a ser datada na data da contagem (D7, a confirmar) |
| 120 | Pote é baixado só ao acabar |

### 15.10 Pendências abertas
- Consequência do P9B (confirmada pelo usuário): cozinheiro sem PIN não lança nada no livro.
- P12B: a opção "ler como perda" (alternativa A) ficou anotada como caminho futuro. Confirmado pelo usuário.
- D7: a linha de contagem parcial é datada na data da contagem, e não no corte (revisa a decisão 130). Confirmado pelo usuário.
- Custo médio com parcial: o total do ciclo muda (R$ 85,00 com parcial, R$ 91,00 sem, mesmo consumo de 14 kg). Reproduzido pela identidade, ver ADR-003 §3. Não decidido se a diferença é aceita: questão aberta 1 da ADR-003.
- ADR-003 redigida em 2026-12-06 (`adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md`), com as decisões 142 a 167 no acordo. Falta revisar contra o código na sessão de validação.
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

Consequência do P9B confirmada: cozinheiro sem PIN não lança nada no livro. Pendências após este lote: confirmação do P12B quanto à nota sobre "ler como perda", e a confirmação de D7 (§8). As seções 1 a 14 foram revisadas para o modelo de ciclos em 2026-12-06.
