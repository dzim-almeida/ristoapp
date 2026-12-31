# Roteiro de implementação — remodelagem das telas de vendas

| Campo | Valor |
|-------|-------|
| Série | 17 specs: Sales 30 a 43, Stock-Count 68 e 69, UI 21 |
| Numeração | Stock-Count 63 → 68 e 64 → 69 em 2026-12-31, porque a `develop` concluiu Stock-Count 63 a 67 com os mesmos números. Os commits anteriores citam os antigos |
| Acordo | [Remodelagem das telas de vendas](../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md), decisões 229 a 270 |
| Branch | `feat/sales-remodel`, a partir da `feat/sales-cmv` (PR 63). Um commit por spec. PR só a pedido do usuário |
| Situação | Acordo fechado em 2026-12-31, com P1 a P5 aceitas pelo usuário. Grupos A, B e C implementados em 2026-12-31, com a suíte completa verde. V1 a V13 verificados no navegador na sessão corretiva de UX, em 2026-12-31 |

Este roteiro fixa a ordem, os cuidados e a verificação. A regra está na spec.

---

## 1. Passos

**Grupo A — urgente.** Vai ao ar sozinho, antes da página nova.

| Passo | Spec | Camada | Depende de | Tamanho | Skills |
|-------|------|--------|------------|---------|--------|
| A1 | [Sales 30 — Números e pergunta do "Valor"](./completed/SPEC-30-NUMBERS-VALUE-QUESTION-SALES.md) | Backend + migração | — | Médio | `tdd`, `migration` |
| A2 | [Sales 31 — Faturamento incompleto](./completed/SPEC-31-INCOMPLETE-REVENUE-SALES.md) | Backend + migração | A1 | Médio | `tdd`, `migration` |
| A3 | [Stock-Count 68 — Motivo no CMV](../stock-count/completed/SPEC-68-INCOMPLETE-REVENUE-REASON-STOCK-COUNT.md) | Backend | A2 | Pequeno | `tdd` |
| A4 | [Sales 32 — Faturamento lido nas telas de hoje](./completed/SPEC-32-FRONT-READ-REVENUE-SALES.md) | Frontend | A1, A2 | Médio | `tdd`, `design`, `verify` |
| A5 | [Stock-Count 69 — Textos na Contagem](../stock-count/completed/SPEC-69-FRONT-REVENUE-LABELS-STOCK-COUNT.md) | Frontend | A3 | Pequeno | `tdd` |

**Grupo B — uma página.**

| Passo | Spec | Camada | Depende de | Tamanho | Skills |
|-------|------|--------|------------|---------|--------|
| B1 | [Sales 33 — Dia operacional](./completed/SPEC-33-OPERATIONAL-DAY-SALES.md) | Backend | — | Pequeno | `tdd` |
| B2 | [Sales 34 — Sugestão de revenda](./completed/SPEC-34-RESALE-SUGGESTIONS-SALES.md) | Backend | A4 no ar | Pequeno | `tdd` |
| B3 | [Sales 35 — Consumo com pendências e colunas](./completed/SPEC-35-PARTIAL-PREVIEW-COLUMNS-SALES.md) | Backend | A2 | Pequeno | `tdd` |
| B4 | [UI 21 — `ImportFileUpload`](../components/completed/SPEC-21-IMPORT-FILE-UPLOAD-SLOTS-UI.md) | Frontend | — | Pequeno | `tdd` |
| B5 | [Sales 36 — Tabelas](./completed/SPEC-36-FRONT-PRODUCTS-CONSUMPTION-TABLES-SALES.md) | Frontend | A4, B2 | Grande | `tdd`, `design` |
| B6 | [Sales 37 — A página](./completed/SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md) | Frontend | B1, B3, B4, B5 | Grande | `tdd`, `design`, `verify` |
| B7 | [Sales 38 — Resultado](./completed/SPEC-38-FRONT-POSTING-RESULT-SALES.md) | Frontend | B6 | Pequeno | `tdd`, `design` |

**Grupo C — histórico e detalhe.**

| Passo | Spec | Camada | Depende de | Tamanho | Skills |
|-------|------|--------|------------|---------|--------|
| C1 | [Sales 39 — Filtros, cartões e busca](./completed/SPEC-39-HISTORY-FILTERS-SALES.md) | Backend | A2, B1 | Pequeno | `tdd` |
| C2 | [Sales 40 — Dias faltantes](./completed/SPEC-40-MISSING-DAYS-SALES.md) | Backend | B1 | Pequeno | `tdd` |
| C3 | [Sales 41 — Histórico](./completed/SPEC-41-FRONT-HISTORY-SALES.md) | Frontend | B6, C1, C2 | Médio | `tdd`, `design` |
| C4 | [Sales 42 — Detalhe](./completed/SPEC-42-FRONT-POSTING-DETAIL-SALES.md) | Frontend | B5 | Médio | `tdd`, `design`, `verify` |
| C5 | [Sales 43 — Restos da baixa](./completed/SPEC-43-CLEANUP-SALES.md) | Frontend, script, docs | — | Pequeno | `tdd` |

```mermaid
flowchart LR
  S30["Sales 30"] --> S31["Sales 31"] --> C68["Stock-Count 68"] --> C69["Stock-Count 69"]
  S30 & S31 --> S32["Sales 32"] --> S34["Sales 34"] --> S36["Sales 36"]
  S32 --> S36
  S31 --> S35["Sales 35"]
  S33["Sales 33"] & S35 & U21["UI 21"] & S36 --> S37["Sales 37"] --> S38["Sales 38"]
  S31 & S33 --> S39["Sales 39"]
  S33 --> S40["Sales 40"]
  S37 & S39 & S40 --> S41["Sales 41"]
  S36 --> S42["Sales 42"]
  S43["Sales 43"]
  S32 & C69 --> C62["Stock-Count 62 (religar)"]
```

**Cadeia de migração:** `c8ffefdd8a8c` (ponta em 2026-12-31) → Sales 30 → Sales 31. Só essas duas.

### 1.1. Trabalho paralelo: a `feat/dashboard`

Conferido com uma união de teste (`git merge-tree`, sem gravar) entre `1e3871af` e `ecd2bcd7`.

| Arquivo | Painel (Sales 23 e 24) | Esta série | Hoje, já sem a série |
|---------|------------------------|------------|----------------------|
| `sales/services/confirming.py` | Custo por produto; `_product_rows` com mais argumentos; insumos lidos antes dos produtos | Sales 31: `_posting_row` e a marca nas ligações. Sales 33: ano do código | **Já dá conflito**, por causa da Sales 26 e 27 |
| `sales/database/model.py` | Colunas em `SalePostingProduct` | Sales 31: colunas em `SalePosting` e `SaleProductLink`. Sales 30: `SaleColumnProfile` | Une sozinho |
| `sales/services/planning.py` | `_requirements` divide por porções | Sales 31 e 35: `_file_products`, `build_plan`, `Plan` | Une sozinho |
| Migrações | `5d2b8e60f1a4`, `e6a3c91d7f52` | Duas novas | Duas pontas depois de unir |

**O que isso muda na ordem:**

1. **O grupo A não espera o Painel.** Faturamento e "por unidade ou total" não dependem das porções.
2. **O grupo B não vai ao ar sem a Sales 24.** A aba "Consumo esperado" fica em destaque, e sem ela um prato de 4 porções espera 4 vezes mais insumo. A conferência de hoje já mostra esse número errado; a página nova o deixaria mais visível. Implementar pode; publicar, não.
3. **Recomendação:** PR 63 na `develop`, depois a `feat/dashboard`, depois o grupo A. Assim o conflito do `confirming.py` se resolve uma vez, com quem escreveu a Sales 23 por perto. Se o Painel demorar, o grupo A vai na frente, e quem unir por último refaz o encaixe: insumos e custos lidos antes de `add_products`; a marca das ligações depois.
4. Quem unir por último confere `uv run alembic heads` com **uma** ponta e roda os testes das Sales 23, 24, 31 e 35.
5. Não unir a `feat/dashboard` a esta branch por conta própria.

O que a Sales 23 grava por produto (`unit_cost`, `missing_cost`) não é usado aqui. Mostrar o custo por prato no detalhe fica para o Painel.

## 2. Pontos de atenção e "pronto quando"

| Passo | Atenção | Pronto quando |
|-------|---------|---------------|
| A1 | A pista do número é do arquivo inteiro. Total ilegível não vira preço × quantidade | 23 casos passam, e a amostra do caixa dá o mesmo de hoje |
| A2 | Preencher os antigos **antes** de criar a `CHECK`. O servidor conta de novo, sem confiar na tela | 25 casos passam; o 18 falha sem o `for_update` |
| A3 | Nenhum ciclo sem porcentagem **e** sem motivo | 8 casos passam; suíte da contagem igual com a leitura desligada |
| A4 | Campo novo só vai no corpo quando verdadeiro. O schema aceita `resale_item` já aqui | 14 casos passam; telas testadas contra a resposta antiga |
| A5 | Só textos | 4 casos passam |
| B1 | Trocar o "hoje" das fixtures na mesma spec, ou a suíte falha entre 0 h e 7 h UTC | 9 casos passam com o relógio em 01:00 e 23:30 UTC |
| B2 | Só depois do A4 no ar | 13 casos passam |
| B3 | A confirmação nunca aceita parcial | 12 casos passam |
| B4 | Insumos e movimentações sem mudança | 6 casos passam |
| B5 | Medir largura no Storybook, não no jsdom | 12 casos novos passam, e os da tabela antiga também |
| B6 | Não apagar teste antigo sem dizer onde está o par dele | 20 casos passam; os dois cliques da rotina medidos no navegador |
| B7 | Números da resposta gravada, não da conferência | 6 casos passam |
| C1 | Parâmetros antigos continuam | 12 casos passam |
| C2 | O estoquista não vê marcação | 13 casos passam |
| C3 | Só depois do C1 no ar | 11 casos passam |
| C4 | Nenhuma mudança na API | 8 casos passam |
| C5 | O script tem várias quebras em sequência: rodar até o fim | Os dois scripts rodam duas vezes |

**Em todos os de backend (269):** permissão, isolamento, cancelamento e disputa. Teste de corrida precisa disputar de verdade ([aprendizado](../../docs/_shared/learn/2026-12-23-concurrent-test-that-never-races.md)). **Data nos testes:** relógio fixo ([aprendizado](../../docs/_shared/learn/2026-12-29-test-date-without-pinned-clock-expires.md)).

**Commits:** o do grupo B que apaga as telas antigas é o da Sales 37, para poder voltar atrás sozinho.

## 3. Perguntas respondidas pelo usuário (2026-12-31)

As cinco recomendações da §6 do [acordo](../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) foram aceitas: lembrar o produto vendido sem valor (P1), lançamentos antigos a confirmar (P2), apagar o `StaleBalance*` (P3), lançar sem diálogo (P4) e o texto novo do `docs/sales/README.md` (P5, já aplicado). Nenhuma pergunta em aberto.

## 4. Verificação de cada passo

Durante o passo, só os testes tocados. No fim dele, uma vez: suíte inteira do lado afetado e, no frontend, lint e tipos. Revisão pela skill `code-review`, no formato da §3 dela, antes de cada commit.

> **Revisão 1 (2026-12-31), orientação do usuário.** Uma sessão para cada grupo. A cada spec, só os testes unitários dos arquivos alterados; a suíte completa do backend e do frontend roda **uma vez, no fim do grupo C**, e até lá o critério "suíte verde" das specs fica marcado como pendente. No fim de cada grupo, `vue-tsc` e lint uma vez. A verificação no navegador fica para uma sessão corretiva de UX e UI no fim, que analisa e corrige: até lá os critérios de navegador ficam pendentes. Vale sobre o parágrafo acima e sobre o que as specs pedem.

## 5. Ordem de publicação

Vercel e Render não publicam no mesmo instante. Cada linha diz o que acontece no intervalo.

| Grupo | Ordem | Frontend novo, API antiga | API nova, frontend antigo |
|-------|-------|---------------------------|---------------------------|
| A | Migração, API, frontend. Os dois lados toleram a troca | Sem pergunta e sem aviso, como hoje: os campos novos têm padrão, e os do corpo só vão quando verdadeiros | "Valor" com dúvida chega sem faturamento, e a tela diz que o lançamento não tem valor. Nada errado é gravado |
| B | **Grupo A no ar antes.** API (Sales 33, 34, 35), depois frontend | `?partial=true` é ignorado: com produto a ligar, a aba de consumo pede para ligar todos. Colunas sem preenchimento | Sugestão de revenda aparece: o frontend do grupo A já a conhece. Período até amanhã é recusado com a mensagem no campo |
| C | **API antes do frontend, sempre** (Sales 39 e 40, depois 41) | A lista recusa `sales_from` com `422`: por isso a ordem é obrigatória | Parâmetros antigos continuam valendo |

Quem estiver com a tela aberta durante a troca continua com o frontend antigo até recarregar: as colunas da direita valem também para esse caso.

**Voltar atrás:** cada grupo é revertido pelos seus commits. As migrações do grupo A podem ficar: as colunas têm valor padrão e o código antigo as ignora.

## 6. Verificação final

Skill `verify`, banco local, contas fictícias, em 1280 e 390 px (e 768 px onde houver tabela). V1 a V4 fecham o grupo A; V5 a V9, o B; V10 a V13, o C.

| # | Fluxo | Esperado |
|---|-------|----------|
| V1 | Arquivo com "Valor" sem total: responder, lançar; enviar outro do mesmo formato | Pergunta uma vez, com o exemplo e os dois totais; o segundo entra direto |
| V2 | Arquivo com `R$ 2.058,00`, `1.050,00` e um `1.200`, com e sem pista | Números certos; o ambíguo fica nas linhas não lidas, com o texto |
| V3 | Relatório com produtos de rodízio em branco: lançar sem confirmar, confirmar no detalhe; na semana seguinte, confirmar ao lançar; e na outra | Pendente; confirmado com autor; depois não pergunta mais |
| V4 | Relatório atual do usuário, com `valor` e `total` (planilha equivalente, com dados fictícios) | Nenhuma pergunta de coluna; faturamento igual ao do caixa em todas as telas |
| V5 | Rotina: tudo ligado | Dois cliques, do arquivo ao resultado |
| V6 | Cabeçalho desconhecido | A escolha abre preenchida com o que foi reconhecido e lê o arquivo |
| V7 | Ligar, aceitar todas, ignorar em lote, desfazer, marcar revenda, ficha inativa, no computador e no celular | Tudo alcançável; o consumo acompanha |
| V8 | Alternar para manual e voltar; cancelar; recarregar | Nada se perde; cancelar e recarregar perguntam |
| V9 | Arquivo repetido, período repetido, dia marcado, todos ignorados, queda da rede ao lançar | O aviso certo e a ação ao lado |
| V10 | Lançar as semanas 1 e 3 | A semana 2 aparece nos dias faltantes; "Lançar" e "Marcar sem vendas" resolvem |
| V11 | Filtrar por mês, com um lançamento que vira o mês | Aparece nos dois; cartões e lista concordam |
| V12 | Abrir lançamentos de arquivo, manual, cancelado e antigo | Produtos, consumo e faturamento batem |
| V13 | Estoquista, cozinheiro e admin de outra empresa | Sem menu nem endereço de Vendas; nada da primeira empresa |

## 7. Entrega

- Um commit por spec, em inglês, com a spec movida para `completed/` e o `CHANGELOG.md` do módulo. `SUMMARY.md` no fim de cada grupo.
- Migração antes da API no ar. Nenhum passo manual além dela.
- **Antes de religar** (Stock-Count 62): o admin confere no histórico o faturamento dos lançamentos já gravados. O que estiver multiplicado (fato F2) é cancelado e lançado de novo.
