# Baixa de estoque por contagem — análise consolidada

> **Arquivado em 2026-12-10.** Análise que originou a ADR-002. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../../SUMMARY.md); decisões: [ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md](../../adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md).

> **Em análise (27/11/2026, atualizada em 30/11/2026 com as decisões das nove rodadas de debate).** Não é acordo nem spec: nada foi decidido em ADR e nenhum código foi alterado. Registra a solução fechada em conversa com o usuário, com a branch da Contagem como base, para servir de ponto de partida do ADR e do acordo. O que vale como decisão do módulo continua sendo o [acordo da Contagem](../../ACORDO.md).

> **Nota (30/11/2026):** a conferência contra o código achou quatro falhas neste plano, e o usuário escolheu uma alternativa que mantém a OP e evolui a separação. O plano abaixo fica como registro e como possível evolução: ver a [ADR-001](../adr/ADR-001-CONTAGEM-COMO-DONA-DA-BAIXA.md) e o [acordo da baixa](../ACORDO-BAIXA.md). Essa alternativa foi **substituída** no mesmo dia pela [ADR-002](../../adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md).

## 1. Resumo

O cliente não quer que as vendas sejam a origem da baixa do estoque, por serem uma área fora do foco do sistema. A solução fechada na análise:

- a **Contagem** passa a baixar o consumo direto do insumo bruto, em "Validar e baixar";
- a **OP** continua baixando só a virada do bruto, sem reserva e sem bloqueio;
- o **semi-preparado** sai todo por leitura de QR, em uma sacola confirmada com PIN;
- as **vendas** viram só análise e não gravam no livro-razão;
- uma **tela de análise** compara o consumo da contagem com o esperado pelas vendas.

**Veredito: viável, sem bloqueio de arquitetura.** É uma série do porte de um módulo (estimativa de 12 a 16 specs, do autor da análise e não medida), entregue de uma vez porque o projeto ainda não está em produção. Cada peça tem precedente no código atual. O custo está no volume de frontend e na revisão de decisões já tomadas, não em uma técnica nova.

| | |
|---|---|
| **O que o cliente pediu** | Deixar de depender de vendas para o estoque ser baixado |
| **O que a solução faz** | Cada consumo passa a ter um único dono: a OP baixa a virada do bruto, a sacola baixa o semi-preparado e a contagem baixa o consumo direto do bruto |
| **O que ela não entrega** | Rastreio do bruto por pessoa. O bruto é rastreado por janela de tempo, e o semi-preparado por lote e porção |

**Situação de partida.** Hoje só a venda baixa o prato final, e o bruto de uso direto só sai do livro quando um relatório de vendas é lançado. A OP já baixa a quantidade reservada ao concluir, e a Contagem apenas observa e informa a divergência (decisão 1 do acordo da Contagem). A solução reverte essa última premissa.

## 2. A solução

Três origens gravam no livro-razão, e cada uma tem um significado próprio. As vendas não gravam: entram só na análise do resíduo.

```mermaid
flowchart LR
  S[Sacola por QR] --> L[(Livro-razão)]
  O[Conclusão da OP] --> L
  C[Validar e baixar] --> L
  L --> CMV[CMV]
  L --> A[Análise de consumo]
  V[Vendas importadas] -.->|só análise| A
```

| Origem | Grava? | O que faz |
|---|---|---|
| Sacola por QR | Sim | O cozinheiro lê os QR do semi-preparado, escolhe o destino e confirma a sacola com um PIN |
| Conclusão da OP | Sim | Baixa a virada do bruto, com a quantidade teórica dos itens da OP e limitada ao saldo |
| Validar e baixar | Sim | A Contagem grava a diferença do bruto, que é o consumo direto |
| Perda declarada | Sim | O cozinheiro declara perda de bruto, com PIN e causa |
| Vendas | **Não** | Calculam o consumo esperado dos pratos, só para análise |

### 2.1. O que cada linha do livro significa

| Linha | Quem grava | Significado | Entra no CMV |
|---|---|---|---|
| Baixa da OP | Conclusão da OP, com PIN | Bruto transformado em semi-preparado. Limitada ao saldo, com a falta registrada na OP | Não |
| Saída do semi, destino **uso** | Sacola | O semi saiu para o serviço | Sim |
| Saída do semi, destino **perda** | Sacola | Desperdício do semi, com causa | Sim, rotulada |
| Saída do semi, destino **produção** | Sacola | O semi entrou em outra OP, ligado ao código dela | Não |
| Linha da contagem | "Validar e baixar" | Consumo direto do bruto: pratos finais, perdas não declaradas e desvio | Sim |
| Perda do bruto | Cozinheiro (PIN) ou Movimentações (admin e estoquista) | Perda explícita, com causa | Sim, rotulada |

### 2.2. CMV

> **CMV** = saídas do semi (uso + perda) + consumo direto do bruto na contagem + perdas do bruto

A virada da OP e a entrada do semi em outra OP ficam de fora: são transformação, e o custo já está no lote novo. A perda do semi e a do bruto entram no CMV, rotuladas à parte, para o painel mostrar o CMV com e sem desperdício. Como cada linha tem um significado único, o CMV é uma soma por tipo de linha, sem fórmula de correção.

## 3. Decisões finais

Tudo o que o usuário confirmou durante a análise. Valores marcados como "provisório" são constantes fixas, para calibrar com uso real e validar com o cliente.

### 3.1. Baixa e custo

| Tema | Decisão |
|---|---|
| Vendas | Só análise. Não gravam no livro-razão. Sem OP de prato final |
| OP | Continua baixando o bruto ao concluir, só a virada, com a quantidade teórica dos itens da OP. **Sem reserva e sem bloqueio:** baixa o que o saldo cobre e registra a falta na própria OP |
| Contagem | Baixa o consumo direto do bruto em "Validar e baixar", gravando as linhas numa transação. É a única dona dessa baixa |
| Base da contagem | O saldo inicial do insumo vale como base da primeira contagem. Sem contagem de implantação, porque o projeto não está em produção |
| Entrega | Série única. O `sales` analítico e a contagem gravando entram na mesma entrega, para a baixa não ficar em dobro nem deixar de existir |

### 3.2. Semi-preparado e cozinha

| Tema | Decisão |
|---|---|
| Separação | Sai como fluxo da OP. O semi-preparado sai todo por QR. A reutilização das regras de separação para o estado pendente da sacola fica para o ADR avaliar |
| Sacola | Leituras ficam pendentes e um PIN confirma a sacola inteira. Destinos: uso, perda (com causa) ou produção (com o código da OP). Aceita insumo sem lote por quantidade. Quem abre escolhe o nome, e o PIN confirmado é o desse mesmo nome |
| Sacola no servidor | Salva com autor, aparelho e hora. As porções lidas ficam marcadas "em sacola". Depois de **12 horas** (provisório) a sacola é considerada vencida, **na leitura**, sem agendador, e aparece numa lista de pendências do admin, que baixa como uso, baixa como perda ou devolve |
| Estorno | O cozinheiro estorna as próprias baixas, na aba de movimentações do modo operacional ou da conta pessoal |
| Cozinheiro | Não vê estoque, no app nem no aparelho. A busca de insumos para ele devolve só nome e unidade |
| Perda do bruto | O cozinheiro declara com PIN, escolhendo insumo, quantidade e causa (lista fechada que a produção já usa). A linha de perda sai no nome dele. Se a quantidade passar do saldo do livro, a resposta é neutra, sem revelar o número |
| Rendimento da OP | O selo vale nos dois sentidos: "Rendimento baixo" (já existe) e "Rendimento alto: conferir insumos usados", ambos no limite de 20% (provisório) |

### 3.3. Contagem

| Tema | Decisão |
|---|---|
| Sobra | Físico acima do livro, acima da tolerância, é pendência obrigatória na validação (§4.3) |
| Tolerância da sobra | Percentual único por empresa, fixo em constante. **1% do saldo do livro, com piso de 5 g ou ml** (a tolerância é o maior dos dois), zero para insumos em unidade. Provisório. Gravada em cada contagem. A configuração entra depois, no módulo de Configurações |
| Atestado de compras | Em toda validação, uma caixa obrigatória "Todas as compras da janela estão lançadas", gravada na trilha com quem e quando |
| Falta de OP | Pendência obrigatória na validação: **baixar a falta** (o sistema grava a baixa da OP até o saldo, depois das compras resolvidas) ou **descartar com justificativa** |
| OP em andamento | Aviso na conferência, sem bloquear, com a orientação de contar no fechamento |
| Última contagem | Em cada insumo e nos cartões da Visão Geral, "contado há X dias", com cor por idade (provisório: normal até 7 dias, âmbar até 14, vermelho depois). A data fica numa coluna do insumo (`last_counted_at`). Substitui o aviso de vendas atrasadas |
| Resolução em lote | Fora da série. Item a item, com o atalho "próxima pendência" |

### 3.4. Análise com vendas

| Tema | Decisão |
|---|---|
| Classes de insumo | Pela ficha: **só em sub-receita** (julgado sem vendas, resíduo esperado perto de zero), **uso direto em prato final** e **revenda** (as duas dependem de vendas) |
| Leitura das vendas | O `sales` passa a expor, por contrato de leitura, o consumo esperado por insumo numa janela e os dias cobertos. A Contagem calcula **na leitura**, sem gravar |
| Janela com dia sem vendas | A comparação com vendas não é mostrada; o item aparece como "sem vendas de [dia]". A classe só em sub-receita não é afetada |
| Alinhamento com o dia | Premissa fixa: uma contagem medida no dia D é o fim do dia D, mostrada no painel. O campo de ponto de corte (abertura ou fechamento) fica como melhoria |
| Faixas de variação | Verde até 5%, âmbar até 15%, vermelho acima (provisório) |
| Telas | Coluna "variação contra o esperado" e linha de resumo na conferência e no resultado, mais a tela própria de análise (§5) |

## 4. Fluxos

### 4.1. Cozinheiro: sacola de semi-preparado

1. Escolhe o nome no aparelho compartilhado (ou usa a conta pessoal).
2. Lê os QR das porções, ou informa a quantidade de um insumo sem lote. A sacola fica salva no servidor, as porções ficam marcadas "em sacola" e nada é gravado no livro.
3. Escolhe o destino: uso, perda (com causa) ou produção (com a OP).
4. Confirma com o PIN. As linhas são gravadas na hora, no nome de quem confirmou.
5. Se errou, estorna a própria baixa na aba de movimentações.

Se a sacola não for confirmada em 12 horas, vira pendência do admin. Se duas sacolas tiverem a mesma porção, a segunda confirmação recusa a porção já baixada. Uma leitura não confirmada não grava, e a porção volta a ficar guardada quando a sacola é devolvida. Isso reverte as decisões 42 e 46 do módulo `operational`, que tinham descartado a lista pendente.

Limite: o QR só vale se for lido. O que sai sem leitura não deixa rastro; a saída é a contagem do semi-preparado por QR (§8, melhorias).

### 4.2. Cozinheiro: perda de bruto

1. Escolhe o nome, busca o insumo (só nome e unidade) e informa a quantidade.
2. Escolhe a causa na lista fechada.
3. Confirma com o PIN. Grava uma linha de perda no nome dele.

A perda aparece na aba de movimentações, onde ele pode estornar a própria dentro da janela.

### 4.3. OP: abrir e concluir sem bloqueio

1. Abrir a OP lista os insumos necessários e recomenda lotes do semi-preparado (a regra já existe em `suggest_lots_to_separate`). Nada é reservado.
2. Os semi-preparados usados saem pela sacola, com destino produção e o código da OP.
3. Concluir exige o PIN do responsável. Baixa o bruto pela quantidade teórica, até o limite do saldo, e registra a falta que sobrar na própria OP.
4. O lote novo do semi-preparado nasce com o custo teórico (quantidade dos itens × custo médio), como no cálculo atual.
5. O rendimento real é comparado com o previsto, e os dois extremos (abaixo e acima de 20%) ganham selo.

A perda da OP (cancelar com perda) continua como hoje, com PIN, categoria e justificativa.

### 4.4. Contagem: validar e baixar

Depois do envio, o admin vê as pendências do item. Enquanto houver pendência obrigatória sem resolução, o servidor recusa a validação, como já faz com os itens movimentados durante a contagem (`MOVED_ITEMS_NOT_ACKNOWLEDGED`). A tela mostra o painel de pendências e mantém "Validar e baixar" desabilitado.

| Pendência | Quando aparece | Como se resolve |
|---|---|---|
| Movimentado durante a contagem | O marcador do livro mudou entre o início e a validação (já existe) | Aceitar ou pedir recontagem |
| Sobra | Físico acima do livro, acima da tolerância. O "livro efetivo" é o saldo menos as faltas de OP pendentes | Lançar a compra (o sistema exige a Entrada no livro depois do início da contagem), recontar, excluir o item com justificativa, ou aceitar como sobra sem explicação, com justificativa e marcação nos relatórios |
| Falta de OP | A conclusão de uma OP baixou menos que o teórico por falta de saldo | Baixar a falta (depois das compras resolvidas) ou descartar com justificativa |
| Atestado de compras | Em toda validação | Marcar a caixa "Todas as compras da janela estão lançadas" |
| OP em andamento (aviso) | Há OP pendente usando o insumo | Informativo, não bloqueia |

- **Compra não lançada** deixa de ser rótulo livre: só vale se a Entrada existe no livro, com autor.
- **Erro de contagem** só se resolve por recontagem, nunca por aceite.
- Sobra dentro da tolerância grava normalmente, com a etiqueta "dentro da tolerância".
- Físico abaixo do livro é consumo normal e grava sem pendência.
- A ordem é: resolver as pendências, baixar as faltas de OP e gravar as linhas da contagem, tudo numa transação.

**Por que a sobra é obrigatória.** O consumo observado é "contagem anterior + entradas lançadas − contagem atual". Uma compra não lançada some da conta: o físico fica acima do livro, o consumo é subestimado, o custo médio nunca recebe o preço real e uma compra esquecida pode compensar um desvio. Físico acima do livro é detectável com certeza (consumo não é negativo), então esse é o ponto de controle. Uma compra menor que o consumo da janela não gera sobra e não tem sinal por item; para ela vale o atestado, que dá responsabilidade ao admin.

## 5. Tela de análise de consumo

Tela só de leitura, **só para o admin** (mostra valores), para investigar o consumo de um período. Complementa a coluna de variação da conferência: a conferência decide se valida uma contagem, a análise explica o que aconteceu num período.

| | Conferência e resultado | Análise de consumo |
|---|---|---|
| Para quê | Decidir se valida **esta** contagem | Entender o consumo de um período |
| Dados | Uma contagem | Uma janela entre contagens |
| Muda depois? | Imutável | Recalculada na leitura (vendas atrasadas entram) |
| Quem vê | Admin e estoquista (sem valores para o estoquista) | Só admin |

Conteúdo da primeira versão:

1. **Cabeçalho:** a janela escolhida, a cobertura de vendas ("6 de 7 dias lançados") e a premissa de fechamento.
2. **Consumo explicado:** percentual por classe de insumo (só em sub-receita, uso direto e revenda).
3. **Tabela por insumo:** classe, consumo direto da contagem, esperado pelas vendas, variação com a faixa de cor, perda declarada, e "sem vendas de [dia]" quando falta cobertura.
4. **Maiores resíduos sem explicação**, ordenados por valor em reais.
5. **Perda declarada por pessoa** no período, com o total e a parcela do todo, para a gerência notar quem perde bem mais que os colegas.
6. **Semi-preparado:** saídas por QR (uso, perda, produção) contra o esperado das vendas.
7. **Atalhos** para a contagem de origem e para as Movimentações filtradas.

O painel chama a diferença de "consumo explicado pelas vendas" e trata o resto como pista a investigar, nunca como furto confirmado. A tendência entre várias contagens fica como melhoria.

## 6. Impacto por módulo

Os números vêm de busca no código em 27/11/2026 (arquivos que citam reserva, separação e baixa por venda). São indicadores de tamanho, não de esforço.

| Módulo | Sai | Muda ou entra |
|---|---|---|
| `inventory` | Reserva que bloqueia e o cálculo de saldo livre, baixa por venda. A reserva aparece em 12 arquivos do módulo e a separação em quase 30 do backend | Tipos de linha e origem `stock_count` (migração nova); baixa por QR com destino; sacola no servidor (possivelmente reaproveitando as regras de separação); `last_counted_at` no insumo; contrato que grava a validação da contagem numa transação; estorno das próprias baixas; leituras de lote e cartões ajustadas |
| `production` | Reserva e bloqueio na abertura, erro de separado insuficiente | Abertura lista insumos e lotes recomendados; conclusão limita ao saldo e registra a falta; selo de rendimento alto; contrato de leitura (faltas pendentes, OPs abertas por insumo) e baixa da falta, usados pela Contagem |
| `stock_count` | A decisão 1 do acordo (a Contagem nunca grava no livro) | "Validar e baixar", pendências (sobra, falta de OP, atestado), tolerância fixa, leitura de `sales` e `production`, análise de consumo |
| `sales` | Baixa no livro, divergências e estorno com senha (9 arquivos) | Fica importação, pareamento e conferência como cálculo de consumo esperado. Entra o contrato de leitura (consumo esperado e dias cobertos), hoje inexistente (o `public.py` está vazio) |
| `operational` | Separação e devolução declaradas | Sacola (abrir com nome, confirmar com PIN, vencimento), perda do bruto como ação protegida, movimentações do cozinheiro, estorno próprio, leituras sem saldo |
| Frontend | Páginas e modais de Separação, "Falta separar", reservas do detalhe do insumo (mais de 50 arquivos) e o Estoque do cozinheiro | Tela da sacola, lista de sacolas vencidas, perda do bruto, aba de movimentações, painel de pendências, "contado há X dias", coluna de variação, tela de análise e atalho de Entrada no painel de Movimentações |
| Banco e docs | Nada a preservar: sem dados reais | Migração nova (as já aplicadas não se editam), seed de demonstração refeito, ADR e acordo antes das specs |

Dependências novas, todas de mão única e sem ciclo: `stock_count` → `sales` e `stock_count` → `production`, ambas por `public.py`.

## 7. Viabilidade

**O que já existe e sustenta a solução**

- Estorno com devolução de lote (`lots.plan_reversal`).
- Baixa limitada ao saldo com a falta registrada (`sales_ledger._plan`).
- Pendência com aceite explícito (itens movimentados durante a contagem).
- PIN, cozinheiro declarado e rastro de aparelho no livro-razão.
- Lotes, porções e etiquetas por QR, e o atalho de Movimentações preenchida.
- Cálculo de datas na leitura, sem agendador (agenda das rotinas).

**O que é novo**

- Validação da contagem gravando várias linhas numa transação.
- Sacola com estado pendente, no servidor.
- Contratos de leitura do `sales` e do `production` para a Contagem.
- Tela de análise.
- Reversão de decisões existentes (tabela abaixo).

**Decisões já fechadas que esta solução reverte**

| Onde | Decisão | O que acontece |
|---|---|---|
| Contagem, decisão 1 | A Contagem nunca escreve no livro-razão | Passa a escrever, em "Validar e baixar" |
| Contagem, decisões 3 e 14 | "Ajustar estoque" abre o painel de Movimentações, item a item | O ajuste vira baixa automática; o painel fica para a Entrada da compra |
| Contagem, decisão 29 | Acuracidade sem tolerância | Acuracidade passa a medir o resíduo contra as vendas, com faixas de variação |
| Contagem, §7.2 | Tolerâncias configuráveis adiadas | Tolerância fixa em constante, configuração depois |
| Operacional, decisões 42 e 46 | Separação sem lista pendente | A separação sai, e a sacola tem lista pendente |
| Operacional, decisão 12 | Sem sessão de funcionário | Mantida: cada confirmação de sacola e de perda pede o PIN |
| Vendas, ADR-001 | Baixa por documento de origem | O documento deixa de baixar e fica só analítico |

## 8. Riscos e limites

Estes pontos não se eliminam com código. Convém dizê-los ao cliente como premissas do modelo.

| Risco | Efeito | Tratamento |
|---|---|---|
| Compras não lançadas | O consumo é subestimado, e uma compra esquecida pode compensar um desvio | Sobra obrigatória exigindo a Entrada no livro, mais o atestado de compras na validação. Compra menor que o consumo não tem sinal por item, e o atestado responsabiliza o admin |
| Bruto de prato final sem vendas | O resíduo fica sem esperado e a acuracidade perde o sentido | Classes de insumo (só em sub-receita é julgado sem vendas), "% do consumo explicado" e sem comparação quando falta dia de vendas |
| Uso acima do teórico na OP | O excesso aparece como consumo | Selo de rendimento alto (+20%). Na classe só em sub-receita o excesso aparece direto no resíduo |
| Falta na conclusão da OP | O trecho não baixado reaparece na contagem e o CMV conta esse trecho duas vezes | Pendência obrigatória "Falta de OP" (baixar ou descartar com justificativa) |
| OP em andamento na hora da contagem | O bruto retirado aparece como consumo e a OP baixa de novo ao concluir | Aviso na conferência e orientação de contar no fechamento |
| Saldo do bruto defasado entre contagens | Alertas de mínimo e valor do estoque otimistas | "Contado há X dias" com cor por idade. Saldo estimado fica como melhoria |
| Sacola não confirmada | Item retirado sem baixa, mesma porção em duas sacolas, dono ausente | Sacola no servidor, porção marcada, vencimento em 12 h e lista de pendências do admin |
| Retirada sem ler o QR | Item sai sem baixa e sem rastro | Limite do modelo. Saída: contagem do semi-preparado por QR (melhoria) |
| Entre contagens, alerta de mínimo do bruto | Pouco confiável até existir o saldo estimado | Colocar insumos críticos em rotina de contagem frequente |

A importação de compras por nota fiscal (XML) seria a solução de raiz para as compras, e está fora do escopo desta série.

## 9. Desperdício e furto

As duas perguntas críticas da proposta. O semi-preparado é rastreado de ponta a ponta. O bruto, por janela.

**Desperdício**

- **Semi-preparado:** destino perda na sacola, com causa e PIN. Descarte de lote e perda de vencidos já existem.
- **Bruto:** o cozinheiro declara a perda com PIN e causa, e admin e estoquista continuam podendo lançar pelas Movimentações. A perda por pessoa aparece na tela de análise, para a perda declarada não encobrir desvio.

**Furto e autoria**

- **Semi-preparado:** rastro estrito por lote, porção, OP de origem e quem confirmou a sacola.
- **Bruto:** o resíduo localiza uma janela, não uma pessoa. Contagem na troca de turno, cega e validada por outra pessoa, reduz a janela.
- Nenhum modelo sem registro de cada retirada atribui o bruto a uma pessoa.

**Como ler o resíduo.** A diferença do bruto na contagem é o que saiu para pratos finais, mais perdas não declaradas, desvio, ruído de medição e compra não lançada.

## 10. Ordem da série

Uma branch, um commit por spec concluída e um PR no fim. A ordem é real: cada bloco depende do anterior.

1. **ADR e acordo:** Contagem como dona da baixa, vendas analíticas, CMV e autoria.
2. **`inventory`:** tipos de linha, origem da contagem, baixa por QR com destino, `last_counted_at` e contrato da validação.
3. **`sales` analítico e contagem gravando**, na mesma entrega: contrato de leitura do `sales`, contrato de leitura do `production`, "Validar e baixar", pendências, atestado, tolerância e "contado há X dias". O `sales` para de gravar quando a contagem passa a gravar.
4. **Sacola e fim da separação:** backend, `operational` e frontend, com a sacola no servidor, o vencimento e a lista de pendências do admin, e o ajuste do semi-preparado na OP.
5. **Cozinheiro sem estoque:** aba de movimentações próprias, estorno das próprias baixas e perda do bruto declarada.
6. **OP sem reserva nem bloqueio:** baixa limitada ao saldo, falta registrada na OP e selo de rendimento alto.
7. **Tela de análise de consumo** e coluna de variação na conferência.
8. **Seed de demonstração e docs:** seed refeito para o novo modelo e documentação dos módulos.

## 11. Melhorias registradas (fora da série)

| Melhoria | Observação |
|---|---|
| Ponto de corte da contagem (abertura ou fechamento) | Hoje vale a premissa fixa de fechamento |
| Tendência entre várias contagens na tela de análise | A primeira versão compara uma janela |
| Saldo estimado e "contar agora" | Depende de histórico real de contagens |
| Contagem do semi-preparado por QR | Já adiada no acordo da Contagem (§7.2); transforma a leitura ausente em porção faltando |
| Resolução em lote | "Recontar selecionados" e "Baixar a falta" em lote seriam o primeiro passo. Nunca para aceitar sem explicação |
| Tolerância e faixas configuráveis | No módulo de Configurações |
| Aprovação de perda acima de um valor | Controle extra sobre a perda declarada |
| Importação de compras por nota fiscal | Solução de raiz para as compras não lançadas |

## 12. Em aberto

| Ponto | Situação |
|---|---|
| Valores provisórios | Confirmar com o cliente: tolerância (1% com piso de 5 g/ml), faixas de 5% e 15%, selo de rendimento a 20%, vencimento da sacola em 12 h e faixas de 7 e 14 dias do "contado há X dias" |
| Reuso da separação | O ADR avalia se o estado pendente da sacola reaproveita a tabela e as regras de separação ou nasce separado |
| Forma dos contratos de leitura | Assinaturas de `sales` e `production` ficam para as specs |
| Cobertura sem vendas | Se o cliente nunca importar vendas, só a classe "só em sub-receita" é julgada, e o painel informa o que ficou sem explicação |

## 13. Origem

Análise de 27/11/2026, com base na leitura dos resumos e do código de `inventory`, `production`, `operational`, `sales` e `stock_count`, e do acordo da Contagem; fechada em nove rodadas de debate em 30/11/2026. A versão em página está publicada como artefato privado "Baixa de estoque por contagem".
