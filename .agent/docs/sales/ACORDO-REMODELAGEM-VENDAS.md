# Acordo — remodelagem das telas de vendas

_Última atualização: 2026-12-31 · Status: **fechado**. As correções do relatório de validação, o fluxo em uma página e as cinco recomendações da §6 (P1 a P5) foram aprovados pelo usuário em 2026-12-31. Os detalhes marcados [P] seguem como nas specs. Implementado e verificado no navegador em 2026-12-31._

As telas de vendas gravam número errado em alguns arquivos, sem avisar, e pedem quatro páginas para uma tarefa semanal. Esta série corrige primeiro os números e depois refaz o lançamento numa página só, no padrão da importação de fichas.

**Numeração:** começa na **229**, depois da 228 do [acordo das vendas e do CMV](./ACORDO-VENDAS-E-CMV.md). As decisões 1 a 36 do [acordo de vendas](./ACORDO.md) são citadas como "Vendas 18". **Origem:** `[U]` aprovada pelo usuário; `[P]` proposta do agente. Junto da origem, L1 a L8, F1 a F9, D1 e O1 são os achados do relatório de validação; "fato F1" é da §1.2.

---

## 1. Contexto

### 1.1. Material lido

Relatório de validação das telas de vendas (sessão de 2026-12-31), acordos e ADRs de vendas, specs de vendas 02 a 29, [ADR-005 da nomenclatura](../inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md), [Tech-spec 29](../../specs/tech-spec/completed/SPEC-29-FRONT-IMPORT-TECH-SPEC.md) e o código dela, código de `sales` e a leitura das vendas no `stock_count`, no commit `1e3871af` da `feat/sales-cmv`. Vendas e fichas foram vistas lado a lado no Storybook, em 1280 e 390 px. **A importação de insumos não é referência** (usuário).

### 1.2. Fatos conferidos

`BE` = `backend/src/modules/sales`, `FE` = `frontend/src/features/sales`. "Medido" = rodado em teste descartável ou no Storybook.

| # | Fato | Fonte |
|---|------|-------|
| F1 | Texto `1.200` vira 1,2. `R$ 49,00` e `2.058,00` ficam sem valor, sem aviso. Quantidade `1.050,00` vai para as linhas não lidas | `BE/services/importing.py` (`parse_number`), medido |
| F2 | "Valor" é sempre preço unitário. Sem coluna de total, R$ 2.058,00 × 42 vira R$ 86.436,00 | `BE/constants.py` (`COLUMN_SYNONYMS`), medido |
| F3 | Um produto de R$ 10,00 e outro sem valor: cobertura de 100% e R$ 10,00 como faturamento completo | `BE/services/pairing.py` (`coverage_of`), `services/expected.py` (`_summary`), medido |
| F4 | A amostra do caixa tem 169 produtos: **15 sem valor nenhum** (quase todos do rodízio), 5 de R$ 0,01, e nenhum número ambíguo. Tem `valor` e `total` separados | `backend/tests/modules/sales/sales_sample.py`, medido |
| F5 | Valor negativo passa na leitura e derruba o passo seguinte com `422`: `SaleMoney` exige zero ou mais | `importing.py`, `BE/schemas/links.py` |
| F6 | "Lançadas até" é só o maior `period_end`; buraco no meio não aparece | `BE/database/repository.py` (`posting_status_figures`) |
| F7 | O ano do código, o mês dos cartões e o atraso usam UTC; o período aceita amanhã. Só os dias sem vendas usam o dia operacional | `confirming.py`, `history.py`, `status.py`, `periods.py`, `closed_days.py` |
| F8 | Cabeçalho desconhecido é recusado, e a escolha de colunas só existe depois de um arquivo aceito | `FE/views/NewPostingView.vue` |
| F9 | A API já devolve `products` no detalhe e `total_revenue` no envio; nenhuma tela mostra | `FE/schemas/review.schema.ts`, `import.schema.ts` |
| F10 | Em 390 px, a tabela do pareamento tem 957 px num cartão de 292, e a do histórico 831: as ações e a situação ficam fora da tela | Storybook, medido |
| F11 | `shared` já tem o `ImportFileUpload`, quase igual ao envio das fichas, com CSV, `.xlsx` e limite de linhas. Usado por insumos e movimentações | `frontend/src/shared/components/ImportFileUpload/` |
| F12 | A conferência exige todos os produtos ligados (`409 PRODUCT_NOT_LINKED`) | `BE/services/planning.py` (`_file_products`) |
| F13 | O backend recusa campo desconhecido no corpo. Na URL, recusa nas rotas com schema de query (a lista e o resumo do histórico) e ignora nas outras (a conferência); os schemas do frontend ignoram campo desconhecido e recusam valor novo num `enum` | Medido; `FE/schemas/` |

### 1.3. Achados que mudaram depois de conferidos

| Achado | O que se viu |
|--------|--------------|
| O1, lembrete de atraso | **Não é defeito.** A saída do aviso do Estoque foi decidida em 2026-12-03 ([Inventory 26](../../specs/inventory/completed/SPEC-26-FRONT-STALE-BALANCE-INVENTORY.md), Revisão 2). O erro é do `SUMMARY.md`, que ainda o cita. Além disso, o texto do `StaleBalanceReminder` ("o saldo pode estar desatualizado") ficou falso: venda não baixa estoque (223). Ver P3 |
| Extrair o envio das fichas para `shared` | **Desnecessário:** o componente já existe (F11). Basta acrescentar espaços opcionais; as fichas não são tocadas |
| L6, insumo sem custo | A conferência já recebe `unit_cost` nulo: o aviso é só de tela. O detalhe não recebe, e usa o valor zerado (254) |

Os demais se sustentaram no código.

---

## 2. Decisões

### 2.1. Grupo A — números certos (urgente)

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 229 | A leitura aceita `R$`, espaços e separador de milhar, no padrão brasileiro: `R$ 2.058,00` é 2058 | [U] L1 | Vendas 18 |
| 230 | **Número ambíguo** (`1.200` como texto): o arquivo decide. Se outra célula de quantidade ou valor mostra a vírgula decimal, o ponto é milhar (1200); se mostra o ponto decimal, é 1,2. Sem pista, ou com pistas contrárias, o sistema **não adivinha**: a quantidade vai para as linhas não lidas e o valor fica "não lido", com o texto da célula à vista. Valor negativo também é "não lido" | [U] recusar o ambíguo; [P] a pista pelo arquivo e o negativo | Vendas 18 |
| 231 | Coluna "Valor" sem coluna de total: a tela pergunta **"por unidade ou total?"**, com um produto do arquivo e o faturamento que cada resposta daria. A escolha fica salva e aparece no resumo das colunas | [U] L2 | Vendas 19 |
| 232 | A pergunta só aparece se o cabeçalho é ambíguo (`valor`, `valores`, `vlr`), não há coluna de total e há produto com quantidade diferente de 1. Colunas salvas antes desta série perguntam uma vez. O relatório atual do usuário tem `valor` e `total`: nunca pergunta | [P], decorre da 231 | Vendas 19 |
| 233 | Sem resposta, o arquivo fica **sem faturamento** e o lançamento não segue. A conta nunca é feita pelo palpite | [P] | — |
| 234 | Se **parte** dos produtos não tem valor, a soma não vale como faturamento até o admin confirmar. O lançamento não é impedido. Sem a confirmação, não há CMV % desses dias | [U] L3 | Reforça a 218 |
| 235 | Conta como "sem valor" o produto sem preço e sem total, ou com valor não lido. R$ 0,01 e R$ 0,00 escritos no arquivo **são valor**. Vale também para produto em "Ignorar", porque o faturamento é do relatório inteiro (221) | [P] | — |
| 236 | A confirmação grava autor e hora no lançamento. Os produtos **em branco** confirmados ao lançar ficam marcados na ligação como "vendido sem valor" e não perguntam de novo. Valor **não lido** pergunta sempre. Desfazer a ligação apaga a marca | [U] P1 | — |
| 237 | Lançamentos que já existem com parte dos produtos sem valor ficam **a confirmar**, uma vez cada, no detalhe. Nenhum número muda sozinho. Faturamento multiplicado por engano (fato F2) não dá para detectar: o histórico passa a mostrar o valor, e o admin cancela e lança de novo o que estiver errado | [U] P2 | — |
| 238 | O **faturamento em R$** aparece no envio, na conferência, no resultado, no detalhe e no histórico, com "Confira com o total do caixa" no envio | [U] D1 | — |
| 239 | O CMV ganha o motivo "faturamento a confirmar", com o código do lançamento | [P], decorre da 234 | — |

### 2.2. Grupo B — uma página

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 240 | O lançamento é **uma página**: enviar, conferir e ver o resultado, no padrão da importação de fichas. Saem o pareamento e a conferência como telas, e a barra de etapas | [U] | Vendas 33, 34 |
| 241 | O endereço é `/vendas/novo`. `/vendas/novo/pareamento` e `/vendas/novo/conferencia` levam a ele. `?modo=manual` continua, e `?de=` e `?ate=` preenchem o período | [P] | Vendas 33 |
| 242 | As colunas só aparecem quando o sistema não reconhece alguma ou tem dúvida no "Valor", **inclusive em arquivo recusado** por falta de coluna | [U] F1 | Vendas 19 |
| 243 | Cartões: faturamento lido, produtos prontos, produtos a ligar, ignorados | [U] | Vendas 34 |
| 244 | Uma tabela com duas abas: "Produtos vendidos" e "Consumo esperado", esta do insumo mais caro para o mais barato, com a % do total | [U] D1 | Sales 05 (ordem por nome) |
| 245 | Barra fixa com período, total e pendências, e o botão **"Lançar vendas"** | [U] | — |
| 246 | "Lançar vendas" grava direto, **sem diálogo**: a barra já mostra o que vai entrar, e o lançamento pode ser cancelado. Nas fichas há diálogo porque lá não há volta | [U] P4 | — |
| 247 | O resultado aparece na mesma página: o que foi lançado, o que ficou pendente e o link para o lançamento | [U] | Vendas 34 |
| 248 | Trocar entre arquivo e manual **não apaga nada**. "Cancelar" pergunta se houver arquivo lido ou item digitado | [U] F5 | Sales 13 D5 |
| 249 | O consumo esperado é calculado também com produtos a ligar: conta os prontos e diz quantos faltam | [P], decorre da 244 (fato F12) | Sales 05 |
| 250 | O módulo inteiro usa o **dia operacional** (vira às 4 h em São Paulo): ano do código, mês, atraso, período e telas. O período vai até hoje, não mais até amanhã | [U] L8 | Vendas 22 |
| 251 | O período sugerido pula os dias marcados sem vendas nas pontas e **não existe** quando está tudo lançado até ontem | [U] L5 | Vendas 22 |
| 252 | A sugestão procura também nos **itens de revenda**. No empate, vale o prato. "Aceitar todas" inclui os de confiança alta | [U] L7; [P] o empate | Vendas 26 |
| 253 | Produto com o nome de uma ficha inativa diz isso no lugar de "Sem sugestão", com link para a ficha | [U] F7 | — |
| 254 | Insumo sem custo mostra "Sem custo" no lugar de R$ 0,00, e a conferência avisa quantos são. No detalhe, vale para o insumo com valor gravado zero, sem coluna nova | [U] L6; [P] o detalhe | — |
| 255 | Com todos os produtos ignorados, a barra diz que não há o que lançar e o botão fica desligado | [U] F8 | — |
| 256 | Abaixo de 640 px, produtos, consumo e histórico viram cartões, com todas as ações | [U] D1 | — |
| 257 | Componentes da casa: `ImportFileUpload`, `BaseActionBar`, `BaseTextarea`, `BaseSkeleton`. A barra de cobertura, que iria para `BaseProgress`, sai junto com a tela de pareamento. As cores do diálogo de frequência ficam neutras | [U] | Sales 10, Revisão 4 |
| 258 | **Nomes** da §2.4 em todas as telas e mensagens de Vendas, e o da cobertura também na Contagem | [U] | ADR-005 §2.1 e §2.2, só para Vendas |
| 259 | Os textos não prometem mais a comparação com a contagem, hoje desligada. Dizem o que vale hoje **e** continua verdade depois de religar, para não mudar duas vezes | [U] F6; [P] a forma | Sales 21, 29 |

### 2.3. Grupo C — histórico e detalhe

| # | Decisão | Origem | Revisa |
|---|---------|--------|--------|
| 260 | O detalhe mostra os **produtos vendidos**, em aba ao lado do consumo esperado | [U] F2 | Vendas 34 |
| 261 | O filtro de período usa a **data das vendas**: entra o lançamento com algum dia no período | [U] F3 | Sales 10 §8 |
| 262 | Os cartões do histórico usam todos o **mesmo recorte**, o do filtro de período, e dizem qual é | [U] F4 | Sales 08, 10 |
| 263 | A busca acha também produto vendido e quem lançou | [U] F9 | Sales 08 |
| 264 | Os **dias faltantes** aparecem no histórico, em intervalos, com "Lançar" e "Marcar sem vendas" | [U] L4 | Vendas 30 |
| 265 | Dias faltantes: do primeiro lançamento até o último dia lançado, nos últimos **90 dias**. O que vem depois é o atraso, que passa a descontar os dias marcados. Só o admin vê | [P] | Vendas 30 |
| 266 | O lembrete de atraso continua só em Vendas. Saem de `shared` os componentes `StaleBalance*`, sem uso e com texto falso | [U] P3 | UI-14 |
| 267 | O filtro "Vendas" de Movimentações vira "Vendas (antigas)": os registros antigos existem, e novos não entram | [P] | Transactions 17 |
| 268 | `seed_count_and_label.py` volta a rodar: categoria de ficha sem grupo, rotas removidas na Stock-Count 53 e contagem sem nome | [U] | — |

### 2.4. Nomes

| Hoje | Passa a ser | Onde |
|------|-------------|------|
| Receita, valor de venda, total vendido, "Valor total vendido" | **Faturamento** | Telas de Vendas. Coluna do arquivo continua "Valor unitário" e "Total" |
| Cobertura, cobertura da receita | **Faturamento com ficha ou revenda** | Vendas e Contagem. Em espaço curto: "com ficha ou revenda" |
| Efeito no estoque | **Consumo esperado** | Vendas |
| Nada foi baixado | **Nada foi gravado** | Vendas |
| Bruto (filtro de tipo) | **Comprado** | Vendas |
| Pareamento, parear, vínculo | **Ligar produtos**, **ligação** | Vendas |
| Pareados, Pendentes | **Ligados**, **A ligar** | Vendas |
| Ritmo de lançamento | **Frequência de lançamento** | Vendas |
| Linhas ignoradas | **Linhas não lidas** | Vendas ("Ignorados" fica só para produto) |
| Estornado (mensagem da API) | **Cancelado** | `BE/errors.py` |
| Itens adicionados | **Itens vendidos** | Registro manual |
| `1 item(ns)` | Plural correto | Todas |

"Receita" continua proibido para ficha (ADR-005) e deixa de ser usado para faturamento.

### 2.5. Regras da série

| # | Decisão | Origem |
|---|---------|--------|
| 269 | Tudo é só do admin; a empresa vem do `SecurityContext`; dado de outra empresa responde `404`. Toda spec de backend testa permissão, isolamento, cancelamento e disputa, no que se aplicar | [P], mantém 220 e 227 |
| 270 | **Ordem A, B, C.** Cada grupo vai ao ar sozinho. O grupo A usa as telas de hoje, e os componentes dele entram na página nova | [U] |

---

## 3. Consequências

- **Rotina:** com os produtos ligados, enviar, conferir o total e lançar. Sem perguntas repetidas: colunas, "por unidade ou total" e "vendido sem valor" ficam salvos.
- **Dados:** seis colunas novas, nenhuma tabela. O faturamento gravado não muda. Vendas seguem sem baixar estoque (223).
- **Relatório semanal com rodízio:** os 15 produtos sem valor são confirmados na primeira vez; depois, só produto novo pergunta.
- **CMV %:** com a leitura ainda desligada (Stock-Count 62), nada muda na Contagem até religar. Aí, lançamento a confirmar mostra o motivo.
- **Sem ADR:** nenhuma premissa de arquitetura muda. O rascunho continua só na memória e o arquivo continua não guardado (ADR-002).

## 4. Endpoints e códigos de erro

Prefixo `/api/v1/sales`, só admin. Os corpos estão nas specs.

| Método e rota | Mudança | Spec |
|---------------|---------|------|
| `POST /imports` | Pergunta do "Valor", valores não lidos, texto da linha não lida, `value_confirmed` no formulário | Sales 30 |
| `POST /postings` e `/preview` | `value_confirmed` no corpo, produtos sem valor na resposta | Sales 31 |
| `POST /postings/{posting_id}/value-confirmation` | **Nova.** Confirma o faturamento depois | Sales 31 |
| `GET /postings`, `/postings/{posting_id}` | Faturamento e situação dele | Sales 31 |
| `POST /links/resolve`, `/accept-suggestions` | Sugestão de item de revenda; ficha inativa parecida | Sales 34 |
| `POST /postings/preview?partial=true` | Consumo com produtos a ligar | Sales 35 |
| `GET /postings`, `/postings/summary` | `sales_from` e `sales_to`; busca por produto e pessoa; cartões num recorte só | Sales 39 |
| `GET /missing-days` | **Nova.** Dias faltantes | Sales 40 |

| Código | Quando |
|--------|--------|
| `422 IMPORT_NUMBERS_AMBIGUOUS` | Nenhuma linha pôde ser lida porque as quantidades são ambíguas |
| `422 PERIOD_INVALID` | Também com fim depois de hoje (antes, amanhã) |

## 5. Mapeamento das specs

Branch `feat/sales-remodel`. Ordem, cuidados, deploy e verificação no [roteiro](../../specs/sales/ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md).

| Ordem | Spec | Camada | Conteúdo | Decisões | Depende de |
|-------|------|--------|----------|----------|------------|
| A1 | [Sales 30](../../specs/sales/completed/SPEC-30-NUMBERS-VALUE-QUESTION-SALES.md) | Backend + migração | Números e pergunta do "Valor" | 229 a 233 | — |
| A2 | [Sales 31](../../specs/sales/completed/SPEC-31-INCOMPLETE-REVENUE-SALES.md) | Backend + migração | Faturamento incompleto | 234 a 238 | A1 |
| A3 | [Stock-Count 68](../../specs/stock-count/completed/SPEC-68-INCOMPLETE-REVENUE-REASON-STOCK-COUNT.md) | Backend | Motivo no CMV | 239 | A2 |
| A4 | [Sales 32](../../specs/sales/completed/SPEC-32-FRONT-READ-REVENUE-SALES.md) | Frontend | Pergunta, valores e faturamento nas telas de hoje | 229 a 238 | A1, A2 |
| A5 | [Stock-Count 69](../../specs/stock-count/completed/SPEC-69-FRONT-REVENUE-LABELS-STOCK-COUNT.md) | Frontend | Texto do motivo e nome da cobertura | 239, 258 | A3 |
| B1 | [Sales 33](../../specs/sales/completed/SPEC-33-OPERATIONAL-DAY-SALES.md) | Backend | Dia operacional | 250 | — |
| B2 | [Sales 34](../../specs/sales/completed/SPEC-34-RESALE-SUGGESTIONS-SALES.md) | Backend | Sugestão de revenda e ficha inativa | 252, 253 | A4 no ar |
| B3 | [Sales 35](../../specs/sales/completed/SPEC-35-PARTIAL-PREVIEW-COLUMNS-SALES.md) | Backend | Consumo com pendências; colunas reconhecidas no erro | 242, 249 | A2 |
| B4 | [UI 21](../../specs/components/completed/SPEC-21-IMPORT-FILE-UPLOAD-SLOTS-UI.md) | Frontend | Espaços opcionais no `ImportFileUpload` | 257 | — |
| B5 | [Sales 36](../../specs/sales/completed/SPEC-36-FRONT-PRODUCTS-CONSUMPTION-TABLES-SALES.md) | Frontend | Tabelas de produtos e de consumo, com cartões | 244, 252 a 254, 256, 258 | A4, B2 |
| B6 | [Sales 37](../../specs/sales/completed/SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md) | Frontend | A página única | 240 a 246, 248 a 251, 255, 257 a 259 | B1, B3, B4, B5 |
| B7 | [Sales 38](../../specs/sales/completed/SPEC-38-FRONT-POSTING-RESULT-SALES.md) | Frontend | O resultado na página | 247 | B6 |
| C1 | [Sales 39](../../specs/sales/completed/SPEC-39-HISTORY-FILTERS-SALES.md) | Backend | Filtro pela data das vendas, cartões, busca | 258, 261 a 263 | A2, B1 |
| C2 | [Sales 40](../../specs/sales/completed/SPEC-40-MISSING-DAYS-SALES.md) | Backend | Dias faltantes e atraso | 264, 265 | B1 |
| C3 | [Sales 41](../../specs/sales/completed/SPEC-41-FRONT-HISTORY-SALES.md) | Frontend | Histórico | 256 a 259, 261 a 264 | C1, C2, B6 |
| C4 | [Sales 42](../../specs/sales/completed/SPEC-42-FRONT-POSTING-DETAIL-SALES.md) | Frontend | Detalhe e cancelamento | 254, 256 a 260 | B5 |
| C5 | [Sales 43](../../specs/sales/completed/SPEC-43-CLEANUP-SALES.md) | Frontend, script e docs | Restos da baixa de estoque | 266 a 268 | — |

## 6. Perguntas respondidas pelo usuário (2026-12-31)

As cinco recomendações foram aceitas.

| # | Pergunta | Resposta | Motivo |
|---|----------|--------------|--------|
| P1 | 236: lembrar os produtos vendidos sem valor? | **Sim** | No relatório real são 15 toda semana. Perguntar sempre vira um "sim" automático, e a pergunta deixa de proteger. O risco: um produto lembrado que passe a vir em branco por engano não avisa |
| P2 | 237: lançamentos antigos com parte sem valor ficam a confirmar? | **Sim** | São poucos, e aceitar em silêncio é o defeito que se quer corrigir (218) |
| P3 | 266: apagar o aviso de saldo desatualizado, sem uso? | **Sim**, e deixar o lembrete para o Painel, quando ele existir | O aviso fala do saldo, que a venda não muda mais. A Contagem já diz "Faltam vendas" quando religar |
| P4 | 246: lançar sem diálogo de confirmação? | **Sim** | A rotina é semanal, e o lançamento pode ser cancelado |
| P5 | Texto novo do `docs/sales/README.md` (é do time) | **Sim**, aplicado em 2026-12-31 | O arquivo dizia que o módulo não tinha código e que a venda baixava o estoque |

## 7. Fora do escopo (registrado)

- Religar o CMV %: [Stock-Count 62](../../specs/stock-count/completed/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md), que passa a depender do grupo A e continua esperando a Sales 24 da `feat/dashboard`.
- Editar lançamento gravado, ou só o faturamento dele: segue cancelar e lançar de novo.
- Guardar o arquivo ou o rascunho no servidor (ADR-002).
- Gravar o lote de ligações num comando só (melhorias 1, 2 e 4 do [SUMMARY](./SUMMARY.md)). A melhoria 3 entra na Sales 34, porque a sugestão passa a comparar mais nomes.
- Conferir `valor × quantidade` contra `total` quando o arquivo traz os dois.
- Mudar a importação de insumos, de movimentações ou de fichas.
