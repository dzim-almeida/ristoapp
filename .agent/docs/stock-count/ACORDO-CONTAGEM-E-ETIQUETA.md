# Acordo — baixa pela contagem e pela etiqueta

_Última atualização: 2026-12-02 · Status: **fechado** (modelo, recomendações e Revisões 1 e 2 aprovados pelo usuário em 2026-11-30; Revisões 3 a 5 em 2026-12-01; Revisão 6 em 2026-12-02; Revisão 7 em 2026-12-06). Não implementado_

Tira das vendas e da OP a baixa do estoque. Premissas e alternativas: [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md). Substitui o acordo da baixa (decisões 38 a 80).

**Numeração:** começa na **81**. **Origem:** `[U]` dita ou confirmada pelo usuário em 2026-11-30; `[R]` recomendação apresentada e coberta pelo "Sim, preparar"; `[P]` proposta deste texto, aceita em bloco pelo usuário. Valor **provisório** é constante fixa, a calibrar com o cliente.

> **Revisão 1 (2026-11-30) — três falhas apontadas pelo usuário, correções aprovadas por ele:** o instante em que o CMV fecha (119), a quantidade no lote inteiro (120) e o Ajuste do semi, que sai (86 e 103; 121). Revistas no texto: 82, 85, 94, 98, 99, 110 a 113, 115 e 117. Casos C14 a C17 na §3.2.
>
> **Revisão 2 (2026-11-30) — modo operacional e o que o cozinheiro vê, aprovada pelo usuário:** devolução pela etiqueta, movimentações dos cozinheiros e fim das quantidades para eles (122 a 128). Revistas no texto: 83, 92, 97, 98, 111, 112, 116 e 120. Casos C18 a C23 na §3.2.
>
> **Revisão 3 (2026-12-01) — etiquetas no estorno da contagem, aprovada pelo usuário:** decisão 129, e o limite da compra lançada depois da validação (§7). Casos C24 a C26 na §3.2.
>
> **Revisão 4 (2026-12-01) — CMV por período e data do fato, aprovada pelo usuário:** decisões 130 a 135. Revistas no texto: 104, 115, 117 e 119. Casos C27 a C31 na §3.2.
>
> **Revisão 5 (2026-12-01) — lacunas achadas no levantamento das telas, aprovada pelo usuário:** decisões 136 a 141 e o fato F36. A lista de telas está no [planejamento](COMO-FUNCIONA.md) §10.1.
>
> **Revisão 6 (2026-12-02) — decisões das rodadas 1 e 2 do design, confirmadas pelo usuário à sessão do backend:** (1) **No aparelho, o PIN é a etapa final** (revê a 96; ajusta 94, 97, 123 e 127 no aparelho): leituras, devoluções e sobras formam uma lista, gravada junta com um nome e um PIN, **tudo ou nada** (uma etiqueta recusada não deixa gravar nada, e a resposta diz qual); fechar ou 60 s sem uso descarta a lista. No app nada muda. (2) **Leitura única na contagem** (completa a 110): as etiquetas são lidas na contagem inteira, sem escolher o insumo; cada uma entra no insumo dela e o deixa contado; insumo fora da contagem é recusado. Sem etiquetas, "Não há etiquetas" conclui o insumo. (3) Conferência e Resultado **mantêm** acuracidade, faltas, sobras, líquido, causa e alertas, e somam "sem leitura" e "sem diferença". (4) **Cancelar OP com perda usa as cinco causas da 105** (revê a 92). Registro completo: R1 a R20 no arquivo `figma/LINKS-CONTAGEM-E-ETIQUETA.md` da sessão de design.

> **Revisão 7 (2026-12-06) — CMV por ciclos de fechamento comum, correções de baixa e perda, aprovada pelo usuário:** decisões 142 a 167, detalhadas em [ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md). Revistas no texto: 106, 111, 119, 120, 122 e 130. A perda de semi pela etiqueta da §15.1 do planejamento do CMV fica revista pela 162.

> **Revisão 8 (2026-12-06) — conferência, validação e estorno da leitura, decisões do usuário na rodada 5 do design:** D1 a D8, na [seção própria](#revisão-8--conferência-validação-e-estorno-da-leitura-2026-12-06). Revistas no texto: 154 (D4) e a "perda por validade". Também revisa a R3 e a R14 do registro do Figma (D3 e D7).

> **Revisão 9 (2026-12-06) — fechamento das pendências da Revisão 8, decisões do usuário em grupos de 3:** decisões 168 a 178, na [seção própria](#revisão-9--fechamento-das-pendências-da-revisão-8-2026-12-06). Nenhuma spec foi alterada nesta revisão; as mudanças de texto ficam para a implementação.
>
> **Revisão 10 (2026-12-06) — aprovações do usuário:** Revisão 9 aprovada integralmente (inclusive a 172), rodada 5 do design aprovada, rótulo "Estoque atual" aprovado (pendente de execução no Figma) e divergência da decisão 149 resolvida (Inventory 37, Revisão 2). Seção própria: [Revisão 10](#revisão-10--aprovações-de-2026-12-06).

> **Revisão 11 (2026-12-13) — grupos de insumo que contam no CMV, decisões do usuário:** o [acordo dos grupos CMV](./ACORDO-GRUPOS-CMV.md) (decisões 179 a 183, leves L1 a L5, Revisão 1) dá a cada grupo de insumo do inventory a opção "conta no CMV" e revê a **115** e a **136** (a contagem completa, e a rotina "Todos os insumos", passam a ser os insumos dos grupos que contam no CMV), a **142** (fecha o ciclo a contagem que cobre os insumos CMV), a **145** (só o insumo CMV sem medição deixa o ciclo incompleto) e a **150** (o inativo com saldo só é exigido se o grupo dele contar no CMV). Os grupos começam marcados: nada muda até o admin desmarcar um grupo. Specs: [Inventory 50](../../specs/inventory/completed/SPEC-50-GROUP-CMV-FLAG-INVENTORY.md), [Stock-Count 35](../../specs/stock-count/completed/SPEC-35-CMV-COMPLETE-COUNT-STOCK-COUNT.md) e [36](../../specs/stock-count/completed/SPEC-36-CMV-CLOSING-CYCLES-STOCK-COUNT.md). O código segue o texto original até essas specs.

---

## 1. Contexto

### 1.1. Como a cozinha trabalha hoje (dito pelo usuário)

| Tema | Rotina |
|------|--------|
| Bruto | Baixado só pela contagem, semanal |
| Semi-preparado | Suflex: baixa imediata na leitura, etiqueta inteira, pessoa identificada, sem separar uso de perda |
| Produção | Toda produção gera etiqueta |
| Etiqueta esquecida | Não se sabe o que fazem. A leitura semanal de todas as etiquetas está confirmada (P18) |

### 1.2. Fatos do sistema

| # | Fato | Fonte |
|---|------|-------|
| F24 | A OP baixa `required_base`, a quantidade da ficha copiada na abertura, por meio da reserva | `production/services/opening.py`, `inventory/services/production_ledger.py` |
| F25 | A etiqueta (`StockLotPortion`) tem quantidade e situação, sem saldo próprio. O saldo é do lote, e a etiqueta de lote inteiro vale tudo o que está no pote | `inventory/database/model.py`, `separations.py` |
| F26 | Baixar de um lote específico já tem precedente (linha + alocação no lote) | `register_expired_loss`, `discard_lot` |
| F27 | O custo médio fica gravado na última linha, mesmo com saldo zero. Só é nulo se o insumo nunca teve entrada com custo | `StockMovement.average_cost_after`, `movements._costs` |
| F28 | A validade herdada vem dos lotes que a OP consumiu | `inventory/services/lots.py` (`create_lot`) |
| F29 | Sobra já gera etiqueta nova no mesmo lote, sem mudar a validade | `separations.return_separated` |
| F30 | O descarte só aceita lote vencido e baixa o lote inteiro | `lots.discard_lot` |
| F31 | No aparelho, o nome declarado vale para várias leituras no mesmo diálogo e some ao fechar | Acordo do `operational`, decisões 12 e 50 |
| F33 | Hoje o cozinheiro lê saldos: estoque, lotes e detalhe da OP aceitam todos os papéis, e o aparelho expõe as mesmas leituras | `inventory/routers/items.py` e `lots.py` (`CurrentContext`), `production/schemas/orders.py` (`balance_quantity`), `operational/routers/reading.py` |
| F34 | Movimentações é só de admin e estoquista, e cada linha traz saldo e custo | `inventory/routers/movements.py`, `MovementOut` |
| F35 | No aparelho, consultar não pede PIN nem nome, e nenhuma identidade fica selecionada | Acordo do `operational`, decisões 9, 12 e 41 |
| F36 | A rotina só aceita grupos, e uma contagem aceita até 1.000 itens. A ficha técnica envia o nível de estoque de cada ingrediente a todos os papéis. O QR da etiqueta abre `/l/{lote}?p={porção}` no app | `stock_count/schemas/routines.py`, `stock_count/constants.py`; `recipes/schemas/recipes.py` (`stock_level`); `frontend/.../production/labels.ts` e `route.ts` |
| F32 | `stock_count` não depende de `production`, e nenhum desses módulos importa o `stock_count` | `rules/backend-architecture.md` §4 |

Continuam válidos os fatos F11 a F16, F19 a F21 e F23 do acordo da baixa.

---

## 2. Decisões

### A. Livro-razão, custo e CMV

| # | Decisão | Origem |
|---|---------|--------|
| 81 | **Bruto e revenda:** entram por compra e saldo inicial; saem **só** pela contagem validada. Estornos desfazem a linha de origem | [U] |
| 82 | **Semi-preparado:** entra pela OP concluída; sai pela leitura da etiqueta, pelo descarte de vencido ou pela contagem (etiqueta sem leitura, pote com menos, sem lote) | [U] a leitura; [R] a contagem |
| 83 | **Tipos novos de linha:** `count_consumption` e `count_surplus` (origem `stock_count`), `label_use` (leitura, só negativa) e `label_return` (sobra etiquetada ou etiqueta devolvida, só positiva, ligada à leitura, pelo custo médio do momento). A leitura dentro da OP é `production_use` com a referência da OP. `sale_consumption` e `waste` de OP ficam para o histórico | [P] |
| 84 | **Custo do lote = custo da ficha:** Σ (quantidade da ficha × custo médio do momento) ÷ rendimento real, inclusive para o semi usado. Vale o último custo médio conhecido (F27); sem nenhum, conta zero e marca "custo incompleto", como a OP já marca | [R] a ideia; [P] o semi e o zero |
| 85 | **Semi com valor no estoque.** CMV = soma de todas as linhas, com sinal trocado, menos compra, saldo inicial e os estornos dessas duas. Na prática: bruto contado − semi produzido + semi que saiu. A sobra da contagem desconta | [R] |
| ~~86~~ | ~~Ajuste manual do semi entra no CMV, em linha própria "ajustes"~~ **Removida na Revisão 1:** não há mais Ajuste do semi (121) | [P] |
| 87 | **Custo na validação:** a falta sai e a sobra entra pelo custo médio do momento. Sobra sem custo médio exige a Entrada | [R] mantém a 41 |

### B. Ordem de produção

| # | Decisão | Origem |
|---|---------|--------|
| 88 | **Não reserva, não bloqueia e não exige saldo.** "Se concluíram, havia estoque." Saem reservado, saldo livre, "Em falta" e a recusa por saldo | [U] |
| 89 | **Abertura** mostra as quantidades da ficha e, para o semi, os lotes a usar primeiro. Sem situação de saldo | [P] |
| 90 | **Conclusão** cria o lote, as etiquetas e a Entrada (84). Estimativa = `required_base` copiado na abertura, **sem** ajustar pelo rendimento | [P] |
| 91 | **Semi usado em outra receita:** a etiqueta é lida **dentro da OP aberta** e baixa na hora. O lote novo herda a menor validade dos lotes lidos. Sem leitura, conclui e marca "origem não informada" | [R] |
| 92 | **Cancelar sem uso:** exige devolver antes as etiquetas lidas na OP (123). **Cancelar com perda:** nada volta; o bruto da ficha vira perda declarada (106), e as leituras da OP contam como perda no relatório | [P] |
| 93 | Selo de rendimento baixo, validade por modo e porcionamento **não mudam** | [P] |

### C. Leitura da etiqueta

| # | Decisão | Origem |
|---|---------|--------|
| 94 | **Uma leitura, uma baixa.** Porção, "Restante" e sobra: a etiqueta inteira, que fica "Usada". Lote inteiro: a quantidade digitada (120) | [U] a etiqueta inteira; **(corrigido)** o lote inteiro |
| 95 | **Não separa uso de perda.** Um botão "foi perda" fica registrado como melhoria (§7) | [U] |
| 96 | **Quem leu:** no aparelho, nome e PIN uma vez ao abrir o diálogo, valendo enquanto ele estiver aberto (F31). Fecha sozinho com 60 s sem leitura (provisório). No app, o usuário logado | [U] identificar; [P] o PIN por diálogo |
| 97 | **Etiqueta já usada** oferece devolver (123). **Recusas:** etiqueta trocada, sem impressão confirmada ou de lote vencido. Vencida oferece o descarte do lote (F30) | [P] |
| ~~98~~ | ~~Desfazer em 15 minutos, por quem leu, nunca em OP concluída~~ **Substituída na Revisão 2** pelas decisões 123 a 125: com o custo da ficha (84), devolver uma leitura não muda o custo do lote | **(corrigido)** |
| 99 | **Sobra:** "Etiquetar sobra" a partir da leitura de uma porção gera etiqueta nova no mesmo lote, com a mesma validade, e devolve a quantidade (`label_return`). Uma vez por leitura, menor que a etiqueta, e nunca com lote vencido. Não existe no lote inteiro (120) | [R] a etiqueta nova; [P] os limites |
| 100 | **Semi sem lote** não tem etiqueta: sai só pela contagem, por quantidade | [P] |
| 101 | **A separação acaba:** página, modal, devolução, perda do separado e coluna de separado. O descarte de lote vencido continua, com PIN no aparelho | [R] |

### D. Movimentações e perda declarada

| # | Decisão | Origem |
|---|---------|--------|
| 102 | **Movimentações do bruto: só Entrada** e o estorno dela. Saída, Perda e Ajuste do bruto saem; correção é contagem avulsa do insumo | [P] consequência da 81 |
| ~~103~~ | ~~Movimentações do semi: só Ajuste~~ **Removida na Revisão 1:** o Ajuste mudava o saldo do lote sem tocar nas etiquetas. O semi não tem ação manual (121) | [P] |
| 104 | **A Entrada ganha data e hora do recebimento** (padrão agora, nunca no futuro), gravadas como data do fato (130). O sistema compara com a medição e decide "antes" ou "depois", no lugar da pergunta ao admin | [P] |
| 105 | **Perda declarada do bruto só explica.** Insumo, quantidade, causa (Estragou, Queda ou quebra, Contaminação, Erro de preparo, Outro), quando e quem. Com PIN no aparelho | [R] explicar; [P] a lista |
| 106 | **Entra na contagem pela data da perda**, entre a medição anterior e a atual do insumo. Pode ser declarada, corrigida ou cancelada por quem declarou até a validação; depois, só pelo admin, porque o relatório é calculado na leitura | [P] |
| 107 | Perda declarada maior que o consumo real aparece como alerta, sem bloquear | [R] |

### E. Contagem

| # | Decisão | Origem |
|---|---------|--------|
| 108 | **Marco por insumo:** o primeiro salvamento guarda saldo, custo, marcador e hora. Se o livro mudou entre dois salvamentos do mesmo insumo, ele é medido de novo (mantém 42 e 43, sem o bruto em OP aberta) | [R] |
| 109 | **Referência do bruto** = saldo do marco + Entradas lançadas depois com recebimento anterior a ele. Grava físico − referência. Outra contagem ou estorno no meio exige recontagem (revê 46 e 47; a 48 sai) | [P] |
| 110 | **Etiquetas:** o semi é contado lendo o QR de cada etiqueta, ou digitando o código dela. A quantidade dentro da porção não é conferida; **o pote do lote inteiro é pesado** (120) | [R]; **(corrigido)** o pote |
| 111 | **Etiqueta que faltou** (porção, "Restante" ou sobra) = guardada no marco, não lida na contagem e ainda guardada na validação. Baixa como "saída sem leitura". Criada ou devolvida depois do marco não conta; lida na baixa durante a contagem não falta. Lote inteiro não lido na contagem: sai o saldo que restar na validação | [R] a regra; [P] o detalhe |
| 112 | **Etiqueta já usada achada na geladeira:** pendência. O admin **devolve pela contagem** (grava `count_surplus` com a quantidade da etiqueta, ou a pesada no lote inteiro, e ela volta a "Guardada") ou justifica. É o último recurso, quando ninguém devolveu antes (123). Se um cozinheiro devolver antes da validação, a pendência some | **(corrigido)** |
| 113 | **Pendências obrigatórias:** recontagem (109), sobra acima da tolerância, etiqueta já usada (112) e atestado de compras. **Avisos:** OP aberta no corte, OP concluída durante a medição e insumo recontado depois do corte (119), consumo real abaixo do estimado das OPs em mais de 15% (provisório, com atalho "Nova Entrada") e Entradas lançadas depois do marco | [R] sobra e atestado; [P] os demais |
| 114 | **Mantidas do acordo da baixa:** sobra (49), tolerância (50), atestado (51), transação única (52), só o admin valida (53), saldo inicial como base (54), "contado há X dias" (55), estorno da contagem (56), recusa por contagem posterior (57), corretiva (58) e contar no fechamento (44). A 45 sai: o semi também grava | [R] |
| 115 | **Contagem completa** = todos os insumos ativos, ou inativos com saldo, todas as etiquetas e o peso dos potes de lote inteiro. Só ela é corte exato de CMV; as demais mostram o consumo dos insumos contados e a marca "parcial: faltam N insumos" | [R] a ideia; [P] o critério _(Revisão 2026-12-21: a contagem parcial por grupo de insumo também traz inativo com saldo; categorias e grupos de contagem deixam de abrir contagem, Stock-Count 52)_ |

### F. Relatório e vendas

| # | Decisão | Origem |
|---|---------|--------|
| 116 | **Relatório por contagem validada**, só admin, calculado na leitura. Por insumo, entre a medição anterior e a atual: consumo real, estimado das OPs (concluídas na janela), esperado das vendas, perda declarada e **não explicado**, em quantidade e em R$. Para o semi: lido, sem leitura, descartado, estimado das OPs e esperado das vendas. Traz também as devoluções por pessoa (128) | [U] a comparação; [P] o detalhe |
| 117 | **CMV da semana** no mesmo relatório, por partes: bruto contado, semi produzido, semi que saiu, descartes e sobras. Vai de um corte ao outro (119). Fechado quando as **duas pontas** são contagens completas; as do meio podem ser parciais. Outros períodos: 131 a 135. "Não explicado" nunca é chamado de furto | [R] a fórmula; [P] a tela |
| 118 | **Vendas só análise:** mantém as decisões 59 a 62 e 75. Sem vendas, o insumo só de sub-receita é julgado e o de uso direto mostra "sem vendas para comparar". Faixas da 73 aplicadas ao não explicado sobre o consumo real **(Revisão 2026-12-31: das 59 a 62, a 61 e a 62 mudaram; valem 206, 209 e 215 a 218 do [acordo das vendas](../sales/ACORDO-VENDAS-E-CMV.md))** | [U] as vendas; [P] as faixas |

### G. Correções da Revisão 1

| # | Decisão | Origem |
|---|---------|--------|
| 119 | **O CMV fecha no corte: o primeiro envio da contagem.** Produção, leituras, devoluções, descartes e compras (pelo recebimento) depois do corte são da semana seguinte. As linhas gravadas pela própria contagem pertencem ao corte, mesmo gravadas na validação (data do fato, 130). O consumo por insumo do relatório (116) continua indo de marco a marco. OP aberta no corte, OP concluída durante a medição e insumo recontado depois deixam diferença, com aviso (113), que se corrige na semana seguinte | [U] o problema; [R] a regra _(Revisão 2026-12-21, remodelagem 204 e Stock-Count 51: o corte passa a ser a primeira **finalização** pelo admin, e não o primeiro envio; o aviso `recounted_after_cut` sai, pois a recontagem da conferência sempre vem depois do corte e o livro a leva de volta a ele; o corte continua fixo na primeira vez)_ |
| 120 | **Lote inteiro sai por quantidade.** A leitura pede a quantidade, maior que zero e até o saldo do lote; para o cozinheiro, a recusa não diz o saldo (122). A etiqueta segue "Guardada" até o saldo zerar, sem etiqueta de sobra. Na contagem, lê-se a etiqueta **e pesa-se o pote**: grava peso − saldo do lote no marco. Falta é "saída sem leitura"; sobra segue a tolerância e a pendência da 49 | [U] o problema; [R] a regra |
| 121 | **O semi só é corrigido pela devolução da etiqueta (123) ou pela contagem**, que pode ser avulsa e de um insumo: etiqueta que faltou (111), usada achada (112), pote pesado (120) e sem lote por quantidade (100). Em lote porcionado, **o saldo é sempre a soma das etiquetas em estoque** (guardadas ou sem impressão confirmada), conferido em toda gravação. Pote sem etiqueta é OP não concluída: conclui-se a OP | [U] o problema; [R] a regra |

### H. Cozinheiro e modo operacional (Revisão 2)

| # | Decisão | Origem |
|---|---------|--------|
| 122 | **O cozinheiro não vê quantidade em estoque; só as porções dos semi-preparados.** Vale no app e no aparelho. Estoque sai do menu dele, e a busca de insumo devolve nome e unidade. Lotes: código, validade, o que usar primeiro e "7 de 10 porções de 0,5 kg". Lote inteiro: a etiqueta e a validade, **sem os kg** que restam. OP: quantidade da receita e porções já lidas. Custo e R$ nunca. **O servidor não envia o campo**: schemas próprios por papel | [U] a regra; [R] o lote inteiro |
| 123 | **Devolver é ler a própria etiqueta** (QR ou código). Se já foi usada, o sistema mostra quem leu e quando e pergunta "Devolver ao estoque?". No lote inteiro, a leitura oferece Tirar ou Devolver; ao devolver, escolhe-se a leitura e a quantidade, até o que resta dela. Ler a mesma etiqueta de novo no mesmo diálogo só avisa "já lida agora"; ali existe "Desfazer". Grava `label_return` (83), a etiqueta volta a "Guardada" e leitura e devolução ficam as duas no histórico | [R] |
| 124 | **Quem devolve:** no aparelho, **qualquer cozinheiro, com o próprio PIN**; no app, o usuário logado. Ficam os dois nomes. **Prazo de 12 horas** da leitura (provisório); depois, só o admin, com senha e justificativa. **Recusa:** lote vencido (só descarte), leitura com sobra já etiquetada e leitura anterior a uma contagem do insumo já validada (vale a contagem) | [U] qualquer um; [R] o prazo e a contagem; [P] vencido e sobra |
| 125 | **Leitura de OP:** aberta, devolve e lê a etiqueta certa. **Concluída, também devolve:** custo e validade impressa do lote novo não mudam, e ele ganha a marca "origem corrigida". O diálogo oferece "Ler a etiqueta certa", que é uma leitura comum ligada à correção. Se a certa vence antes do lote novo, o admin é avisado, porque a etiqueta impressa pode ter prazo maior que o seguro | [R] |
| 126 | **Movimentações dos cozinheiros**, só consulta e com contrato próprio, sem saldo nem custo. **No aparelho:** ações de todos os cozinheiros nas últimas 12 h, com filtro por nome e sem PIN. **No app:** "Minhas movimentações", só as dele, nos últimos 7 dias (provisório). Mostra leituras, devoluções, sobras, produções concluídas, perdas declaradas e descartes, com a quantidade da própria ação. As ações continuam no fluxo de cada uma: "Devolver" abre a leitura, e corrigir a perda declarada segue a 106, com PIN no aparelho | [U] a tela; [R] o detalhe; [P] os 7 dias |
| 127 | **Errar menos no aparelho:** menu com Ler etiqueta (botão principal), Produções, Lotes e Validade, Movimentações e Fichas; lista do que foi lido no diálogo, com Desfazer; um som para baixa e outro para recusa; e "Confira as etiquetas lidas" na conclusão da OP, com Devolver ao lado | [R] |
| 128 | **Etiqueta devolvida que falta na contagem** sai como "devolvida por [nome] e não encontrada". O relatório traz as devoluções por pessoa, só para o admin | [R] |
| 129 | **Etiquetas no estorno da contagem (completa a 114).** A que a contagem baixou volta a "Guardada"; a que ela devolveu volta a "Usada"; o pote e o sem lote desfazem a diferença gravada. **Recusa, com a lista,** se uma etiqueta devolvida pela contagem já foi lida de novo ou saiu no descarte, ou se desfazer uma sobra deixaria o lote negativo. Leitura comum de um pote depois da contagem não impede. O que faltou e aparece depois, sem estorno, volta por uma contagem avulsa (112) | [U] a regra; [P] o pote lido depois |

### I. CMV por período (Revisão 4)

| # | Decisão | Origem |
|---|---------|--------|
| 130 | **Data do fato em toda linha do livro** (`effective_at`, obrigatória, nunca no futuro), com índice por empresa e data. Contagem: o corte. Estorno de contagem: o corte da contagem estornada. Entrada: o recebimento (104). Estorno de Entrada: a data da Entrada. Saldo inicial, leitura, devolução, sobra, descarte e produção: o momento da ação. **Não muda a ordem do livro, o saldo nem o custo médio,** que seguem a ordem de gravação. Nasce na Inventory 28, porque o livro não aceita alteração depois | [U] incluir; [R] a regra; [P] os estornos |
| 131 | **CMV de qualquer período** = soma das linhas da 85 pela data do fato. Atalhos: dia, semana, quinzena (1 a 15 e 16 ao fim), mês e datas livres de até 366 dias. **O dia operacional vira às 4 h** (provisório), no fuso da decisão 9, para o fechamento depois da meia-noite contar no dia certo **(Revisão 2026-12-31: para as vendas vale o dia confirmado em cada contagem, 205 a 211 do [acordo das vendas](../sales/ACORDO-VENDAS-E-CMV.md))** | [U] os períodos; [P] 4 h e 366 dias |
| 132 | **Selo do período.** **Exato:** as duas pontas são cortes de contagens completas. **Rateado:** o período está entre dois cortes completos, mas uma ponta cai dentro de uma janela fechada. **Estimado:** inclui dia posterior ao último corte completo. A tela diz quantos dias não são exatos e o valor deles. Antes do primeiro corte completo não há CMV | [R] os selos; [P] o início |
| 133 | **Rateio de uma janela fechada.** Parte de dia conhecido: semi lido fora da OP, descartes, devoluções e sobras etiquetadas, e a diferença entre o semi lido na OP e o da ficha. O resto da janela (bruto contado − bruto da ficha nas produções, saídas sem leitura e sobras da contagem) é dividido pelos dias: pelo esperado das vendas, se **todos** os dias têm lançamento de um dia só; senão, em partes iguais. O último dia recebe os centavos, e a soma dos dias é **igual** ao CMV da janela | [R] a ideia; [P] o detalhe |
| 134 | **Estimativa depois do último corte:** a parte conhecida do dia mais a média diária do resto da última janela fechada. Ao fechar a janela seguinte, vira rateado. Serve para tendência, **não para cobrar um dia** | [R] a ideia; [P] a média |
| 135 | **Relatório de período**, só admin, calculado na leitura, sem totais prontos; criar totais só se a medição mostrar necessidade. **CMV em % do faturamento** só quando lançamentos inteiros cobrem todos os dias do período; senão, "sem faturamento para comparar". Estornar uma contagem completa junta as duas janelas vizinhas **(Revisão 2026-12-31: o CMV % segue 218 a 222 do [acordo das vendas](../sales/ACORDO-VENDAS-E-CMV.md))** | [R] |

### J. Lacunas das telas (Revisão 5)

| # | Decisão | Origem |
|---|---------|--------|
| 136 | **Rotina com "Todos os insumos",** no lugar dos grupos. A composição é a da 115, calculada **ao iniciar**, para um insumo novo entrar sozinho. Acima de 1.000 itens, o início é recusado com mensagem própria; subir o limite só depois de medir (P25) | [U] a opção; [P] o detalhe _(Revisão 2026-12-21: a rotina deixa de abrir contagem; a contagem completa abre pelo `POST /executions` com `scope="all"`, Stock-Count 52)_ |
| 137 | **Fichas técnicas sem nível de estoque para o cozinheiro,** no app e no aparelho: o servidor não envia o nível, e some o link "Ver insumo no estoque" | [R] |
| 138 | **Aba "Perdas declaradas" em Movimentações,** para admin e estoquista consultarem, com filtro por insumo, pessoa e período. Corrigir e cancelar seguem a 106: depois da validação, só o admin. Sem valores para o estoquista | [R] a aba; [P] o estoquista |
| 139 | **Devolução pelo admin depois de 12 h:** ação "Devolver" na leitura, no detalhe do lote, com senha e justificativa e sem ler a etiqueta. As recusas da 124 valem | [R]; [P] sem a etiqueta |
| 140 | **Aviso da 125** (a etiqueta certa vence antes do lote novo) nos alertas da Visão Geral da Produção, só para o admin, até ele marcar como visto | [R]; [P] marcar como visto |
| 141 | **QR lido pela câmera comum:** abre o detalhe do lote com a porção destacada e o botão "Ler etiqueta". Abrir o link **nunca baixa** nada. O conteúdo respeita o papel (122) | [R] |

---

## 3. Consequências

| Hoje | Depois |
|------|--------|
| OP reserva, bloqueia e baixa | Registra, etiqueta e estima |
| Separação, devolução, perda do separado | Leitura da etiqueta |
| Venda baixa e gera divergência | Só compara |
| Contagem só observa | Baixa bruto e etiquetas sem leitura |
| Movimentações com quatro ações | Bruto: Entrada. Semi: nenhuma |
| Estoque: reservado, livre, separado | Saldo e "contado há X dias" |

### 3.1. O que acontece com as decisões 38 a 80

| Situação | Decisões |
|----------|----------|
| Mantidas | 41, 44, 49 a 62, 72, 75, 77, 80 |
| Revistas | 38 (83), 39 (85), 40 (115, 119), 42 e 43 (108), 46 e 47 (109), 73 e 74 (116 a 118), 76 (ADR-002 §7), 78 (perda declarada, cozinheiro sem ver estoque, movimentações e devolução vêm para esta série; só a perda por pessoa na análise fica para depois) |
| Do `operational`, revistas | 28, 35, 42, 43 e 46 (sai a separação; entram leitura, devolução e movimentações; leitura e devolução pedem PIN). 9, 12 e 14 continuam |
| Saem | 45, 48, 63 a 71, 79 |

### 3.2. Simulação

Executada em 2026-11-30 por um script fora do repositório: livro com custo médio contra estoque físico. Em todos os casos, CMV = inicial + compras − final **do livro**. A coluna "físico" diz se o livro terminou igual à prateleira. Dados da semana simulada (tomate, refrigerante, molho e base).

| # | Caso | CMV | Físico | O que se aprende |
|---|------|-----|--------|------------------|
| C1 | Semana base | R$ 140,00 | Igual | Igual ao planejamento anterior. Não explicado do tomate: 0,4 kg |
| C2 | 0,5 kg de molho sem leitura, etiquetas conferidas | R$ 140,00 | Igual | A conferência corrige |
| C3 | O mesmo, sem conferir etiquetas | R$ 133,60 | **Difere** | Some R$ 6,40 |
| C4 | 3 kg de tomate desviados | R$ 164,00 | Igual | Não explicado sobe para 3,4 kg |
| C5 | OP usou 1 kg a mais que a ficha | R$ 148,00 | Igual | Aparece como não explicado |
| C6 | Tomate não contado | R$ 28,00 | **Difere** | Contagem parcial não fecha CMV (115) |
| C7 | OP aberta, 5 kg já retirados | R$ 40,00 na semana, −R$ 40,00 na seguinte | Igual | Corrige-se sozinho. Aviso (113) |
| C8 | Compra mais cara depois da OP | R$ 69,00 | Igual | R$ 12,00 de diferença de preço caem no CMV |
| C9 | OP de 8 kg com 1 kg no livro e compra nunca lançada | −R$ 64,00 | Igual | Não bloqueia. Real 0 contra estimado 8: aviso (113) |
| C10 | Compra recebida antes da medição e lançada depois | R$ 112,00 | Igual | A data do recebimento decide (104) |
| C11 | Duas contagens abertas do tomate | — | Saldo iria a 18 kg em vez de 24 | Por isso a segunda exige recontagem (109) |
| C12 | OP cancelada com perda de 8 kg | R$ 64,00 | Igual | Só a declaração explica (92) |
| C13 | Etiqueta de 1 kg com sobra de 0,4 kg | R$ 7,68 | Igual | Sobra volta ao lote (99) |
| C14 | OP do molho concluída e 1 kg lido depois do envio e antes da validação | R$ 140,00 na semana e R$ 12,80 na seguinte | Igual | O corte separa as semanas (119). Com o fim na validação, a semana daria R$ 88,80 |
| C15 | Pote de 5 kg: 1 kg lido e 0,5 kg sem leitura, pesado 3,5 kg | R$ 19,20 de molho | Igual | O peso acha o que não foi digitado (120). Lido o pote todo com a sobra esquecida, seriam R$ 64,00 |
| C16 | Porção lida por engano em OP já concluída e achada na geladeira | R$ 0,00 | Igual | A contagem devolve a etiqueta (112) |
| C17 | Lote de 10 porções: lê 2, desfaz 1, etiqueta sobra de 0,2 kg e falta 1 na contagem | — | Saldo 4,2 kg = etiquetas 4,2 kg | O saldo do lote acompanha as etiquetas (121) |
| C18 | OP aberta: lê a porção errada, devolve, lê a certa e conclui | R$ 0,00 | Igual | Sem efeito no custo (125) |
| C19 | O mesmo com a OP já concluída | R$ 0,00 | Igual | Também sem efeito no custo (125) |
| C20 | Lê 0,5 kg, usa, devolve sem ter a etiqueta, e ela falta na contagem | R$ 6,40 | Igual | O consumo volta, no nome de quem devolveu (128) |
| C21 | Lote inteiro: lê 2 kg e devolve 1 kg | R$ 12,80 | Igual | Devolve parte da leitura (123) |
| C22 | Etiqueta usada achada na contagem e devolvida antes de validar | R$ 0,00 | Igual | A pendência some, sem devolver duas vezes (112) |
| C23 | Devolver depois de mudar o custo médio e haver outra leitura | R$ 0,08 de diferença | Igual | Como **estorno**, o valor das linhas difere do saldo × média. Por isso a devolução entra pelo custo médio do momento (83), e a conta fecha |
| C24 | Estorno de contagem que baixou uma etiqueta e devolveu outra | — | Saldo 4,5 kg = etiquetas 4,5 kg, antes e depois | O estorno desfaz os dois lados (129) |
| C25 | Estorno com a etiqueta devolvida já lida de novo | — | — | Recusado: a mesma porção sairia duas vezes (129) |
| C26 | Compra de 5 kg recebida antes do corte e lançada depois da validação | — | Igual após a contagem seguinte | Consumo de 14 kg na semana em vez de 19; os 5 kg aparecem na seguinte (§7) |
| C27 | Semana de R$ 140,00 por dia: R$ 32,00 conhecidos na quarta e R$ 108,00 rateados | R$ 140,00 | — | A soma dos dias fecha, em partes iguais ou pelas vendas (133) |
| C28 | Duas semanas, 24 kg de tomate, contagem do meio parcial | R$ 192,00 nos dois jeitos com preço igual; com compra mais cara no meio, R$ 225,33 (meio completo) e R$ 249,60 (meio parcial) | Igual | A quantidade não muda. O valor depende do custo médio: sem contar, a compra cara faz média com insumo já usado. Nos dois, CMV = inicial + compras − final |
| C29 | Contagem enviada no último dia do mês e validada no seguinte | R$ 140,00 no mês certo | — | Pela data de gravação, cairia no mês seguinte (130) |
| C30 | Estorno da contagem do meio | R$ 152,80 na janela única | — | As janelas de R$ 140,00 e R$ 12,80 se juntam (135) |
| C31 | Dia depois do último corte, com R$ 12,80 lidos | R$ 28,23 estimado | — | 12,80 + 108,00 ÷ 7 (134) |

O script simula as regras, não o sistema. Cada caso vira teste na spec correspondente.

## 4. Endpoints e códigos de erro

Preliminares; as specs fixam os corpos.

| Recurso | Rotas | Quem |
|---------|-------|------|
| Leitura | `POST /inventory/label-uses`; `POST .../{id}/return`; `POST .../{id}/leftover`; `GET /inventory/labels/by-code` | Todos os papéis |
| Movimentações do cozinheiro | `GET /inventory/my-movements` | Cozinheiro |
| Leitura na OP | `POST /production/orders/{id}/label-uses` | Todos os papéis |
| Perda declarada | `POST`, `GET`, `PATCH` e `DELETE /inventory/declared-losses` | Todos declaram; editar depois da validação, só admin |
| Contagem | `POST /stock-count/executions/{id}/items/{item_id}/labels`; `GET .../pendings`; `POST .../validate` (corpo novo); `POST .../reversal` | Medir: responsável; resto: admin |
| Relatório | `GET /stock-count/executions/{id}/report` | Admin |
| CMV por período | `GET /stock-count/cmv?start_date&end_date` (total e por dia) | Admin |
| Dispositivo | As de leitura, devolução, sobra e perda, com `operator_id` e PIN; `GET .../inventory/movements` sem PIN, em `/api/v1/operational/...` | Dispositivo |

Erros novos: `LABEL_ALREADY_USED`, `LABEL_LOT_EXPIRED`, `LABEL_RETURN_EXPIRED`, `LABEL_RETURN_COUNTED`, `LABEL_RETURN_EXCEEDS_USE`, `LABEL_RETURN_NOT_ALLOWED`, `LABEL_LEFTOVER_INVALID`, `LABEL_QUANTITY_REQUIRED`, `LABEL_QUANTITY_EXCEEDS_LOT`, `ORDER_HAS_LABEL_USES`, `MANUAL_MOVEMENT_NOT_ALLOWED`, `RECEIVED_AT_IN_FUTURE`, `CMV_PERIOD_INVALID`, `COUNT_TOO_MANY_ITEMS`, `ITEM_MOVED_WHILE_MEASURING`, `VALIDATION_PENDINGS`, `PURCHASES_NOT_ATTESTED`, `SURPLUS_WITHOUT_COST`, `COUNT_ALREADY_REVERSED`, `COUNT_SUPERSEDED`.

## 5. Mapeamento das specs

Proposta de **29 specs** (21, mais "5a" e "14a" da Revisão 2, "11a" e "19a" da Revisão 4 e "7a", "8a", "14b" e "16a" da Revisão 5), numa série única: uma branch, um commit por spec, um PR. As vendas e a OP param de baixar no mesmo PR em que a contagem passa a baixar.

| Ordem | Spec | Camada | Conteúdo | Decisões | Depende de |
|-------|------|--------|----------|----------|------------|
| 1 | Inventory 28 (reescrita) | Backend | Tipos e origem, data do fato, gravar e estornar contagem, `last_counted_at` | 81 a 87, 109, 114, 130 | — |
| 2 | Inventory 29 | Backend | Data do recebimento, Movimentações restritas e perda declarada | 102 a 107 | 1 |
| 3 | Inventory 30 | Backend | Leitura (com quantidade no lote inteiro), devolução e sobra | 94 a 97, 99, 100, 120, 121, 123 a 125, 139 | 1 |
| 4 | Inventory 31 | Backend | Contrato da OP: Entrada pelo custo da ficha; fim do uso de reserva e separação | 84, 88, 91, 101 | 3 |
| 5 | Production 20 | Backend | OP sem reserva, leitura na OP, cancelamentos, leitura da estimativa; OP sem saldo para o cozinheiro; aviso de validade | 88 a 93, 116, 122, 125, 133, 140 | 4 |
| 5a | Inventory 33 | Backend | Leituras do cozinheiro sem quantidade e movimentações dos cozinheiros | 122, 126 | 2, 3, 5 |
| 6 | Sales 20 | Backend | Sem escrita no livro; leitura do esperado e do faturamento, por dia quando houver | 118, 133, 135 | — |
| 7 | Tech-spec 17 | Backend | Uso direto ou só em sub-receita | 118 | — |
| 7a | Tech-spec 18 | Backend | Ficha sem nível de estoque para o cozinheiro | 137 | — |
| 8 | Stock-Count 15 | Backend | Marco, contagem de etiquetas e peso do pote | 108, 110, 111, 120 | 3 |
| 8a | Stock-Count 25 | Backend | Rotina com "Todos os insumos" | 136 | 8 |
| 9 | Stock-Count 16 | Backend | Pendências e "Validar e baixar" | 109, 111 a 115, 119 a 121, 128 | 1, 2, 3, 5, 8 |
| 10 | Stock-Count 17 | Backend | Estorno da contagem | 114, 129 | 9 |
| 11 | Stock-Count 18 | Backend | Relatório e CMV da semana | 116 a 119, 128 | 5, 6, 7, 9 |
| 11a | Stock-Count 23 | Backend | CMV por período, selos, rateio e estimativa | 130 a 135 | 11 |
| 12 | Operational 09 | Backend | Leitura, devolução, perda e movimentações no aparelho; leituras sem saldo; sai a separação | 96, 101, 105, 122 a 126 | 2, 3, 5, 5a |
| 13 | Transactions 20 | Frontend | Entrada com recebimento, rótulos, ações restritas, aba "Perdas declaradas" | 83, 102 a 107, 138 | 2 |
| 14 | Inventory 32 | Frontend | Estoque sem reservado e separado, "contado há X dias", leitura, devolução e perda no app | 94 a 101, 105, 120, 123, 124 | 2, 3 |
| 14a | Inventory 34 | Frontend | Cozinheiro sem Estoque e "Minhas movimentações" | 122, 126 | 5a |
| 14b | Tech-spec 19 | Frontend | Ficha sem nível de estoque para o cozinheiro | 137 | 7a |
| 15 | Production 21 | Frontend | Nova Produção, detalhe, conclusão e leitura na OP; Lotes e Validade só com porções para o cozinheiro; sai a Separação; devolução pelo admin, aviso de validade e link do QR | 88 a 93, 101, 122, 125, 127, 139 a 141 | 3, 5, 5a |
| 16a | Stock-Count 26 | Frontend | Rotina com "Todos os insumos" | 136 | 8a |
| 16 | Sales 21 | Frontend | Telas sem baixa nem divergência | 118 | 6 |
| 17 | Stock-Count 19 | Frontend | Medição com etiquetas e conferência com pendências | 108 a 115, 119, 120 | 9 |
| 18 | Stock-Count 20 | Frontend | Resultado e estorno | 114, 129 | 10 |
| 19 | Stock-Count 21 | Frontend | Relatório | 116 a 119, 128 | 11 |
| 19a | Stock-Count 24 | Frontend | CMV por período | 131 a 135 | 11a |
| 20 | Operational 10 | Frontend | Aparelho: menu, leitura, devolução, perda, movimentações e sons | 94 a 99, 105, 120, 122 a 127 | 12 |
| 21 | Stock-Count 22 | Seed, migração e docs | Remoção das tabelas de reserva e separação, seed e docs | 101 | Todas |

As specs 14, 14a, 15, 17 a 20 e 19a têm tela nova e pedem **sessão de Figma antes**. O backend pode começar sem ela.

## 6. Pontos pendentes

| # | Ponto | Recomendação |
|---|-------|--------------|
| P17 | Ritmo de importação das vendas | Semanal, junto da contagem. **Confirmado pelo usuário em 2026-12-04** |
| ~~P18~~ | Conferir todas as etiquetas na contagem | **Sim, toda semana** (usuário, 2026-11-30) |
| ~~P19~~ | Bruto só com Entrada nas Movimentações (102) | Aceito (2026-11-30) |
| ~~P20~~ | Bloquear a leitura de etiqueta vencida (97) | Aceito (2026-11-30) |
| ~~P21~~ | PIN uma vez por diálogo (96) | Aceito (2026-11-30) |
| ~~P22~~ | Contagem do semi também grava (111, 114) | Aceito (2026-11-30) |
| P23 | Valores provisórios: 60 s, 12 h para devolver, 12 h e 7 dias nas movimentações, 15%, virada do dia às 4 h e os da 50, 55 e 73 | Calibrar com o cliente antes da produção |
| **P25** | O cliente passa de 1.000 insumos? (136) | Confirmar com o cliente. Se passar, medir e subir o limite antes da Stock-Count 25 |
| ~~P24~~ | Demais decisões [P] | Aceitas em bloco (2026-11-30). As [P] da Revisão 2 (124 e 126) foram informadas ao usuário antes do fechamento |

## 7. Fora do escopo (registrado)

- Botão "foi perda" na leitura; saldo estimado entre contagens (dispensado pelo usuário).
- Perda por pessoa na análise (o que resta da decisão 78). **Limite da devolução:** uma foto do QR também devolve; a contagem pega a etiqueta que não está na geladeira (128). **Limite da compra:** recebida antes do corte e lançada depois da validação, a semana já fechou com consumo menor; a diferença aparece na seguinte e se corrige (C26). O atestado (51) existe para evitar isso.
- Contagem automática; importação de compras por XML; tendência entre semanas; tolerâncias configuráveis; resolução em lote. O mês que termina no meio de uma janela sai rateado (132); exato, só com contagem completa no último dia. A rotina mensal no dia 31 já cai no último dia de cada mês.

## Revisão 7 — CMV por ciclos de fechamento comum (2026-12-06)

Origem `[U]`: ditada ou confirmada pelo usuário em 2026-12-06. Detalhes e divergências com o código em [ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md).

| Nº | Decisão | Origem |
|----|---------|--------|
| 142 | Fechamento: qualquer contagem completa de todos os insumos ativos fecha o ciclo, em qualquer dia (Q1A). A rotina de referência é a segunda-feira. O ciclo vai de um fechamento ao seguinte | [U] |
| 143 | Contagem parcial avulsa, no meio da semana, para itens caros. Não fecha ciclo; é datada na data da contagem (D7) | [U] |
| 144 | Corte no primeiro envio da contagem de fechamento; a validação só confirma. Revisa a 119 | [U] _(Revisão 2026-12-21: no primeiro envio **do admin**, a finalização; Stock-Count 51)_ |
| 145 | Insumo ativo sem medição no fechamento: ciclo incompleto, fora do relatório. A validação aponta o insumo, sem bloqueio. Contagem tardia datada no fechamento completa o ciclo | [U] |
| 146 | Relatório só com ciclos fechados, em R$, como "CMV fechado" (soma dos itens). Sem CMV estimado, cobertura, rateio nem visão diária | [U] |
| 147 | Vendas fora do relatório, com CMV % suspenso até o módulo de vendas voltar. A comparação fica guardada e escondida **(Encerrada em 2026-12-31: a leitura das vendas voltou na Stock-Count 62; valem 205 a 228 do [acordo das vendas](../sales/ACORDO-VENDAS-E-CMV.md))** | [U] |
| 148 | Estorno em ciclo já validado entra com a data de hoje, se houve contagem validada depois da linha. O ciclo fica marcado como "revisado em", com data e motivo (P3A) | [U] |
| 149 | Lançamento retroativo só de entrada. Perda e ajuste entram com a data de hoje | [U] |
| 150 | Insumo inativo sai do fechamento só com saldo zero; com saldo, continua exigido | [U] |
| 151 | Leitura de etiqueta é baixa total: sem quantidade, sem sobra e sem devolução pela leitura. Revisa a exigência de quantidade no lote inteiro | [U] |
| 152 | Correção de leitura feita por engano: estorno da linha pelo admin. Semi com lote não aceita ajuste manual (P2A) | [U] |
| 153 | Pote inteiro: baixa só ao acabar; a contagem pesa o resto. Pesagem irregular quando o peso passa do saldo, com tolerância de 5% do saldo; sugere nova etiqueta, com opção de imprimir (P5A) | [U] |
| 154 | Etiqueta não lida: a validação espera a classificação do validador (Q4C, **provisória**; migração para a sugestão automática, Q4A, prevista). O validador classifica como perda por validade ou saída sem leitura. A baixa automática como MISSING sai. Revisa a 111 | [U] |
| 155 | Etiqueta "usada" achada na contagem: pendência. Devolução pela contagem só para etiqueta que saiu por contagem ou descarte; leitura e perda se corrigem pelo estorno (Q5A) | [U] |
| 156 | Validade herdada da leitura é ignorada: o lote novo segue a validade da ficha. Risco aceito | [U] |
| 157 | Concluir OP exige o check "etiqueta lida", declaração que não depende da leitura em si. A leitura de etiqueta acontece só fora da OP (Q6A) | [U] |
| 158 | Cancelar OP com perda grava o bruto até o saldo que existe, e avisa o restante (P8A) | [U] |
| 159 | Cozinheiro não vê Movimentações nem "Minhas movimentações". Vê Estoque só com nome e unidade. Lança perda pela linha do insumo, na tela de insumos no aparelho (P7A). Revisa a 122 | [U] |
| 160 | Perda do cozinheiro grava no livro como Perda, com causa, justificativa e confirmação, com PIN. Correção ou cancelamento só pelo admin, por estorno. Revisa a 106 | [U] |
| 161 | O cozinheiro cria o próprio PIN, como hoje. Sem PIN, não lança nada no livro (P9B) | [U] |
| 162 | Perda de semi pela tela de lotes, na linha do lote. "Ler como perda" fica como caminho futuro (P12B). Revisa a perda porção pela etiqueta | [U] |
| 163 | Descarte de vencido: botão explícito em Lotes e Validade, com confirmação, justificativa e PIN | [U] |
| 164 | Movimentações do admin volta à versão anterior, sem a aba de perda declarada. Ajuste manual para admin e estoquista (P11A) | [U] |
| 165 | Leitor só QR, pela câmera do cozinheiro. Código digitado só para o admin (P10C). Código de barras depois, com configuração (19C) | [U] |
| 166 | Retrabalho na `feat/count-and-label`, com junção à `develop` no fim | [U] |
| 167 | `hypothesis` autorizada como dependência de teste, fora do código de produção (22A) | [U] |

## Revisão 8 — conferência, validação e estorno da leitura (2026-12-06)

Origem `[U]`: decisões do usuário na sessão de design, rodada 5 do Figma (frame 1823:7192; registro em [LINKS](./figma/LINKS-CONTAGEM-E-ETIQUETA.md) §4, que esta revisão não altera). Análise de código em [ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) §9.

| Nº | Decisão | Origem |
|----|---------|--------|
| D1 | "Etiqueta não lida" vira **"etiqueta não encontrada"** no texto de tela e nos docs. Enum e nomes internos ficam como estão | [U] |
| D2 | Na resolução de pendências, "sobra" vira **"diferença"** (só texto) | [U] |
| D3 | **Só a diferença positiva vira pendência.** Opções no próprio card, sem modal de movimentações: "Entrada na sobra" (pelo custo médio, decisão 87; sem "último preço") ou "Manter o estoque atual" (não lança a diferença, **sem motivo gravado**). Diferença negativa não vira pendência, porque criaria pendência para todo bruto usado em revenda e pratos. Revisa a R3 da análise | [U] |
| D4 | Etiqueta não encontrada é classificada como **"Descartada"** (qualquer lote, vencido ou no prazo; linha WASTE; motivo da lista unificada: Estragou, Queda ou quebra, Contaminação, Erro de preparo, Outro, mais Vencida; **justificativa obrigatória, mínimo de 10 caracteres; sem PIN**) ou **"Saída sem leitura"**. A validade só sugere. A classificação é obrigatória antes de validar (Q4C, bloqueia). Revisa a 154 e a "perda por validade" | [U] |
| D5 | **Estorno da leitura pelo admin:** modal com senha que registra a decisão na pendência. O lançamento e a conferência da senha saem **na validação** (`read_reversals` e `password` em `ValidateRequest`). Se a página recarregar antes de validar, o registro se perde | [U] |
| D6 | Pendências não abrem modal de movimentações ("Lançar a compra que faltou" sai do F03). Lançamentos só são feitos após a validação final da contagem | [U] |
| D7 | A coluna **Causa sai da Conferência e do Resultado** (F07; o F11 do estoquista já não tinha). O campo `causes` pode continuar no contrato, sem a tela preencher. Revisa a R14 do registro do Figma e a Stock-Count 16 | [U] |
| D8 | O rótulo "Esperado" vira **"Estoque atual"** nas telas da Rodada 5. Nas telas aprovadas das rodadas 1 a 4, a troca fica para o usuário confirmar | [U] |

**Riscos aceitos pelo usuário**
- (a) "Manter o estoque atual" não gera evento próprio no histórico (sem `SURPLUS_KEPT`). Nova migração só se o usuário pedir.
- (b) O estorno registrado no modal se perde se a página recarregar antes da validação.

**Pendente de aprovação:** mudança de contrato da API em `ValidateRequest` (`discards`, `read_reversals` e `password`). Não aprovada por esta revisão; segue o mesmo caminho da Q9A.

**Lista de revisões das specs:** em [Stock-Count, "Revisões pendentes após a Revisão 8"](../../specs/stock-count/README.md#revisões-pendentes-após-a-revisão-8-2026-12-06).

## Revisão 9 — fechamento das pendências da Revisão 8 (2026-12-06)

Origem `[U]`: respostas do usuário aos grupos 1 a 4 da lista de pendências da Revisão 8 (índice de [Stock-Count](../../specs/stock-count/README.md), seção "Pendentes de decisão do usuário").

| Nº | Decisão | Origem |
|----|---------|--------|
| 168 | Código digitado (aba "Digitar código" e a rota de etiqueta por código) é só do admin, com **guarda no backend**: `GET /inventory/labels/by-code` e o POST da contagem com `code`. Mudança de permissão; precisa de teste de 403 para o estoquista | [U] (1A) |
| 169 | "Ativos" para o chip "Fecha o ciclo" e o fechamento = insumos ativos **mais** inativos com saldo (regra 150). Já é o que `list_countable_item_ids` faz e o que decide `complete` e `covers_all` | [U] (2A) |
| 170 | Estorno da leitura não sobrevive a recarregar a página antes de validar. Risco aceito (D5). Fechado | [U] (3) |
| 171 | Descarte de etiqueta não encontrada grava linha **WASTE** pelo `inventory`, por função nova em `inventory/public.py`. Mudança em outro módulo | [U] (4A) |
| 172 | Contratos aprovados: `ValidateRequest` (`discards`, `read_reversals`, `password`), `closes_cycle` em `ExecutionListOut` e a função do `inventory` da 171 | [U] (5A) |
| 173 | Commit `371d4d3` (revisões das specs) mantido. A sessão de revisão foi instruída a não commitar e publicou; fica registrado | [U] (6A) |
| 174 | "Devolver pela contagem" em etiqueta usada achada: só para etiqueta que saiu por **contagem ou descarte** (confirma a 155). O diálogo muda conforme a origem; nos demais casos é só justificativa, e a correção é o estorno (D5). Sem frame novo: a implementação infere o diálogo | [U] (7B) |
| 175 | Sem custo médio, "Entrada na sobra" fica **desabilitada**; só "Manter o estoque atual". A validação não falha por custo (revisa o comportamento de `SURPLUS_WITHOUT_COST` na D6) | [U] (8A) |
| 176 | O chip "Fecha o ciclo" vem do backend como `closes_cycle`; o front não deriva da combinação de campos | [U] (9A) |
| 177 | Um texto só para QR danificado, em todas as telas: "Não conseguiu ler? Peça ao admin para ler esta etiqueta." | [U] (10A) |
| 178 | "Manter o estoque atual" é tratada na **Stock-Count 31** (concluída em 2026-12-07), que é dona da mudança na validação. A Stock-Count 16 não é reaberta | [U] (11A) |

**Nota:** as specs não foram alteradas nesta revisão. As mudanças de texto e de critério nas specs 16, 19, 20, 31 e 32 entram na implementação de cada uma.

## Revisão 10 — aprovações de 2026-12-06

Origem `[U]`: aprovações do usuário em 2026-12-06 sobre a Revisão 9 e as rodadas de design. Nesta revisão, só a Inventory 37 ganha nota (Revisão 2); as demais mudanças de texto e de código ficam para as sessões de implementação.

| Nº | Aprovação | Origem |
|----|-----------|--------|
| A1 | Revisão 9 (decisões 168 a 178) aprovada integralmente, inclusive a 172: contrato de `ValidateRequest` (`discards`, `read_reversals`, `password`) e `closes_cycle` em `ExecutionListOut`. Deixa de estar pendente de aprovação (ADR-003 e índice da Stock-Count) | [U] 2026-12-06 |
| A2 | Rodada 5 do design (correções da ADR-003, seção `1823:7192` no Figma) aprovada. As specs de frontend 10 a 15 (passos 10 a 15 do roteiro) podem ser revisadas com os frames aprovados | [U] 2026-12-06 |
| A3 | Troca do rótulo "Esperado" por "Estoque atual" aprovada nos frames aprovados das rodadas 1 a 4 e nas telas da rodada 5. **Pendente de execução no Figma**: será feita na sessão de revisão das specs de frontend, não na de documentos | [U] 2026-12-06 |
| A4 | Divergência da decisão 149 (Inventory 37, Revisão 1) resolvida pela opção (a): as seis chamadas de `ledger.append` datadas pelo fato ficam como estão, incluindo `items.change_base_unit` e `production_output.post_production_output`. A decisão 149 passa a ter essas duas exceções. Registrado na Inventory 37, Revisão 2 | [U] 2026-12-06 |
| A5 | Teste de contrato `tests/test_architecture.py`: as duas exceções passam a ser aceitas. A alteração do teste fica para uma sessão de código; nenhum `.py` foi alterado nesta revisão | [U] 2026-12-06 |

## Revisão 11 — pote não encontrado pode ser descartado (2026-12-31)

| Nº | Decisão | Origem |
|----|---------|--------|
| 205 | O pote (lote inteiro) não encontrado aceita "Descartada", como a porção: sai como perda (`waste`), pelo saldo do lote no momento da validação, e não como consumo. Revoga "Pote não encontrado nunca é 'Descartada'" (Stock-Count 31, Revisão 2; Stock-Count 16, Revisão 12). Implementada na [Stock-Count 63](../../specs/stock-count/completed/SPEC-63-POT-DISCARD-STOCK-COUNT.md) | [U] 2026-12-31 |
| 206 | As decisões da Conferência são salvas como rascunho no servidor, um por contagem, com versão; o rascunho não grava nada no estoque e o `validate` recalcula tudo. Reabre a opção B recusada na Stock-Count 16, Revisão 12 ([Stock-Count 64](../../specs/stock-count/completed/SPEC-64-REVIEW-DRAFT-STOCK-COUNT.md) e 65) | [U] 2026-12-31 |
