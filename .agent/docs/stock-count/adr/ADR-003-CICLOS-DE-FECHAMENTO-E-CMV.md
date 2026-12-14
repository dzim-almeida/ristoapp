# ADR-003 — CMV por ciclos de fechamento comum, sem estimativa, e correções de baixa e perda

| Campo | Valor |
|-------|-------|
| Status | **Aceita** (2026-12-06, pelo usuário), com as decisões 142 a 167 do [acordo](../ACORDO-CONTAGEM-E-ETIQUETA.md). Implementada pelas specs 29 a 32 (2026-12-06 e 2026-12-07) |
| Módulos | `stock_count`, `inventory`, `production`, `operational`, `auth` (PIN, leitura), `sales` (suspensa) |
| Decisores | Usuário, na conversa de 2026-12-06 (análise de impacto P1 a P12, D6 e D7) |
| Revisa | [ADR-002](./ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md), nas partes listadas em §2.3 e §2.9. O restante da ADR-002 segue valendo: o bruto sai pela contagem, o semi sai pela etiqueta e a OP não baixa o bruto |
| Decisões detalhadas | [Acordo, Revisão 7](../ACORDO-CONTAGEM-E-ETIQUETA.md) (decisões 142 a 167). Histórico em [planejamento do CMV](../archive/PLANEJAMENTO-CMV.md), §15 e §16 |

> **Revisão 1 (2026-12-13) — grupos de insumo que contam no CMV, decidida pelo usuário:** pelo [acordo dos grupos CMV](../ACORDO-GRUPOS-CMV.md) (decisões 181 e 183, leves L4 e L5, Revisão 1), o §2.1 passa a valer só para os insumos cujo grupo do inventory conta no CMV: (1) fecha o ciclo a contagem que cobre os insumos CMV; (4) só o insumo CMV sem medição deixa o ciclo incompleto; (5) o inativo com saldo só é exigido se o grupo dele contar no CMV. O CMV de cada ciclo soma os insumos exigidos pelo fechamento do fim do ciclo. O insumo fora do CMV continua baixando do estoque, e mudar a opção não reabre ciclo fechado. Specs: [Inventory 50](../../../specs/inventory/completed/SPEC-50-GROUP-CMV-FLAG-INVENTORY.md), [Stock-Count 35](../../../specs/stock-count/completed/SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md) e [36](../../../specs/stock-count/completed/SPEC-36-CMV-CLOSING-CYCLES-STOCK-COUNT.md). O código segue o texto original até essas specs.

---

## 1. Contexto

A ADR-002 definiu o bruto baixado só pela contagem, o semi-preparado baixado pela etiqueta, e o CMV pela identidade `saldo inicial + compras − saldo final`. Faltava decidir como o CMV é apresentado quando as contagens não coincidem no tempo.

A análise de impacto e a sessão de validação de 2026-12-06 mostraram três problemas:

- **Período pedido não fecha.** Com contagens por item em datas diferentes, um relatório de 1 a 8 mostra o queijo como estimado, porque não há medição dele no dia 8. Janelas por item dão um total que soma intervalos diferentes. O rateio por dias mistura regras.
- **Parcial em item caro muda o corte.** O corte global ou por item deixava o CMV de um insumo fechado com o de outro aberto.
- **Pontos de baixa e perda ainda estavam soltos.** A perda do cozinheiro, a leitura da etiqueta, a conclusão da OP e a etiqueta não lida tinham regras que o código atual aplicava de forma diferente do acordo.

O código atual já tem o corte no primeiro envio (`stock_count/services/measurements.py:341`). O corte por execução (`complete_cuts`, `stock_count/database/repository.py:1345`) e as janelas com rateio (`stock_count/services/cmv.py:104` a `:110`) são o que sai.

## 2. Decisão

### 2.1. Ciclo de fechamento comum

1. **Fechamento.** Qualquer contagem completa de todos os insumos ativos fecha o ciclo, em qualquer dia (Q1A). A rotina de referência é a segunda-feira. O ciclo vai de um fechamento ao seguinte (decisões 142 e 144).
2. **Contagem parcial avulsa.** Itens caros podem ser contados no meio da semana, sem dia fixo. A parcial atualiza o estoque, não fecha ciclo, e é datada na data da contagem (decisões 143, D7).
3. **Corte no primeiro envio.** O corte é o primeiro envio da contagem de fechamento. A validação só confirma (decisão 144; revisa a 119 da ADR-002).
4. **Insumo sem medição no fechamento.** O ciclo fica incompleto e não aparece no relatório. A validação aponta o insumo como pendência, sem bloquear. Uma contagem tardia do insumo, datada no dia do fechamento, completa o ciclo (decisão 145).
5. **Insumo inativo.** Sai do fechamento só com saldo zero. Com saldo, continua exigido (decisão 150).

### 2.2. Relatório

6. **Só ciclos fechados.** O relatório mostra "CMV fechado" em R$, como soma dos itens de cada ciclo. Não há CMV estimado, cobertura, rateio por dia nem visão diária (decisão 146).
7. **Vendas fora.** A comparação com vendas e o CMV % ficam suspensos até o módulo de vendas voltar. O código de comparação fica guardado e escondido (decisão 147).
8. **Correção em ciclo já fechado.** Estorno em ciclo validado entra com a data de hoje quando já houve contagem validada depois da linha original. O ciclo fica marcado como "revisado em", com data e motivo (decisão 148). Ao ler o ciclo, o módulo compara o total de cada insumo com o valor gravado na validação e usa o marcador do livro já gravado na contagem (`ledger_marker_end`). Se um insumo do ciclo mudou, o ciclo é marcado como "revisado em" (Q2A). A comparação é por insumo, para que movimento de outro item não marque o ciclo. Lançamento retroativo só é aceito como entrada (decisão 149).

### 2.3. Revisões da ADR-002

9. **Decisões da ADR-002 revistas por esta ADR:**

| Decisão da ADR-002 | Revisão |
|--------------------|---------|
| §2.5, CMV até o corte | O corte é o primeiro envio, por ciclo de fechamento comum (144) |
| §2.10, "Exato, Rateado ou Estimado" | Só o selo "CMV fechado" (146). Não há rateio nem estimado |
| §4, "Livro sem data do fato" | Cada linha tem a data do lançamento. Linhas de contagem levam a data da contagem que as grava (143, D7) |
| §5, "Fechar o CMV na validação" | Descartada como alternativa e revista pela 144 |

### 2.4. Baixa pela etiqueta

10. **Leitura é baixa total.** Não tem quantidade, sobra nem devolução pela leitura (decisão 151). Revisa a exigência de quantidade no lote inteiro, que o código atual aplica em `inventory/services/label_uses.py:240`.
11. **Correção de leitura.** Quem corrige uma leitura feita por engano é o admin, por estorno da linha. Semi com lote não aceita ajuste manual (decisão 152).
12. **Pote inteiro.** A baixa só acontece quando o pote acaba. A contagem pesa o resto. Pesagem irregular é a que passa do saldo, com tolerância de 5% do saldo. Irregular sugere nova etiqueta, com opção de imprimir (decisão 153).
13. **Etiqueta não lida.** A validação espera a classificação do validador, provisoriamente (Q4C; revisa a 154, a ser migrada para a sugestão automática, Q4A). O validador classifica como perda por validade ou saída sem leitura. A baixa automática como `MISSING` (`stock_count/services/write_off.py:186` a `:195`) sai (decisão 154; revisa a 111). **Revisada pela Revisão 8 do acordo (2026-12-06, D4):** a classificação é "Descartada" (linha WASTE, com motivo da lista unificada e justificativa de 10 caracteres ou mais, sem PIN) ou "Saída sem leitura". A validade só sugere. Continua obrigatória antes de validar (Q4C).
14. **Etiqueta "usada" achada na contagem.** É pendência, e a correção é o estorno (decisão 155).
15. **Validade herdada da leitura.** É ignorada: o lote novo segue a validade da ficha. Risco aceito (decisão 156).

### 2.5. OP

16. **Conclusão com check.** A OP exige o check "etiqueta lida", que é declaração. A conclusão não depende da leitura em si (decisão 157). A leitura de etiqueta acontece só fora da OP (Q6A). Hoje `production/schemas/orders.py` (`CompletionRequest`) não tem esse campo.
17. **Cancelamento com perda.** Grava o bruto até o saldo que existe e avisa o restante (decisão 158).

### 2.6. Cozinheiro e PIN

18. **Telas.** O cozinheiro não vê Movimentações nem "Minhas movimentações". Vê o Estoque só com nome e unidade, sem saldo (decisão 159).
19. **Perda do cozinheiro.** Lançada pela linha do insumo, na tela de insumos no aparelho. Grava no livro como Perda, com causa, justificativa e confirmação. Exige PIN (decisões 159 e 160).
20. **Correção de perda.** Só o admin corrige ou cancela, por estorno (decisão 160).
21. **PIN.** O cozinheiro cria o próprio PIN, como hoje. Sem PIN, não lança nada no livro (decisão 161).
22. **Perda de semi.** Pela tela de lotes, na linha do lote. "Ler como perda" fica anotada como caminho futuro (decisão 162).
23. **Descarte de vencido.** Botão explícito em Lotes e Validade, com confirmação, justificativa e PIN (decisão 163).
24. **Todo lançamento do cozinheiro que grava no livro** fica no aparelho, com PIN. O app só consulta (decisão 159, herdada da 96 ajustada).

### 2.7. Movimentações e leitor

25. **Movimentações do admin** voltam à versão anterior, sem a aba de perda declarada. O ajuste manual é de admin e estoquista (decisão 164).
26. **Leitor.** Só QR, pela câmera do cozinheiro. Código digitado só para o admin. Código de barras entra depois, com configuração (decisão 165).

### 2.8. Processo

27. **Branch.** Retrabalho na `feat/count-and-label`, junção com a `develop` no fim (decisão 166).
28. **Teste.** `hypothesis` autorizada como dependência de teste, sem entrar no código de produção (decisão 167).

### 2.9. Decisões do planejamento superadas

| Decisão | Situação |
|---------|----------|
| Corte por insumo (D1) | Superada pelo fechamento comum (142 a 145) |
| Rateio do resíduo (D4) | Removida: não há resíduo sem data (§2.2 e §4 do planejamento) |
| CMV estimado e cobertura (D5 e decisão 2 do planejamento) | Superadas: não existe CMV estimado (146) |
| Corte na validação com congelamento (D6 original) | Revisada pela 144: corte no primeiro envio |
| Perda de semi pela etiqueta (porção inteira, §15.1 do planejamento) | Revista pela 162: perda pela tela de lotes |

## 3. Por que o ciclo fecha

> saldo inicial + compras − saldo final = CMV

Vale por construção: toda linha que não é compra nem saldo inicial entra no CMV. Dentro de cada ciclo, o total não depende das datas das linhas, só dos saldos das duas pontas e das compras.

**Limite de custo médio.** Com custo fixo, uma parcial no meio do ciclo muda só a data das linhas. Com custo médio, ela muda o valor: no caso da sessão de validação, o mesmo consumo de 14 kg dá **R$ 85,00 com a parcial** e **R$ 91,00 sem ela**. A conta bate nos dois casos (50 + 80 − 45 = 85; 50 + 80 − 39 = 91). A parcial muda o custo médio que o livro usa para a saída seguinte.

Não está decidido se essa diferença é aceita como efeito do custo médio ou se a valoração muda. **Proposta:** aceitar e explicar no relatório (C28 do acordo). Fica como questão aberta até a spec de fechamento de ciclo.

## 4. Alternativas consideradas

| Alternativa | Por que não |
|-------------|-------------|
| Corte por insumo (D1) | Parcial de item caro fecharia ciclo por insumo; o relatório volta a ter datas diferentes por item |
| Corte na validação com congelamento | Trava a cozinha entre envio e validação, e exige inversão de dependência entre módulos (`production` e `inventory` não conhecem o `stock_count`) |
| Janelas fechadas por item, com cobertura | O total soma intervalos que não são o mesmo |
| CMV estimado com aviso | Número não fechado no relatório. Descartado pelo usuário (146) |
| Rateio por vendas | Vendas estão fora. Sem resíduo sem data, não há o que ratear |
| Contagem tardia datada na data original | Fecha ciclo já validado sem o número mudar de data. Descartada: a contagem tardia usa a data do fechamento (145) |
| Estorno com a data original | Mexe em ciclo já validado sem marca. Descartada: estorno entra com a data de hoje e o ciclo fica "revisado em" (148) |
| Admin aprova ajuste do estoquista | Uma etapa a mais. Descartada: estoquista e admin ajustam (164) |
| Código digitado para o cozinheiro | Descartado: a câmera é a leitura do cozinheiro, e o código digitado fica com o admin (165) |
| Perda do cozinheiro sem PIN | Descartada: toda ação que grava no livro tem PIN (160) |
| Ler perda de semi pela etiqueta, já agora | Adiada: caminho futuro (162) |
| Snapshot de cálculo por medição | Proposta: um snapshot por fechamento de ciclo, com a consulta somando snapshots. Decidir na spec de fechamento |

## 5. Consequências

### 5.1. Positivas

- Um número por ciclo, sempre fechado. O relatório não mostra número que depende de estimativa.
- A parcial de item caro não trava a cozinha nem muda o corte.
- A perda do cozinheiro e a leitura da etiqueta deixam de ser regras separadas: cada uma tem uma tela e um PIN.
- Vendas saem do cálculo do CMV até o módulo voltar. O CMV não depende de dado que ainda não é confiável.

### 5.2. Negativas e limites

- **O relatório pode ficar vazio.** Sem fechamento comum na semana, nenhum ciclo aparece. A rotina de segunda-feira precisa ser seguida.
- **Contagem tardia.** Um insumo esquecido no fechamento só entra com a data do fechamento, o que pode exigir ajuste de contagem depois.
- **Custo médio com parcial.** O valor de um ciclo muda com a parcial, como no exemplo de §3. Aceito como proposta, não como decisão.
- **Validade ignorada.** O lote novo segue a validade da ficha. Se a validade real for menor, o risco fica na cozinha (156).
- **Etiqueta não lida sem bloqueio.** A validação passa com pendência. A responsabilidade fica com o validador.
- **Sem visão diária e sem CMV %.** Gerência que quer acompanhar dia a dia precisa esperar a rotina e o módulo de vendas.
- **`hypothesis` ainda não instalada.** Está autorizada, mas não está no `backend/pyproject.toml`.

### 5.3. Divergências com o código atual

Verificado em 2026-12-06 nos caminhos abaixo. Cada item vira mudança na spec correspondente.

| Código hoje | Onde | Decisão | Mudança |
|-------------|------|---------|---------|
| Corte por execução completa | `stock_count/database/repository.py:1345` (`complete_cuts`), usado em `stock_count/services/cmv.py:133` | 142, 144 | Corte por fechamento comum, com CMV por ciclo |
| Corte gravado no primeiro envio | `stock_count/services/measurements.py:341` | 144 | Mantido |
| Janelas por dia com limite de período | `stock_count/services/cmv.py:104` a `:110` (`CMV_PERIOD_MAX_DAYS`) | 146 | Janelas e rateio saem. Limite de 366 dias mantido |
| Leitura exige quantidade no lote inteiro | `inventory/services/label_uses.py:240` (`label_quantity_required`) | 151 | Leitura sem quantidade |
| Etiqueta não lida baixada como `MISSING` | `stock_count/services/write_off.py:186` a `:195` | 154 | Pendência classificada pelo validador |
| Conclusão da OP sem check de etiqueta | `production/schemas/orders.py` (`CompletionRequest`, `extra="forbid"`) | 157 | Campo de check "etiqueta lida" |
| Endpoint de compra recusa `production_use`, `waste` e `stock_adjustment` | `inventory/routers/movements.py:32` | 164 | Restrição do endpoint de compra mantida. Ajuste manual volta por rota própria, a verificar na spec |
| Leitor só QR | `frontend/src/shared/components/BaseQrScanner/qr-decoder.ts:33` (`formats: ['qr_code']`) | 165 | Mantido |
| Sem `hypothesis` | `backend/pyproject.toml` | 167 | Adicionar como dependência de teste |
| PIN no aparelho | `operational/services/pins.py` | 161 | Cozinheiro cria o próprio PIN. Confirmar na spec |

Não verificado no código: o cancelamento de OP com perda (158) e a rota de descarte de vencido (163).

## 6. Dependências

Nenhuma dependência nova entre módulos. `stock_count` continua lendo o `inventory` e o `production` só por `public.py`, e nenhum deles importa o `stock_count`. A regra de direção única (`inventory` não chama `operational`) vale para o PIN: a verificação fica no aparelho.

## 7. Como reverter

Antes de dados reais: não há migração nesta ADR. Reverter é voltar ao corte por execução e às janelas da ADR-002, pelos commits anteriores à `fc79f62` no `feat/count-and-label`. Depois de dados reais, só com migração nova, sem editar a anterior.

## 8. Questões decididas antes das specs (2026-12-06)

Aceitas as recomendações do usuário:

1. **Custo médio com parcial.** A diferença entre R$ 85,00 e R$ 91,00 é aceita como efeito do custo médio, e o relatório explica o motivo. A valoração não muda (ver §3).
2. **Limite de 366 dias** (`CMV_PERIOD_MAX_DAYS`) para o período pedido, como no código e na decisão 131. Corrige a versão anterior deste documento, que dizia 135 por erro (confirmado pelo usuário em 2026-12-06).
3. **Insumo ativo** é o que está ativo no cadastro. Um insumo desativado sai do fechamento só com saldo zero (decisão 150).
4. **Snapshot por fechamento** é a proposta de arquitetura. A spec de fechamento de ciclo decide os detalhes, com testes.

Respostas de 2026-12-06 às perguntas das specs: Q1A (qualquer contagem completa fecha o ciclo), Q2A (valores lidos do livro, com marcação "revisado em"), Q4C (provisória: validação espera a classificação), Q5A (devolução pela contagem só para etiqueta que saiu por contagem ou descarte), Q6A (leitura só fora da OP) e Q3 (limite de 366 dias). Q7 a Q10 seguem em aberto.

## 9. Atualizações aplicadas e pendentes

> Registro de 2026-12-06. O estado atual está no [SUMMARY](../SUMMARY.md).

**Aplicadas em 2026-12-06:**
- [Acordo da contagem e da etiqueta](../ACORDO-CONTAGEM-E-ETIQUETA.md): Revisão 7, com as decisões 142 a 167.
- [ADR-002](./ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md): status atualizado com a revisão desta ADR.
- [Planejamento do CMV](../archive/PLANEJAMENTO-CMV.md): §14 (rotina definida) e §15.1 (perda de semi revista pela 162).

**Aplicadas em 2026-12-06 (sessão das specs):**
- 15 specs escritas e, depois, concluídas (2026-12-06 e 2026-12-07): Inventory 37 a 42, Stock-Count 29 a 32, Production 22 e 23, Operational 12 e 13 e Transactions 21. Ordem, dependências e as perguntas Q1 a Q10 no [índice do `stock-count`](../../../specs/stock-count/README.md#série-dos-ciclos-de-fechamento-adr-003-concluída).
- §5.3 conferida no código: os caminhos valem, com duas correções. `stock_count/services/cmv.py:104` a `:110` é o fatiamento das vendas; as janelas e o rateio estão nas linhas 87 a 99 e 134 a 137, e a estimativa em 164 a 169. `CMV_PERIOD_MAX_DAYS` vale **366** no código (e na decisão 131), não 135 como diz o §8 (2): pergunta Q3 do índice. Também conferidos: o cancelamento da OP com perda só declara, sem gravar no livro (`production/services/closing.py`, `declare_losses`), e o descarte existe no app e no aparelho, sem justificativa (`inventory/services/lots.py:546`; `operational/routers/protected.py`, `_NoFields`).

**Aplicadas em 2026-12-06 (Revisão 8 do acordo, decisões D1 a D8 do usuário na rodada 5 do design):**
- Etiqueta não lida vira "etiqueta não encontrada" no texto; a classificação é "Descartada" (WASTE, justificativa, sem PIN) ou "Saída sem leitura" (§2.4 item 13).
- Só a diferença positiva vira pendência, com "Entrada na sobra" (custo médio) ou "Manter o estoque atual" (sem motivo gravado). A diferença negativa não vira pendência.
- Estorno da leitura: modal com senha; o lançamento e a conferência da senha saem na validação.
- Coluna Causa sai da Conferência e do Resultado (revisa a R14 do Figma).

**Riscos aceitos pelo usuário:**
- "Manter o estoque atual" sem evento próprio no histórico (sem `SURPLUS_KEPT`; migração só se pedido).
- Estorno registrado no modal se perde se a página recarregar antes de validar.

**Pendentes:**
- Revisão do `AGENT.md` §1 e de `rules/backend-architecture.md` §4, se a ADR for aceita, conforme a regra da ADR-002 §9.
- Respostas às perguntas Q1 a Q10 do índice e aprovação das specs.
- Rodada de design para as seis specs de frontend.
- **Aprovada em 2026-12-06 (decisão 172, Revisão 9 do acordo):** mudança de contrato da API em `ValidateRequest` (`discards`, `read_reversals` e `password`) e `closes_cycle` em `ExecutionListOut`.
- Revisão das specs afetadas pela Revisão 8: lista em [Stock-Count, "Revisões pendentes após a Revisão 8"](../../../specs/stock-count/README.md#revisões-pendentes-após-a-revisão-8-2026-12-06). Nenhuma spec foi alterada.
- Registro do Figma (`LINKS-CONTAGEM-E-ETIQUETA.md`, R14 e §4 "Rodada 5"): alterado pela sessão de design, em commit local ainda não enviado (`a814a0b`). Não editar esse arquivo sem alinhar com ela.
