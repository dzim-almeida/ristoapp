# Stock-Count 67 — Relatório da contagem com gráficos e aba do ciclo (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Stock-Count 32](./SPEC-32-FRONT-CLOSING-CYCLES-STOCK-COUNT.md), [Stock-Count 34](./SPEC-34-FRONT-CYCLE-CMV-RINGS-STOCK-COUNT.md) |
| Bloqueia     | nenhuma |
| Referência   | Pedido do usuário de 2026-12-31 (quatro blocos escolhidos por ele); [acordo](../../../docs/stock-count/ACORDO-CONTAGEM-E-ETIQUETA.md) decisões 118 e 147. Sem frame no Figma: segue os padrões das telas da contagem |

## 1. Objetivo

O relatório de qualquer contagem validada mostra ao dono onde agir, com gráficos da própria contagem. O CMV do ciclo vai para uma aba, só quando a contagem fecha ciclo.

## 2. Escopo

**Dentro do escopo:** abas "Contagem" e "Ciclo" na rota atual; os quatro blocos da aba "Contagem"; estados por bloco; stories.

**Fora do escopo:** backend; causas; comparação com vendas (decisão 147); qualquer recorte por pessoa, inclusive `returns_not_found`, que traz nome; exportação e impressão; mudança de regra no conteúdo do ciclo.

## 3. Arquivos afetados

Todos em `frontend/src/features/stock-count/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `views/CountReportView.vue` | alterar | Abas, estados da página |
| `components/CycleReport.vue` | criar | Conteúdo atual do ciclo, extraído sem reescrever |
| `components/CountReport.vue` | criar | Aba "Contagem": consultas e os quatro blocos |
| `components/ReportBlock.vue` | criar | Moldura do bloco: título, carregando, erro com "Tentar novamente" |
| `components/ReportBars.vue` | criar | Barras horizontais com o valor em texto |
| `components/ReportDifferencesBlock.vue`, `ReportGroupsBlock.vue`, `ReportConsumptionBlock.vue`, `ReportAccuracyBlock.vue` | criar | Um por bloco |
| `composables/usePreviousCounts.ts` | criar | Contagens anteriores do mesmo tipo |
| `service/overview.ts` | alterar | `listPreviousCounts` |
| `utils/count-report.ts` | criar | Contas puras dos blocos |
| `route.ts`, `constants.ts` | alterar | `keepScrollOnFilter` na rota; chave de cache, tons e limites |
| `test-support/fixtures/report.ts`, `views/CountReportView.stories.ts` | alterar | Dados de exemplo |

## 4. Contrato consumido

| Endpoint | Uso |
|----------|-----|
| `GET /executions/{id}/report` | `cycle_status`, `items` (consumo) e os erros da página: `COUNT_REVERSED`, `EXECUTION_STATUS_INVALID`, `EXECUTION_NOT_FOUND` |
| `GET /executions/{id}/result/summary` | Bloco 1: acuracidade e totais |
| `GET /executions/{id}/result` (todas as páginas) | Blocos 1 e 2: diferença por insumo, grupos, categoria, `recount_count` |
| `GET /executions/{id}` | Título e bloco 4 (tipo, corte, acuracidade) |
| `GET /executions?status=completed` | Bloco 4: contagens anteriores |

## 5. Rota e navegação

- Mesma rota. `?aba=ciclo` abre o ciclo; sem `aba` ou com valor desconhecido, "Contagem". A troca usa `router.replace` e não rola (`keepScrollOnFilter`).
- As abas só aparecem com `cycle_status` diferente de `not_a_closing`. Numa contagem sem ciclo, `?aba=ciclo` mostra "Contagem".
- Já existem e não mudam: "Ver relatório" no Resultado (`ResultHeader`) e no menu da lista (`ExecutionRowMenu`).

## 6. Especificação técnica

### 6.1. Página

- O relatório carregando mostra o esqueleto. Estornada, não validada e não encontrada seguem ocupando a página, sem abas nem blocos.
- Outra falha do relatório: a aba "Contagem" abre com erro só no bloco 3; com `?aba=ciclo`, o erro ocupa a página, como hoje.
- Contagem com `not_a_closing`: abaixo dos blocos, a tabela "Consumo dos itens contados"; o aviso `PartialCountNotice` só na parcial. "Há insumo sem custo médio" fica na aba do ciclo e o bloco 3 tem a nota própria.

### 6.2. Bloco 1, "Resumo da contagem"

- Quatro números da API: Acuracidade, Faltas, Sobras, Diferença total (`ResultSummaryCards`, sem mudança).
- "Maiores faltas" e "Maiores sobras": até 10 insumos cada, pelo `estimated_value`, com quantidade e valor. As duas listas usam a mesma escala.
- Sem diferença: "Tudo bateu com o sistema". Lista vazia de um lado: "Nenhuma falta com valor" ou "Nenhuma sobra com valor". Insumo sem custo médio: fora do ranking, com a quantidade deles em nota.

### 6.3. Bloco 2, "Onde a diferença se concentra"

- Por grupo da contagem e por categoria: faltas e sobras em R$ separadas (nunca compensadas), "N de M itens com diferença" e "N recontados", mais "N sem custo médio" quando houver. Ordem: maior soma de faltas e sobras, sem sinal.
- Insumo em mais de um grupo conta em cada um; o total da contagem vem do resumo, e uma nota avisa. Nada na tela soma os grupos.
- Contagem sem grupos: só a lista por categoria. Insumo sem grupo entre outros com grupo: linha "Sem grupo".
- "N de M itens foram recontados", contando cada insumo uma vez.

### 6.4. Bloco 3, "Consumo e perdas"

- Comparação, até 10 insumos: "Saiu" (`real_value`) e "Previsto pelas produções" (`estimated_value`), com o "Não explicado" da API (`unexplained_value`).
- Entram só insumos com `judged`, custo médio e `estimated` maior que zero. O de uso direto em prato fica fora: sem vendas, o previsto pelas produções é só parte do uso (decisão 118). Os que ficam fora aparecem em nota, com a quantidade.
- Ordem: maior "não explicado", sem sinal.
- Perdas declaradas: total e até 10 insumos por `losses_value`. "Saiu" já inclui as perdas, e o texto diz isso.
- Sem insumo comparável: "Nenhuma produção com previsão para comparar". Sem perda: "Nenhuma perda declarada".

### 6.5. Bloco 4, "Evolução da acuracidade"

- Uma coluna por contagem, escala fixa de 0 a 100%, até 8: esta e as 7 anteriores do **mesmo tipo**. No celular, até 5.
- Anteriores: `completed`, sem `reversed_at`, com acuracidade, corte antes do desta. Corte: `cut_at`, senão `submitted_at`, como no backend. `completeness` nulo é parcial, como no backend.
- Frase: "3,5 pontos acima da anterior (nome)", "abaixo" ou "igual à". Sem anterior: "Não há contagem completa anterior para comparar" (ou "parcial").
- Parciais: nota de que podem ter medido insumos diferentes.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Comparar só com contagens do mesmo tipo | Uma parcial de 5 insumos a 100% ao lado de uma completa de 200 faria a evolução mentir |
| D2 | A contagem completa sem ciclo deixa de mostrar o cartão "CMV do ciclo" e ganha a tabela de consumo | O cartão dizia "Contagem parcial", errado para ela (pendência do SUMMARY) |
| D3 | Laranja para falta e azul para sobra nas barras | Par distinguível no daltonismo (validador da skill `dataviz`); vermelho e verde leem como culpa e acerto. O sinal e o rótulo vão sempre em texto |
| D4 | Barras em HTML, com os valores no próprio texto | Sem biblioteca, e o leitor de tela lê a lista sem um resumo à parte |
| D5 | As consultas da aba ficam em `CountReport` e só rodam com o relatório liberado | Contagem estornada ou não validada não busca nada |

## 8. Ajustes em outras specs

Notas de revisão nas Stock-Count 21 e 32 (§10.7).

## 9. Critérios de aceite

- [x] A contagem que fecha ciclo tem as duas abas; a que não fecha não tem abas.
- [x] O conteúdo do ciclo é o de antes, com os mesmos textos.
- [x] Os quatro blocos seguem o §6, e a falha de um não derruba os outros.
- [x] Insumo em dois grupos não é somado duas vezes no total.
- [x] A aba vai na URL e a troca não rola a tela.
- [x] Nenhum nome de pessoa nos blocos.
- [x] Tela conferida em 1440, 768 e 390 de largura.

## 10. Casos de teste

| # | Arquivo | Caso |
|---|---------|------|
| 01 | `utils/count-report.test.ts` | Dez maiores faltas e sobras, ordem, sem custo e valor zero fora |
| 02 | idem | Grupos: insumo em dois grupos, "Sem grupo", nenhum grupo, recontados uma vez |
| 03 | idem | Consumo: uso direto, sem custo e sem previsão fora; perdas e total |
| 04 | idem | Anteriores: estornada, outro tipo, sem acuracidade, posteriores e a própria fora; limite de 7; tipo nulo é parcial |
| 05 | idem | Frase da comparação: acima, abaixo, igual, 1 ponto |
| 06 | `service/index.test.ts` | `listPreviousCounts` lê outra página só enquanto faltam contagens |
| 07 | `views/CountReportView.test.ts` | Abas, URL, valor desconhecido, sem ciclo |
| 08 | idem | Blocos com dados; sem diferença; sem anteriores; sem previsão |
| 09 | idem | Erro de um bloco com "Tentar novamente"; relatório com falha |
| 10 | idem | Estornada e não validada não buscam os blocos |
| 11 | idem | Parcial mantém aviso e tabela; completa sem ciclo só a tabela |
