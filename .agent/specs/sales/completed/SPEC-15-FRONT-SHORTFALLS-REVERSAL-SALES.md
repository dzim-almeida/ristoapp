# Sales 15 — Divergências e estorno do lançamento (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-20) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Sales 07, Sales 08, Sales 14 |
| Bloqueia     | — |
| Referência   | [Acordo](../../../docs/sales/ACORDO.md) decisões 8, 13 e 17; [ADR-001](../../../docs/sales/adr/ADR-001-BAIXA-POR-DOCUMENTO-DE-ORIGEM.md); Figma "Divergências (Light)" (`659:2`), "Resolver Divergência - Diálogo (Light)" (`659:296`) e "Estornar Lançamento - Diálogo (Light)" (`654:419`), fileKey `uQ1EIUdvEy6pG1Uu570cXb`; [roteiro](../ROTEIRO-IMPLEMENTACAO.md) §3.9; skill `design` |

> **Revisão 1 (2026-11-20) — implementação:** (1) **"Como funciona" (§3 b):** o frame `659:2` relido hoje desenha a explicação na própria tela, um `BaseAlert` neutro com o título "Como funciona" e o texto ""Resolver" baixa a quantidade pendente do lançamento mais antigo para o mais novo, até onde o saldo atual cobrir, ao custo médio de hoje. Se o saldo não cobrir tudo, a diferença continua pendente." (`SHORTFALLS_HELP`). Não há botão nem `HelpDialog` (o componente não existe; a Sales 10 não o criou). O caso 17 testa o aviso. (2) **Contrato real:** `ShortfallOut` não traz categoria nem tipo do insumo, então a linha e o diálogo mostram só o nome (o frame mostra "Proteínas" e "Semi-preparado"). "Ver lote" aparece quando nada é coberto e o motivo não é `NO_STOCK` (`ONLY_EXPIRED` ou `MIXED`). (3) **Do frame:** sem saldo, a linha mostra o botão "Resolver" desabilitado sobre "Sem saldo para baixar"; os códigos dos lançamentos em mono na cor da marca. (4) **Contador "/ 400"** (D4, decisão do usuário): o `BaseTextarea` escreve "95/400". "Confirmar estorno" fica desabilitado até a justificativa e a senha serem válidas; o erro da justificativa aparece enquanto se digita. (5) **Propostas usadas como escritas:** (c) a (e), "resolvida em parte. Faltam {Z}." e o efeito no singular ("A divergência pendente será encerrada."). (6) **Fora da lista:** `fixtures.ts`, `schemas/filters.schema.ts` (`readShortfallsQuery`/`toShortfallsQuery`), `views/PostingDetailView.vue` (o diálogo e o aviso do estorno), `salesKeys.shortfalls`/`shortfallsSummary`. O teste da Sales 14 que esperava o botão "Estornar" oculto passou a esperá-lo (D7 dela). (7) Os resultados `SHORTFALL_NOT_COVERED`/`SHORTFALL_NOT_FOUND` e o estorno (sucesso, `POSTING_ALREADY_REVERSED`) invalidam `['sales']` e `['inventory']`; o lançamento estornado entra no cache na hora. (8) axe sem violações nas stories ComDivergencias, Vazio e Confirmado e nos dois diálogos abertos pelo Playwright (1440 e 390 px), depois de corrigir um contraste ("Pendente" em `text-danger-text`) e a ordem dos títulos do vazio (`h2`). (9) Revisão `code-review`: aprovado com ressalvas (só sugestões).

> **Revisão 2 (2026-11-20) — sugestões da revisão aplicadas:** as stories `ResolverDialogo` e `EstornarDialogo` abrem o diálogo no `play` (`storybook/test`, esperando a página) e conferem que ele abriu; axe sem violações com os diálogos abertos.

> **Revisão (2026-11-23) — entradas da página:** a página de divergências passa a ser aberta pelo aviso "Resolver divergências" do histórico e do resultado do lançamento (Sales 10 revisão 5 e Sales 14 revisão 6), além do cartão do histórico.


> **Revisão (2026-12-04) — Sales 21:** a tela, a rota e os componentes de divergência saíram (`/vendas/divergencias` redireciona para o histórico com aviso), e o estorno virou "Cancelar lançamento", só com a justificativa e sem senha. Ver a [Sales 21](./SPEC-21-FRONT-ANALYTIC-SALES-SALES.md).
---

## 1. Objetivo

1. **Divergências** (`/vendas/divergencias`): as pendências **por insumo**, com cartões, filtros e a ação **"Resolver"** por insumo, do lançamento mais antigo para o mais novo, ao custo médio do dia (decisão 17);
2. o **diálogo "Resolver divergência"**, que mostra o que será baixado e o custo antes de confirmar;
3. o **diálogo "Estornar lançamento"** do resultado (Sales 14): justificativa e **senha do admin** (decisão 8);
4. "Ver lote" quando só havia lote vencido (decisão 13).

## 2. Escopo

**Dentro do escopo**
- `ShortfallsView`, os dois diálogos, os serviços, os erros e as ligações no resultado (botões "Resolver divergências" e "Estornar lançamento").

**Fora do escopo**
- Regras de baixa e de estorno: backend (Sales 07, 08 e Transactions 18). Resolução automática: não existe (decisão 17).

## 3. Inventário do Figma

**Divergências** (frame `659:2`, lido em 2026-11-18)

| Elemento | Texto exato |
|----------|-------------|
| Topo | "Voltar para Vendas"; "Divergências"; "Insumos que não tinham saldo para cobrir as vendas lançadas. Quando a compra entrar no estoque, resolva aqui."; botão "Como funciona" |
| Cartões | "COM DIVERGÊNCIA" `4 insumos` "Pendentes de resolver"; "LANÇAMENTOS AFETADOS" `2` "VD-2026-004 e VD-2026-007"; "MAIS ANTIGA" `03/11/2026` "Lançamento VD-2026-004"; "PODEM SER RESOLVIDAS" `2 insumos` "Com saldo disponível agora" |
| Filtros | "Buscar insumo..."; "Todos os motivos" |
| Tabela | "Insumo · Pendente · Saldo atual · Lançamentos · Motivo". Linha: "Frango (peito)" "Proteínas" `2,3 kg` `10,0 kg` "VD-2026-007" "1 lançamento" selo "SEM SALDO" e o botão "Resolver"; "Farinha de trigo" "VD-2026-004, VD-2026-007" "2 lançamentos"; "Camarão limpo" `0,8 kg` `0 kg` "SEM SALDO" com "Sem saldo para baixar" (sem ação); "Molho de tomate rústico" "Semi-preparado" `2,0 L` `2,0 L` "SÓ LOTE VENCIDO" com o botão "Ver lote" e "Descarte o lote e resolva" |

**Resolver divergência** (frame `659:296`)

| Elemento | Texto exato |
|----------|-------------|
| Título e insumo | "Resolver divergência"; "Frango (peito)" "Proteínas"; "Pendente: 2,3 kg"; "Saldo atual: 10,0 kg" |
| Baixa | "O que será baixado": "Lançamento · Período · Baixa" e a linha "VD-2026-007 · 03/11 a 09/11/2026 · 2,3 kg" |
| Custo | "Custo médio de hoje: R$ 31,20 / kg. Custo da baixa: R$ 71,76. O saldo de Frango (peito) passa de 10,0 kg para 7,7 kg." |
| Aviso | "Esta baixa passa a fazer parte do lançamento VD-2026-007: se o lançamento for estornado, ela também é desfeita." |
| Botões | "Cancelar" e "Resolver divergência" |

**Estornar lançamento** (frame `654:419`, `BaseDialog` md de 512 px)

| Elemento | Texto exato |
|----------|-------------|
| Título e resumo | "Estornar lançamento"; "VD-2026-007 · 10/11/2026 09:12"; "Vendas de 03/11 a 09/11/2026" e o selo "CONFIRMADO"; "48 insumos · 3 divergências pendentes" e "R$ 18.432,50" |
| Efeito | "O estoque dos 48 insumos volta ao que era antes deste lançamento e o custo médio é refeito. As 3 divergências pendentes serão encerradas." |
| Justificativa | Rótulo "Justificativa"; exemplo "Arquivo do período errado: o caixa gerou o relatório de 10 a 16/11 e eu lancei como 03 a 09/11."; ajuda "Explique o erro e o ajuste. Mínimo de 10 caracteres."; contador "93 / 500" |
| Senha | "Sua senha"; "Confirme com a senha da sua conta." |
| Nota | "O lançamento original não é apagado. Será registrado um estorno de cada linha, com sua justificativa, data, hora e nome." |
| Botões | "Cancelar" e "Confirmar estorno" |

**Sobra e divergências registradas (a aprovar):** (a) o contador do frame é **"/ 500"**, mas o backend aceita **até 400** caracteres na justificativa (Sales 08 §5; o livro grava "Estorno de VD-2026-007: " antes do texto e o motivo do livro cabe em 500): a tela mostra **"/ 400"** e o frame precisa ser ajustado; (b) o botão "Como funciona" não tem destino desenhado: abre o `HelpDialog` (Sales 10) com texto proposto "Como funciona a resolução" (§9.2); (c) o texto de um insumo com **vários motivos** (`MIXED`) não existe: selo "VÁRIOS MOTIVOS" (proposta); (d) quando o saldo cobre só parte, a linha mostra a nota "Cobre {X} dos {Y}" ao lado de "Resolver" e o diálogo mostra a baixa parcial e "Fica pendente: {Z}" (proposta); (e) "Ver lote" leva ao detalhe do insumo no estoque (que tem a seção de lotes), pois não há rota de lote filtrada por insumo.

## 4. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/sales/route.ts` | alterar | Rota `vendas-divergencias` (§5) |
| `frontend/src/features/sales/service.ts` | alterar | `listShortfalls`, `getShortfallsSummary`, `resolveShortfall`, `reversePosting` (§8) |
| `frontend/src/features/sales/types.ts` | alterar | Tipos de divergência, resolução e estorno |
| `frontend/src/features/sales/constants.ts` | alterar | Motivos, textos, limite da justificativa (400) |
| `frontend/src/features/sales/utils.ts` | alterar | Distribuição da baixa por lançamento, textos de cobertura (§9.1) |
| `frontend/src/features/sales/schemas/shortfall.schema.ts` | criar | Zod de `ShortfallOut`, summary e `ResolutionOut` |
| `frontend/src/features/sales/schemas/reversal.schema.ts` | criar | Justificativa e senha do estorno |
| `frontend/src/features/sales/composables/useShortfalls.ts` | criar | Lista e filtros |
| `frontend/src/features/sales/composables/useShortfallsSummary.ts` | criar | Cartões |
| `frontend/src/features/sales/composables/useResolveShortfall.ts` | criar | Resolver e invalidar |
| `frontend/src/features/sales/composables/useReversePosting.ts` | criar | Estornar e invalidar |
| `frontend/src/features/sales/composables/useShortfallsFilters.ts` | criar | Filtros ↔ URL |
| `frontend/src/features/sales/components/ShortfallsSummaryCards.vue` | criar | Quatro cartões |
| `frontend/src/features/sales/components/ShortfallsFilters.vue` | criar | Busca e motivo |
| `frontend/src/features/sales/components/ShortfallsTable.vue` | criar | Tabela e ações |
| `frontend/src/features/sales/components/ResolveShortfallDialog.vue` | criar | Diálogo de resolução |
| `frontend/src/features/sales/components/ReversePostingDialog.vue` | criar | Diálogo de estorno |
| `frontend/src/features/sales/components/HelpDialog.vue` | alterar | Texto "Como funciona a resolução" (§9.2) |
| `frontend/src/features/sales/components/PostingHeader.vue` | alterar | Liga "Estornar lançamento" (§9.5) |
| `frontend/src/features/sales/views/ShortfallsView.vue` | criar | A tela |
| `frontend/src/features/sales/views/ShortfallsView.stories.ts` | criar | Stories (caso 23) |
| `frontend/src/features/sales/views/ShortfallsView.test.ts` | criar | Casos 12 a 17 |
| `frontend/src/features/sales/views/PostingDetailView.test.ts` | alterar | Casos 18 a 22 |
| `frontend/src/features/sales/schemas/shortfall.schema.test.ts` | criar | Caso 01 |
| `frontend/src/features/sales/schemas/reversal.schema.test.ts` | criar | Caso 02 |
| `frontend/src/features/sales/utils.test.ts` | alterar | Casos 03 a 05 |
| `frontend/src/features/sales/service.test.ts` | alterar | Casos 06 e 07 |
| `frontend/src/features/sales/components/ShortfallsTable.test.ts` | criar | Casos 08 e 09 |
| `frontend/src/features/sales/components/ResolveShortfallDialog.test.ts` | criar | Caso 10 |
| `frontend/src/features/sales/components/ReversePostingDialog.test.ts` | criar | Caso 11 |

Conferido no código (2026-11-18):
- `GET /sales/shortfalls` (paginado; filtros `search` e `reason`), `GET /sales/shortfalls/summary` e `POST /sales/shortfalls/resolve` são da Sales 07 (com a revisão 1 desta rodada); `POST /sales/postings/{id}/reversal` é da Sales 08 (corpo `password` e `reason` de 10 a 400 caracteres; `INVALID_PASSWORD` `422`, nunca `401`).
- O estorno de movimentação já tem diálogo com senha e justificativa em `features/movements/components/ReversalDialog.vue` (Transactions 07): o `sales` **não o importa** (feature não importa de feature) e repete o padrão: `BaseDialog` md, `BasePasswordInput` (não aparar a senha, `autocomplete="current-password"`), `BaseTextarea` com contador e o erro `INVALID_PASSWORD` no campo da senha.
- O `BaseDialog`, `BaseConfirmDialog`, `BaseTextarea`, `BasePasswordInput`, `BaseTable`, `BaseSelect`, `BaseInput`, `BaseStatCard`, `BaseBadge` existem em `shared/components`.
- O resultado (Sales 14 §9.6) já traz os botões e o `shortfalls_pending`; esta spec liga os destinos.

## 5. Rota e navegação

`{ path: 'divergencias', name: SHORTFALLS_ROUTE_NAME, component: () => import('./views/ShortfallsView.vue'), meta: { title: 'Divergências' } }` como filha de `vendas` (o segmento estático vence `:postingId`). Filtros na URL: `?busca=&motivo=sem-saldo|lote-vencido&pagina=`. O estorno acontece **dentro** do resultado (`/vendas/:postingId`), sem rota.

## 6. Contrato consumido

| Chamada | Uso |
|---------|-----|
| `GET /sales/shortfalls`, `GET /sales/shortfalls/summary` | Tabela e cartões |
| `POST /sales/shortfalls/resolve` (`{ item_id }`) | "Resolver divergência" |
| `POST /sales/postings/{id}/reversal` (`{ password, reason }`) | "Confirmar estorno" |

| Código | Onde | Mensagem na tela |
|--------|------|------------------|
| `SHORTFALL_NOT_COVERED` (409) | resolver | A mensagem do servidor ("O estoque guardado e válido ainda não cobre esta divergência. Registre uma Entrada ou um Ajuste e tente de novo.") no diálogo; a tabela é recarregada |
| `SHORTFALL_NOT_FOUND` (404) | resolver | "Esta divergência já foi resolvida." e a tabela é recarregada |
| `INVALID_PASSWORD` (422, `field` `password`) | estornar | "Senha incorreta." no campo da senha (o diálogo continua aberto; **nunca** vira "sessão expirada") |
| `POSTING_ALREADY_REVERSED` (409) | estornar | "Este lançamento já foi estornado." e o resultado é recarregado |
| `VALIDATION_ERROR` (422) em `reason` | estornar | "A justificativa deve ter de 10 a 400 caracteres." |
| `POSTING_NOT_FOUND` (404) | estornar | "Lançamento não encontrado." |
| Rede / 5xx | todas | "Não foi possível resolver a divergência." / "Não foi possível estornar o lançamento. Nada foi alterado." / "Não foi possível carregar as divergências." com "Tentar novamente" |

## 7. Schemas e tipos

`shortfall.schema.ts` valida `ShortfallOut`, `ShortfallsSummaryOut` e `ResolutionOut` (Sales 07 §5). `reversal.schema.ts`: `reversalSchema` com `reason` aparada de **10 a 400** caracteres ("Informe a justificativa.", "A justificativa deve ter pelo menos 10 caracteres.", "A justificativa pode ter no máximo 400 caracteres.") e `password` obrigatória, **sem aparar** ("Informe a sua senha."). Tipos: `Shortfall`, `ShortfallsSummary`, `Resolution`, `ShortfallReason = 'NO_STOCK' | 'ONLY_EXPIRED' | 'MIXED'`.

## 8. Dados

`listShortfalls(query)` (`page`, `page_size` 20, `search`, `reason`), `getShortfallsSummary()`, `resolveShortfall(itemId)`, `reversePosting(postingId, { password, reason })`. Chaves: `['sales', 'shortfalls', query]`, `['sales', 'shortfalls', 'summary']`. Resolver e estornar invalidam `['sales']` e `['inventory']` (saldo, movimentações e cartões mudam).

## 9. Componentes

1. **`utils.ts`:** `distribute(shortfall)`: reparte `coverable` pelos `postings` (já do mais antigo para o mais novo) com a regra do backend (cada um recebe `min(pendente, restante)` e a repartição **para** na primeira cobertura incompleta); devolve `{ posting, baixa, fica }` por lançamento. `afterBalance(shortfall)` = `balance − coverable`. `coverageNote(shortfall)` ("Cobre 1,5 kg dos 2,3 kg"). `reasonLabel(reason)` ("SEM SALDO", "SÓ LOTE VENCIDO", "VÁRIOS MOTIVOS").
2. **`ShortfallsSummaryCards.vue` e `ShortfallsFilters.vue`:** os cartões e filtros do §3 (a "LANÇAMENTOS AFETADOS" junta os códigos com " e "; "MAIS ANTIGA" mostra a data e "Lançamento {código}"); o seletor de motivo: "Todos os motivos", "Sem saldo", "Só lote vencido". O botão **"Como funciona"** abre o `HelpDialog` com o texto proposto: "A divergência é a diferença entre o que a venda pediu e o que o estoque tinha. Quando a compra entrar, resolva por insumo: o sistema baixa do lançamento mais antigo para o mais novo, até onde o saldo guardado e válido cobrir, ao custo médio do dia. Pode ser parcial. Nada é resolvido sozinho." (a aprovar).
3. **`ShortfallsTable.vue`:** `BaseTable` no padrão do estoque, 20 por página (`BasePagination`): colunas do §3, quantidades na unidade do insumo; "Lançamentos" lista os códigos (mono) e "N lançamentos"; ação por linha: **"Resolver"** (`BaseButton`) com `coverable > 0` (mais a nota `coverageNote` quando cobre só parte); sem saldo: o texto "Sem saldo para baixar"; `ONLY_EXPIRED` sem saldo válido: botão **"Ver lote"** (secundário, `estoque-insumo` com `itemId`) e o texto "Descarte o lote e resolva". Vazio: "Nenhuma divergência pendente." e "Tudo o que foi vendido já foi baixado."; filtrado: "Nenhuma divergência encontrada com esses filtros." e "Limpar filtros".
4. **`ResolveShortfallDialog.vue`:** `BaseDialog` md com os textos do §3; "O que será baixado" lista `distribute` (lançamento, período, baixa); o texto do custo usa `average_cost` e `coverable_value`; "O saldo de {nome} passa de {saldo} para {depois}."; no parcial acrescenta "Cobre {X} dos {Y}. Fica pendente: {Z}." (§3 d); o aviso do estorno com os códigos tocados (plural "Estas baixas passam a fazer parte dos lançamentos VD-2026-004 e VD-2026-007: se algum deles for estornado, a baixa dele também é desfeita."). "Resolver divergência" carrega ao enviar; sucesso fecha e mostra "Divergência de {nome} resolvida." (parcial: "... resolvida em parte. Faltam {Z}.").
5. **`ReversePostingDialog.vue` e `PostingHeader.vue`:** o botão "Estornar lançamento" (só confirmado) abre o diálogo com o resumo do §3 (código e data, período, selo, "N insumos · D divergências pendentes" e o valor; sem divergências: "N insumos"), a justificativa (`BaseTextarea` com contador "{n} / 400" e a ajuda), a senha e a nota; "Confirmar estorno" desabilitado até a justificativa e a senha válidas; carrega ao enviar; `INVALID_PASSWORD` mostra o erro no campo da senha, mantém a justificativa e limpa a senha; sucesso fecha, recarrega o resultado (selo `ESTORNADO`, sem ações) e mostra "Lançamento {código} estornado.".
6. **`ShortfallsView.vue`:** cabeçalho, cartões, filtros, tabela e os dois diálogos; abre o de resolver pela linha.

## 10. Ações e erros

Resolver e estornar nunca se repetem por duplo clique (botão em carregamento). Erros do §6 aparecem no próprio diálogo, sem fechá-lo, exceto os que indicam estado antigo (`SHORTFALL_NOT_FOUND`, `POSTING_ALREADY_REVERSED`), que fecham e recarregam.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | A distribuição por lançamento é calculada na tela só para **mostrar** | A baixa real é do backend (Sales 07); a tela repete a regra para o usuário ver o que acontece |
| D2 | A senha nunca é aparada nem guardada fora do campo | É a senha da conta (padrão do estorno de movimentação) |
| D3 | `INVALID_PASSWORD` fica no campo, sem logout | Backend responde `422`, nunca `401` (acordo §4.3) |
| D4 | Contador da justificativa em **400** | O backend limita a 400 (Sales 08 §5); o frame diz 500 e fica a ajustar |
| D5 | "Ver lote" leva ao detalhe do insumo | Não existe rota de lote filtrada por insumo |
| D6 | Resolver e estornar invalidam `['inventory']` | O saldo e as Movimentações mudam |
| D7 | Diálogos próprios, sem importar o `ReversalDialog` de Movimentações | Uma feature não importa de outra |

## 12. Ajustes em outras specs e regras

- **Sales 07, revisão 1** (feita): `summary`, `search` e `reason`.
- **Sales 14:** o botão "Estornar lançamento" do `PostingHeader` deixa de ficar oculto (D7 dela).
- **Figma:** o contador "93 / 500" do frame `654:419` deve virar "93 / 400" (a aprovar pelo usuário).
- **Testes existentes:** nenhum quebra.

## 13. Critérios de aceite

- [x] A tela de Divergências mostra os cartões, os filtros e a tabela do §3; "Resolver" só com saldo; "Ver lote" quando só há lote vencido.
- [x] O diálogo de resolução mostra o que será baixado por lançamento, o custo do dia e o saldo depois; a resolução parcial é explicada; sucesso atualiza a tabela e o estoque (V9).
- [x] O estorno pede a justificativa (10 a 400) e a senha; senha errada mostra o erro no campo sem encerrar a sessão; sucesso mostra o lançamento estornado (V10).
- [x] Os erros do §6 aparecem com as mensagens acima.
- [x] `vue-tsc`, lint, `npm run test` verdes; `axe` sem violações; verificação visual em 1440 e 390 px.

## 14. Casos de teste

| # | Arquivo | Caso | Esperado |
|---|---------|------|----------|
| 01 | `shortfall.schema.test.ts` | Respostas completas; `reason` `MIXED`; campo faltando | Aceitas; faltando rejeitado |
| 02 | `reversal.schema.test.ts` | Justificativa com 9, 10, 400 e 401 caracteres; só espaços; senha com espaços nas pontas | Válida em 10 e 400; mensagens do §7; a senha não é aparada |
| 03 | `utils.test.ts` | `distribute` com pendentes 1,2 e 0,5 e cobertura 1,5 | VD-001 baixa 1,2; VD-002 baixa 0,3 e fica 0,2 |
| 04 | `utils.test.ts` | `distribute` com cobertura menor que o primeiro pendente | Só o primeiro; os demais com baixa 0 |
| 05 | `utils.test.ts` | `coverageNote`, `afterBalance`, `reasonLabel` | "Cobre 1,5 kg dos 2,3 kg"; saldo − baixa; os três rótulos |
| 06 | `service.test.ts` | `listShortfalls` e `resolveShortfall` | Parâmetros e corpo `{ item_id }` |
| 07 | `service.test.ts` | `reversePosting` | `POST` com `password` e `reason`; a senha não é logada |
| 08 | `components/ShortfallsTable.test.ts` | Linhas do §3 | "Resolver" no Frango e na Farinha; "Sem saldo para baixar" no Camarão; "Ver lote" e "Descarte o lote e resolva" no Molho |
| 09 | `components/ShortfallsTable.test.ts` | Cobertura parcial; vazio; filtrado | "Cobre ... dos ..."; os dois vazios do §9.3 |
| 10 | `components/ResolveShortfallDialog.test.ts` | Total e parcial; sucesso; `SHORTFALL_NOT_COVERED` | Textos e números do §3; "resolvida em parte. Faltam ..."; erro no diálogo e tabela recarregada |
| 11 | `components/ReversePostingDialog.test.ts` | Preenchimento válido; senha errada; justificativa curta; já estornado | "Confirmar estorno" habilitado só válido; erro "Senha incorreta." no campo, justificativa mantida e senha limpa; erro de justificativa; fecha e recarrega |
| 12 | `views/ShortfallsView.test.ts` | Montagem | Cartões, filtros e tabela; chamadas com `page_size=20` |
| 13 | `views/ShortfallsView.test.ts` | Buscar "farinha"; motivo "Só lote vencido" | Parâmetros `search` e `reason`; URL atualizada; página 1 |
| 14 | `views/ShortfallsView.test.ts` | Resolver o Frango | Diálogo; `POST` com o `item_id`; invalida `['sales']` e `['inventory']`; aviso de sucesso |
| 15 | `views/ShortfallsView.test.ts` | "Ver lote" | Navega ao detalhe do insumo (`estoque-insumo`, `itemId`) |
| 16 | `views/ShortfallsView.test.ts` | Erro de rede na lista | Mensagem e "Tentar novamente" |
| 17 | `views/ShortfallsView.test.ts` | "Como funciona" | Abre o diálogo com o texto do §9.2 |
| 18 | `views/PostingDetailView.test.ts` | Confirmado: "Estornar lançamento" | Abre o diálogo com o resumo (48 insumos, 3 divergências, valor) |
| 19 | `views/PostingDetailView.test.ts` | Estornar com sucesso | `POST /postings/{id}/reversal`; invalida `['sales']` e `['inventory']`; resultado vira `ESTORNADO` sem ações; aviso "Lançamento VD-2026-007 estornado." |
| 20 | `views/PostingDetailView.test.ts` | `INVALID_PASSWORD` | Erro no campo; **sem** logout nem redirecionamento ao login |
| 21 | `views/PostingDetailView.test.ts` | `POSTING_ALREADY_REVERSED` | Fecha, mensagem e recarrega |
| 22 | `views/PostingDetailView.test.ts` | "Resolver divergências (3)" | Navega a `SHORTFALLS_ROUTE_NAME` |
| 23 | `views/ShortfallsView.stories.ts` | "Com divergências", "Vazio", diálogos de resolver e de estornar | `axe` sem violações |

> **Revisão (2026-11-20) — UI 15:** a barra de busca e filtros passa a ser o `BaseFilterBar` (uma linha quando cabe; senão a busca na largura total e os filtros embaixo) e o contador "Exibindo N ..." sai da barra, a pedido do usuário: o intervalo "Exibindo X a Y de N ..." fica só no rodapé da tabela (`BaseTableFooter`). Ver [UI 15](../../components/completed/SPEC-15-FILTER-BAR-UI.md).
