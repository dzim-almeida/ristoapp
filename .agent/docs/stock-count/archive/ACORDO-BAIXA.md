# Acordo — baixa de estoque por contagem

> **Arquivado em 2026-12-10.** Substituído pelo acordo da contagem e da etiqueta. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../SUMMARY.md); decisões: [ACORDO-CONTAGEM-E-ETIQUETA.md](../ACORDO-CONTAGEM-E-ETIQUETA.md).

> **Substituído (2026-11-30)** pelo [acordo da contagem e da etiqueta](../ACORDO-CONTAGEM-E-ETIQUETA.md), que diz quais decisões se mantêm (§3.1 e decisão 114). O resto fica como registro. **Não implementar por aqui.**

_Última atualização: 2026-11-30 · Status: **substituído** (decisões 38 a 80 aprovadas pelo usuário em 2026-11-30, as marcadas [P] em bloco, e substituídas no mesmo dia). Não implementado_

Registra o planejamento da série que tira das vendas a baixa do estoque. Premissas e alternativas: [ADR-001](adr/ADR-001-CONTAGEM-COMO-DONA-DA-BAIXA.md). Explicação passo a passo, com exemplos: [planejamento da baixa](PLANEJAMENTO-BAIXA.md).

**Numeração:** continua a do [acordo da Contagem](../ACORDO.md) (decisões 1 a 37). Este arquivo começa na **38**.

**Origem:** `[U]` confirmada pelo usuário na [análise](anexos/Analise_Baixa_de_Estoque_por_Contagem.md) ou na conversa de 2026-11-30; `[P]` proposta do agente, aceita em bloco pelo usuário em 2026-11-30. Valor **provisório** é constante fixa, a calibrar com o cliente.

---

## 1. Contexto

### 1.1. Material lido

| Material | Conteúdo |
|----------|----------|
| [Análise consolidada](anexos/Analise_Baixa_de_Estoque_por_Contagem.md) | Plano original e decisões das nove rodadas |
| [Acordo da Contagem](../ACORDO.md), acordos de [`operational`](../../operational/ACORDO.md) e [`production`](../../production/ACORDO.md), [ADR-001 de `sales`](../../sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md) | Decisões vigentes. Nos de `operational` e `production`, só as seções que a série toca |
| `rules/backend-architecture.md` §4 | Fronteiras e contratos públicos |
| Código | `inventory` (`model`, `movements`, `production_ledger`, `sales_ledger`, `reservations`, `separations`, `lots`, `count_reads`, `public`), `production` (`opening`, `closing`), `sales` (`model`, `planning`, `periods`, `status`), `stock_count` (`model`, `measurements`, `validation`, `movement_check`, `divergence`), `operational` (`actions`, rotas declaradas e protegidas), `recipes` (`production_recipes`) |

### 1.2. Fatos do sistema que moldaram as decisões

| # | Fato | Fonte |
|---|------|-------|
| F11 | A referência (saldo, custo e marcador) é da **abertura da rodada**, não da medição | `stock_count/database/model.py` (`StockCountRound`) |
| F12 | Validar aceita item movimentado só pelo id, sem dizer quando o movimento ocorreu | `stock_count/services/validation.py` |
| F13 | Duas contagens abertas podem conter o mesmo insumo: só há aviso | Acordo, decisão 21 |
| F14 | O livro tem só `created_at`, sem data do fato | `inventory/database/model.py` (`StockMovement`) |
| F15 | Linha com origem não é estornável pelo estorno manual; o estorno de um conjunto existe em `reverse_sale_posting` | `inventory/services/movements.py`; `sales_ledger.py` |
| F16 | Saldo positivo sempre tem custo médio (o código assume isso ao baixar) | `inventory/services/production_ledger.py` |
| F17 | A conclusão da OP consome **qualquer** separado válido do insumo, pela validade, sem saber por que foi separado | `inventory/services/lots.py` (`_outgoing_parts`, `consume_separated`) |
| F18 | A reserva guarda insumo, quantidade, `reference_id` e `reference_code` da OP | `inventory/database/model.py` (`StockReservation`) |
| F19 | O lançamento de vendas guarda o total de um período de até 92 dias, sem quebra por dia, e aceita sobreposição com aviso | `sales/constants.py`, `sales/services/periods.py` |
| F20 | O insumo é bruto (`raw`, com `is_resale` para revenda) ou semi-preparado | `inventory/database/model.py` (`InventoryItem`) |
| F21 | Não há painel de CMV: o dashboard é um placeholder e o CMV do código é o da ficha | `frontend/src/features/dashboard`, `recipes/costing.py` |
| F22 | A devolução de uma separação já consumida em parte exige declarar o lote inteiro | `inventory/services/separations.py` (`return_separated`) |
| F23 | O PIN existe só no dispositivo. No app, o autor é quem está logado | Acordo do `operational`, decisão 52 |

---

## 2. Decisões

### A. Livro-razão e CMV

| # | Decisão | Origem |
|---|---------|--------|
| 38 | **Tipos de linha novos.** `count_consumption` (só negativa) e `count_surplus` (só positiva), ambas com origem `stock_count`; `service_use` (uso do semi no serviço), com origem `service_withdrawal`. A perda da saída de serviço é `waste` com a mesma origem. Todas com referência ao documento, garantidas por `CHECK`, e o estorno usa `reversal`. O tipo `sale_consumption` fica no livro para os dados de demonstração antigos e nada novo o grava | [P] |
| 39 | **O que entra no CMV:** `count_consumption`, `service_use`, `waste` (sempre rotulada à parte) e Saída manual; `count_surplus` e os estornos dessas linhas descontam. **Fora:** linhas da OP que não são perda (virada e Entrada de produção), compra, saldo inicial. Ajuste manual aparece como "ajustes", fora do CMV | [U] a fórmula base, a Saída manual e o ajuste; [P] sobra e estorno |
| 40 | **O consumo pertence à data da validação.** O mês só fecha com uma contagem de fechamento dos insumos; a tela diz isso. Painel de CMV fica fora da série (F21) | [P] |
| 41 | **Custo.** O consumo sai pelo custo médio do momento da validação, sem mudar a média. A sobra entra pelo custo médio do momento; sem custo médio, a sobra não pode ser aceita e exige a Entrada (F16) | [P] |

### B. Medição

| # | Decisão | Origem |
|---|---------|--------|
| 42 | **Marco por item.** O primeiro salvamento da medição grava, na mesma transação, saldo, custo, marcador do livro, hora e o bruto em OP aberta (quantidade e códigos). A diferença passa a ser físico − saldo do marco. A referência da abertura da rodada fica só como histórico | [U] a regra; [P] o detalhe |
| 43 | **Movimento entre salvamentos do mesmo item.** Se o marcador mudou desde o marco, o salvamento responde `409 ITEM_MOVED_WHILE_MEASURING`, sem revelar saldo, e a tela pede para medir o item de novo (novo marco, parcelas zeradas). Recontagem sempre grava marco novo | [P] |
| 44 | **Contar no fechamento** é orientação na tela, não bloqueio. Uma contagem medida no dia D vale como fim do dia D | [U] |
| 45 | **Semi-preparado na contagem: só observa.** Continua contável, mostra a diferença e mantém "Ajustar estoque" (decisões 3 e 14). "Validar e baixar" grava só bruto e revenda | [U] |

### C. Validar e baixar

| # | Decisão | Origem |
|---|---------|--------|
| 46 | **A quantidade gravada** é físico − referência efetiva. Referência efetiva = saldo do marco + compras e lançamentos manuais declarados "antes da medição" − bruto declarado "já retirado para OP". Negativa grava `count_consumption`; positiva, `count_surplus`; zero não grava linha | [P] |
| 47 | **Linha gravada depois do marco,** por tipo: lançamento manual (Entrada, Saída, Perda, Ajuste) → o admin diz **antes** ou **depois** da medição; linha da OP → depois, sem pergunta (a retirada é coberta pela 48); linha de **outra contagem** ou **estorno** de qualquer linha → recontagem obrigatória. Substitui o aceite por id da decisão 6 | [U] a regra; [P] o detalhe por tipo |
| 48 | **Bruto em OP aberta no marco.** Se havia reserva e falta físico, o admin confirma quanto da falta já tinha sido retirado para a OP: de 0 até o menor entre a falta e o reservado. Vem preenchido com esse máximo, porque errar para mais só adia o consumo à contagem seguinte, e errar para menos gera sobra. A confirmação é obrigatória. Se o saldo final não cobrir a reserva, a tela avisa que a OP vai bloquear | [U] tratar a reserva; [P] a regra |
| 49 | **Sobra acima da tolerância é pendência obrigatória:** lançar a compra (Entrada depois do início da contagem, declarada "antes"), recontar, excluir o item com justificativa, ou aceitar sem explicação, com justificativa e marcação nos relatórios. Erro de contagem só se resolve recontando | [U] |
| 50 | **Tolerância:** 1% do saldo do marco, com piso de 5 g ou ml; zero para unidade. Provisório, gravada em cada contagem. Sobra dentro dela grava com a etiqueta "dentro da tolerância" | [U] |
| 51 | **Atestado de compras** obrigatório em toda validação: "Todas as compras da janela estão lançadas", na trilha com quem e quando | [U] |
| 52 | **Transação única.** Trava a execução, depois os insumos em ordem de id; relê os marcadores com tudo travado; grava todas as linhas ou nenhuma. Pendência nova responde `409` com a lista. Linha que deixaria saldo negativo exige recontagem do item | [P] |
| 53 | **Só o admin valida** (decisão 13). Insumo inativo também grava, como na OP. A causa da divergência (decisão 34) perde os códigos que viraram pendência: "Entrada não lançada" e "Erro de contagem" | [P] |
| 54 | **Base da primeira contagem:** o saldo inicial do insumo. Sem contagem de implantação | [U] |
| 55 | **"Contado há X dias"** em cada insumo e na Visão Geral, pela coluna `last_counted_at`, gravada pela validação (inclusive com diferença zero). Cor: normal até 7 dias, âmbar até 14, vermelho depois. Provisório. Substitui o aviso de vendas atrasadas (decisão 4) | [U] |

### D. Estorno da contagem

| # | Decisão | Origem |
|---|---------|--------|
| 56 | **Estorno da contagem inteira**, só pelo admin, com senha e justificativa. Grava um `reversal` por linha, com a média refeita sem o conjunto, no padrão de `reverse_sale_posting`. A contagem continua Concluída e imutável, com a marca "Estornada" e o evento na trilha | [U] a regra; [P] o detalhe |
| 57 | **Recusa** se outra contagem posterior gravou para algum dos insumos (`COUNT_SUPERSEDED`, com a lista) ou se desfazer uma sobra deixaria saldo negativo. `last_counted_at` volta à contagem anterior não estornada | [P] |
| 58 | **Contagem corretiva** (decisão 31) continua e também baixa. Para erro de digitação já baixado, a tela recomenda estornar antes | [P] |

### E. Vendas analíticas

| # | Decisão | Origem |
|---|---------|--------|
| 59 | **O `sales` não grava no livro.** Importação, pareamento, conferência e período ficam. Saem a baixa, a cobertura por saldo, as divergências e a resolução. Cancelar um lançamento pede só justificativa, porque não mexe no estoque | [U] não gravar; [P] cancelamento sem senha |
| 60 | **Consumo gravado por lançamento**, com a ficha do dia da confirmação (a coluna `requested` de hoje), sem recalcular quando a ficha muda | [P] |
| 61 | **Leitura pública:** consumo esperado por insumo, dias cobertos e dias faltantes numa janela de datas. Só conta lançamento **inteiro** dentro da janela; se um lançamento cruza a borda ou falta dia, o insumo fica "sem comparação", com o motivo (F19). Lançamentos sobrepostos somam e levam aviso | [U] sem comparação com dia faltante; [P] lançamento cruzando a borda |
| 62 | **Janela:** dos dias seguintes à contagem anterior do insumo até o dia do marco, no fuso da decisão 9. O `sales` usa datas em UTC para "hoje" (F6), o que não afeta as datas de período digitadas | [P] |

### F. Saída de serviço do semi-preparado

| # | Decisão | Origem |
|---|---------|--------|
| 63 | **Finalidade na separação:** `production` (padrão, o fluxo de hoje) ou `service`. A OP só consome a primeira (F17). A devolução vale para as duas | [P] |
| 64 | **Saída de serviço:** cabeçalho com autor, aparelho, hora, destino e situação (`open`, `confirmed`, `returned`, `reversed`). Ler o QR acrescenta a porção, que fica separada com finalidade `service`. Nada é gravado no livro até a confirmação. A porção só pode estar em uma saída aberta, regra que a separação já garante | [U] a saída por QR com confirmação única; [P] a estrutura |
| 65 | **Destinos: uso ou perda**, um por saída. Perda exige causa da lista da produção (Queima, Contaminação, Erro de Pesagem, Outro). O destino "produção" não existe aqui: continua sendo a separação comum, consumida pela OP | [U] os destinos e a lista; [P] a divisão |
| 66 | **Quantidade:** porção sai inteira; lote inteiro e "sem lote" saem por quantidade. O que sobra separado volta pela devolução existente (F22) | [P] |
| 67 | **Quem confirma.** No dispositivo: quem abre declara o nome sem PIN, e o PIN da confirmação é o **desse mesmo** cozinheiro. No app: o usuário logado, sem PIN (F23). Admin e estoquista também podem | [U] no dispositivo; [P] no app |
| 68 | **Validade:** lote que venceu com a saída aberta não confirma como uso, só como perda | [P] |
| 69 | **Vencida em 12 horas** (provisório), calculada na leitura. Vai para a lista do admin, que confirma como uso, confirma como perda ou devolve | [U] |
| 70 | **Estorno da saída inteira** pelo admin, com senha, voltando aos mesmos lotes como guardado. O estorno pelo próprio cozinheiro vem na segunda entrega (decisão 78) | [P] |
| 71 | **Código** `SD-` + 8 caracteres do id, como o `MV-` das Movimentações, sem contador | [P] |

### G. Análise

| # | Decisão | Origem |
|---|---------|--------|
| 72 | **Classes de insumo,** pela ficha: só em sub-receita (julgado sem vendas), uso direto em prato final, e revenda. Insumo nos dois usos é uso direto | [U] as classes; [P] o empate |
| 73 | **Variação contra o esperado** na conferência e no resultado, calculada na leitura: verde até 5%, âmbar até 15%, vermelho acima. Provisório. Substitui a acuracidade da decisão 29 para bruto e revenda; semi mantém a atual | [U] as faixas; [P] o semi |
| 74 | **Tela "Análise de consumo"**, só admin, só leitura, uma janela entre contagens, com o conteúdo da análise §5. A diferença é "consumo explicado pelas vendas" e o resto é pista, nunca furto confirmado | [U] |
| 75 | **Sem vendas importadas**, só a classe "só em sub-receita" é julgada, e a tela diz o que ficou sem explicação | [U] |

### H. Módulos e entrega

| # | Decisão | Origem |
|---|---------|--------|
| 76 | **Dependências novas:** `stock_count` → `sales` (esperado) e `stock_count` → `recipes` (classes), só por `public.py`, sem ciclo. O bruto em OP aberta vem do `inventory` (`get_committed_stock`, sobre as reservas), sem depender de `production` | [P] |
| 77 | **Série única:** uma branch, um commit por spec, um PR para a `develop`. O `sales` para de gravar e a contagem passa a gravar no mesmo PR | [U] |
| 78 | **Segunda entrega, em acordo próprio:** cozinheiro sem ver estoque, aba de movimentações próprias, estorno das próprias baixas, perda do bruto declarada com PIN e perda por pessoa na análise | [U] |
| 79 | **OP sem mudança**, salvo consumir só o separado com finalidade `production`. Continuam a reserva, o bloqueio, o custo real e o selo de rendimento baixo. Selo de rendimento alto fica fora | [U] |
| 80 | **Insumos caros em rotina diária** é orientação de uso: rotinas e grupos já permitem, sem código | [U] |

---

## 3. Consequências

| Decisões | O que muda |
|----------|------------|
| 38, 41, 52 | Migração do `inventory` (tipos, origens, `CHECK`s); funções de contrato para gravar e estornar a contagem |
| 42, 43, 47 | Colunas do marco na rodada; salvamento da medição passa a ler o livro na mesma transação |
| 46 a 53 | Corpo novo da validação; a tela de conferência ganha o painel de pendências |
| 59 a 61 | Migração do `sales` (colunas de baixa e divergência); telas de divergência e estorno com senha saem |
| 63 a 71 | Coluna de finalidade e tabela da saída de serviço; leituras de separado passam a filtrar por finalidade; rotas do dispositivo com PIN |
| 55 | Coluna `last_counted_at` no insumo |

**Decisões vigentes revistas** (notas aplicadas nos documentos de origem em 2026-11-30):

| Documento | Decisão | Revisão |
|-----------|---------|---------|
| Contagem | 1 | A Contagem escreve no livro ao validar bruto e revenda |
| Contagem | 3 e 14 | "Ajustar estoque" fica só para o semi-preparado |
| Contagem | 4 | Sai o aviso de vendas atrasadas (55) |
| Contagem | 6 | O aceite por id vira a regra por tipo de linha (47) |
| Contagem | 7 | Continua imutável; ganha o estorno (56) |
| Contagem | 21 | Segue sem bloqueio; a segunda contagem do mesmo insumo exige recontagem (47) |
| Contagem | 29 | Acuracidade vira variação para bruto e revenda (73) |
| Contagem | 34 | Dois códigos de causa saem (53) |
| Operacional | 28, 42, 43, 46 | Entra a saída de serviço com lista pendente e PIN. A separação para a OP não muda |
| Vendas | ADR-001 | O lançamento deixa de baixar |

**Exemplos que os testes devem cobrir:**

1. Livro 10 kg, físico 7 kg em CT-1 e CT-2. CT-1 grava −3. CT-2 exige recontagem; nunca grava −3 de novo.
2. Marco 10, físico 7, Entrada de 5 depois do marco. "Depois": grava −3 (saldo final 12). "Antes": grava −8 (saldo final 7).
3. Marco 10, físico 7, reserva 5. "Já retirado 3": não grava; a OP conclui e leva a 5. "Nada retirado": grava −3 e avisa se a OP vai bloquear.
4. Porção separada para serviço; a OP do mesmo insumo conclui. A porção continua na saída de serviço.

## 4. Endpoints e códigos de erro

Preliminares: as specs fixam os corpos.

| Recurso | Rotas | Quem |
|---------|-------|------|
| Contagem | `GET /stock-count/executions/{id}/pendings`; `POST .../validate` (corpo novo); `POST .../reversal` | Admin |
| Análise | `GET /stock-count/analysis` | Admin |
| Saída de serviço | `POST /inventory/service-withdrawals`; `GET` (lista e detalhe); `POST .../{id}/portions`, `/confirm`, `/return`, `/reversal` | Todos os papéis; estorno e vencidas, só admin |
| Dispositivo | Abrir, ler e devolver (declarado) e confirmar (PIN), em `/api/v1/operational/inventory/service-withdrawals` | Dispositivo |

Erros novos: `ITEM_MOVED_WHILE_MEASURING`, `VALIDATION_PENDINGS`, `PURCHASES_NOT_ATTESTED`, `COUNT_BALANCE_NEGATIVE`, `SURPLUS_WITHOUT_COST`, `COUNT_ALREADY_REVERSED`, `COUNT_SUPERSEDED`, `WITHDRAWAL_NOT_OPEN`, `WITHDRAWAL_EMPTY`, `WITHDRAWAL_OPERATOR_MISMATCH`, `WITHDRAWAL_LOT_EXPIRED`.

## 5. Mapeamento das specs

Proposta de 17 specs. A numeração continua a de cada módulo.

| Ordem | Spec | Camada | Conteúdo | Decisões | Depende de |
|-------|------|--------|----------|----------|------------|
| 1 | Inventory 28 | Backend | Tipos e origens, `last_counted_at`, `get_committed_stock`, gravar e estornar contagem | 38, 41, 52, 55, 56, 76 | — |
| 2 | Inventory 29 | Backend | Finalidade na separação e saída de serviço, com estorno e vencimento | 63 a 71, 79 | 1 |
| 3 | Sales 20 | Backend | Sem escrita no livro; leitura do consumo esperado | 59 a 62 | — |
| 4 | Tech-spec 17 | Backend | Leitura da classe do insumo | 72 | — |
| 5 | Stock-Count 15 | Backend | Marco por item | 42, 43 | 1 |
| 6 | Stock-Count 16 | Backend | Pendências e "Validar e baixar" | 45 a 55 | 5 |
| 7 | Stock-Count 17 | Backend | Estorno da contagem | 56 a 58 | 6 |
| 8 | Stock-Count 18 | Backend | Variação e análise | 72 a 75 | 3, 4, 6 |
| 9 | Operational 09 | Backend | Saída de serviço no dispositivo | 64 a 69 | 2 |
| 10 | Transactions 20 | Frontend | Rótulos dos tipos novos, filtros e atalho de Entrada | 38, 49 | 1 |
| 11 | Inventory 30 | Frontend | Saída de serviço no app, vencidas e "contado há X dias" | 55, 63 a 71 | 2 |
| 12 | Sales 21 | Frontend | Telas sem baixa nem divergência | 59 | 3 |
| 13 | Stock-Count 19 | Frontend | Medição (marco) e conferência com pendências | 42 a 55 | 6 |
| 14 | Stock-Count 20 | Frontend | Resultado, variação e estorno | 45, 56 a 58, 73 | 7, 8 |
| 15 | Stock-Count 21 | Frontend | Tela de análise | 74, 75 | 8 |
| 16 | Operational 10 | Frontend | Saída de serviço no dispositivo | 64 a 69 | 9 |
| 17 | Stock-Count 22 | Seed e docs | Seed de demonstração e documentação dos módulos | — | Todas |

As specs 11, 13, 14, 15 e 16 têm tela nova e pedem **sessão de Figma antes**. O backend pode começar sem ela.

## 6. Pontos pendentes

| # | Ponto | Situação |
|---|-------|----------|
| ~~P10~~ | Não bloquear a produção foi exigência do cliente? | **Não** (usuário, 2026-11-30). A OP fica como está (79) e o gatilho da ADR §6 não se aplica hoje |
| ~~P11~~ | Semi-preparado na contagem só observa (45) | Aceito (2026-11-30) |
| ~~P12~~ | Cozinheiro e perda do bruto em segunda entrega (78) | Aceito (2026-11-30) |
| ~~P13~~ | Na primeira entrega, só o admin estorna uma saída de serviço (70) | Aceito (2026-11-30), depois de explicado o termo |
| ~~P14~~ | Saída manual entra no CMV e ajuste manual não (39) | Aceito (2026-11-30) |
| ~~P14.1~~ | Selo de rendimento alto da OP fora da série (79) | Aceito (2026-11-30) |
| ~~P15~~ | Valores provisórios (50, 55, 69, 73) | Aceitos como provisórios (2026-11-30); calibrar com o cliente antes da produção |
| ~~P16~~ | Demais decisões [P] | Aceitas em bloco (2026-11-30) |
| **P17** | O período das vendas precisa caber entre duas contagens para haver comparação (61) | Confirmar com o cliente o ritmo de importação; não bloqueia as specs |

## 7. Fora do escopo (registrado)

- **Evolução para o plano da análise** (OP sem reserva nem bloqueio, sacola com destino produção, falta de OP): gatilhos e caminho na [ADR-001](adr/ADR-001-CONTAGEM-COMO-DONA-DA-BAIXA.md) §6.
- Painel de CMV, tendência entre contagens, saldo estimado, contagem do semi por QR, resolução em lote, tolerância e faixas configuráveis, ponto de corte da contagem, aprovação de perda por valor, importação de compras por XML.
- Data do fato no livro-razão (F14): a pergunta "antes ou depois" (47) resolve o caso da contagem.
