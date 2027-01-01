# Dashboard 15 — Páginas "Ver todos" e fechamento do lote

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (`features/dashboard`) |
| Dependências | Dashboard [08](./SPEC-08-FRONT-PERIOD-FIELD-DASHBOARD.md) a [14](./SPEC-14-FRONT-CYCLE-RESULTS-DASHBOARD.md) |
| Bloqueia     | Lote 4 (revisão de UX e UI) |
| Referência   | Figma [11 · Grupos e insumos](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2234-6075) e [11-1 · Outras listas](https://www.figma.com/design/uQ1EIUdvEy6pG1Uu570cXb/RistoApp?node-id=2233-13328); [`LINKS.md`](../../../docs/dashboard/figma/LINKS.md), Regras por bloco |

> **Revisão 1 (2026-12-31, implementação):** **Arquivos além dos da §3:** `composables/useListPage.ts` (a consulta paginada, igual nas quatro), `components/lists/{ListTable,RowName,RowCard,FlowNote,DishStatus,OverpaidToggle,OverpaidItems}.vue`, `components/EmptyPeriod.vue` (saiu da `DashboardView`, agora usado também aqui), `test-support/test-list.ts`, `views/ListViews.stories.ts` e, pela guarda da §4, `auth/constants.ts` e `auth/route.ts`. **Do Figma e do sistema:** o selo é "Alerta CMV", como no frame 11-1 e em Fichas Técnicas; o "Ordenar por" tem 196 px, e não 160, para "Maior valor pago acima" caber. **Completado:** em tabela estreita (tablet, ou 1024 px com o menu), o grupo do insumo e a quantidade comprada vão para baixo do nome, para o CMV e a "Diferença paga" aparecerem sem rolagem; "Por grupo" não tem seta de ordem, porque a API põe Preparos no fim; "Mais vendidos" num período sem vendas volta à ordem padrão; insumos sem ciclo fechado mostram o texto do aviso do período; o erro diz "Não foi possível carregar esta lista"; trocar de período não mostra as linhas do período anterior, só trocar de página ou filtro. As mudanças pedidas pela coordenação nas telas anteriores estão nas revisões da Dashboard [09](./SPEC-09-FRONT-PAGE-NUMBERS-STOCK-DASHBOARD.md), [10](./SPEC-10-FRONT-PATH-LOSSES-DASHBOARD.md) e [14](./SPEC-14-FRONT-CYCLE-RESULTS-DASHBOARD.md), e os grupos dos dados de teste têm as cores do Figma.

> **Revisão 2 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 3: o texto da lista de preços vazia é o da Dashboard 13. Item 4: em "Grupos e insumos", por insumo e por grupo, os espaços entre colunas diminuem (`components/lists/gutters.ts`) para "% do CMV" nunca sair do cartão.

> **Revisão 3 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** item 15: em Pratos, a coluna "Situação" passou a "Saúde", o nome de Fichas Técnicas. Item 21: o título tem 24/32.

> **Revisão 4 (2026-12-31, lote 4, itens do [`REVISAO-UX-LOTE-4.md`](../../../docs/dashboard/REVISAO-UX-LOTE-4.md)):** itens 7, 13 e 19. "Voltar para o Painel" leva ao bloco da lista; recarregar a página ou usar o botão do navegador continua mantendo a posição. No celular, a partir de 380 px de largura, o filtro e a ordem ficam lado a lado. Links com área de toque maior, sem mudar o visual (`components/tap-area.ts`, item 19): no celular, o cartão da linha inteiro abre o destino do nome.

---

## 1. Objetivo

Quatro páginas para procurar além dos maiores: todos os insumos e grupos, todos os pratos, todos os preços e todos os fornecedores do período. E a conferência do lote inteiro.

## 2. Escopo

**Dentro do escopo:** as quatro páginas, as rotas, os filtros na URL; a suíte do frontend e a verificação no navegador do lote.
**Fora do escopo:** exportar ou imprimir; a revisão de UX e UI (lote 4).

## 3. Arquivos afetados (`frontend/src/features/dashboard/`)

| Arquivo | Ação | O quê |
|---------|------|-------|
| `route.ts`, `constants.ts` | alterar | §4 |
| `views/{Items,Dishes,Prices,Suppliers}ListView.vue` | criar | Uma por página |
| `components/lists/ListPage.vue` | criar | Voltar, título, período, filtros e rodapé, iguais nas quatro |
| `components/lists/{Items,Groups,Dishes,Prices,Suppliers}Table.vue` | criar | §6 |
| `schemas/list-filters.schema.ts`, `composables/useListFilters.ts` | criar | §5 |
| `composables/{useItems,useDishes,usePrices,useSuppliers}.ts` | criar | Consultas paginadas |
| `*.test.ts`, stories, `README.md` | criar / alterar | — |

`frontend/src/router.test.ts` ganha os casos das rotas. Os links "Ver todos" dos blocos passam a aparecer sozinhos, porque a rota agora existe (Dashboard 07 §6.3).

## 4. Rotas

O item do menu continua aceso nas páginas de dentro, como nos outros módulos.

| Endereço | Nome | Título |
|----------|------|--------|
| `/painel` (pai, com menu e `roles: ['admin']`) | `painel` → redireciona a `painel-visao-geral`, com a query | "Painel" |
| `/painel` (filha vazia) | `painel-visao-geral` | — |
| `/painel/insumos` | `painel-insumos` | "Grupos e insumos" |
| `/painel/pratos` | `painel-pratos` | "Pratos" |
| `/painel/precos` | `painel-precos` | "Preço dos insumos" |
| `/painel/fornecedores` | `painel-fornecedores` | "Fornecedores" |

A guarda da NAV-03 passa a comparar com `painel-visao-geral`. Trilha: "Início › Painel › Grupos e insumos". Todas com `keepScrollOnFilter`.

## 5. Página e filtros

"Voltar para o Painel" (com o mesmo período), título (28/36), apoio, campo do período à direita, `BaseFilterBar`, `BaseTable` e `BaseTableFooter` com 20 por página ("Exibindo 1 a 20 de 186 insumos").

| Página | Apoio | Busca | Filtros | Ordem (a primeira é a padrão) |
|--------|-------|-------|---------|-------------------------------|
| Insumos | "Quanto saiu do estoque no período" | "Buscar insumo" | Por insumo · Por grupo; "Todos os grupos" | Maior CMV · Menor CMV · Maior estoque final · Maior compra · Nome |
| Pratos * | "O custo de cada prato e quanto ele pesa no preço" | "Buscar prato" | "Todos os pratos" · "Fora do gráfico" | Maior CMV % · Menor CMV % · Maior custo · Mais vendidos · Nome |
| Preços * | O texto da comparação (Dashboard 13 §4), sem ", maior diferença primeiro" | "Buscar insumo" | "Aumentos e baixas" · "Só aumentos" · "Só baixas" | Maior diferença · Maior aumento · Maior baixa · Nome |
| Fornecedores * | "Compras recebidas por fornecedor" | "Buscar fornecedor" | — | Maior compra · Maior valor pago acima · Nome |

\* O frame 11-1 desenha só as colunas dessas páginas. Rótulos de apoio, filtros e ordem: **a aprovar**.

URL: `busca`, `grupo`, `ver=grupos`, `fora=1`, `direcao=aumentos|baixas`, `ordem`, `pagina`, junto das chaves do período. Só o que difere do padrão é gravado. Busca com 300 ms de espera; mudar um filtro volta à página 1; página além da última volta à última. Mudar o período tira `grupo` e `pagina`, porque o grupo pode não existir no outro.

"Todos os grupos" lista os grupos de `/cmv`. "Mais vendidos" some quando o período não tem vendas.

## 6. Tabelas

| Tabela | Colunas | Linha leva a |
|--------|---------|--------------|
| Por insumo | INSUMO · GRUPO (cor e nome) · ESTOQUE INICIAL · COMPRAS · ESTOQUE FINAL · CMV · % DO CMV | Insumo |
| Por grupo | GRUPO · ESTOQUE INICIAL · COMPRAS · ESTOQUE FINAL · CMV · % DO CMV | "Por insumo", filtrada pelo grupo |
| Pratos | PRATO · CUSTO DE UM PRATO · CMV % DO PRATO · SITUAÇÃO · VENDIDOS | Ficha técnica ou insumo |
| Preços | INSUMO · ANTES · AGORA · VARIAÇÃO · COMPRADO · DIFERENÇA PAGA | Insumo |
| Fornecedores | FORNECEDOR · COMPRADO · % DAS COMPRAS · PAGO ACIMA DO MENOR PREÇO | Fornecedor |

- **Por insumo:** ajuste de custo, saldo inicial e ciclos fora, quando existem, entram numa segunda linha de apoio na célula do insumo, com os textos da Dashboard 11 §4.1: sem ela a conta da linha não fecha. CMV negativo mostra o aviso da mesma spec. Preparos: "—" em COMPRAS e, no apoio, "Produzido R$ 9.100 · saiu R$ 9.300".
- **Por grupo:** todas as linhas de `/cmv`, sem busca, ordem ou páginas.
- **Pratos:** SITUAÇÃO é o selo "Lucrativo", "Equilibrado" ou "Alerta", ou "Sem preço próprio" e "Ficha sem custo". Os sem CMV % ficam no fim. Sem vendas, a coluna VENDIDOS some. Estimado: "Custo estimado pela ficha de hoje" embaixo do custo.
- **Preços:** "+8,1%" em vermelho, "−4,7%" em verde; "84 kg"; "R$ 420,00 a mais". Com `previous_date`, "em 12/09" embaixo de ANTES.
- **Fornecedores:** "R$ 120", "R$ 0", "Sem comparação" e, em "Sem fornecedor", "—". Quem tem valor abre uma faixa com até 5 insumos: "Muçarela: R$ 39,00/kg, contra R$ 36,00/kg de Distribuidora Norte" e o valor pago a mais; com mais de 5, "e mais 9 insumos". **Texto a aprovar.**
- Abaixo de 768 px, cada linha vira cartão (`stacked`), com nome e valor principal em cima.

**Estados:** carregando, 8 linhas de esqueleto; trocar de página ou de filtro mantém a tabela anterior esmaecida. Busca sem resultado: "Nenhum insumo encontrado." e "Limpar filtros". Período sem dado (`empty`, ou insumos sem ciclo completo): o texto da Dashboard 09 §6. Erro: o de lá, no lugar da tabela.

## 7. Fechamento do lote

1. Suíte completa do frontend, `npx vue-tsc --noEmit -p tsconfig.app.json` e lint, uma vez.
2. Skill `verify` com o restaurante do exemplo (o cenário de `backend/tests/modules/dashboard/november_world.py` levado ao banco local): telas 1 a 14 em 1280, 768 e 390 px, comparadas com os frames.
3. Os três perfis entrando pela NAV-03.
4. `docs/dashboard/{SUMMARY,CHANGELOG,PLANO-DOS-LOTES}.md`, `CODEMAP.md` e a tabela de módulos do `AGENT.md`.

## 8. Decisões desta spec

| # | Decisão |
|---|---------|
| D1 | Uma moldura só para as quatro páginas; cada uma traz a tabela e os filtros dela |
| D2 | "Por grupo" usa `/cmv`, que já traz todos os grupos |
| D3 | A trilha do topo segue o sistema ("Início › Painel › …"), e não a do frame ("Painel › …") |
| D4 | Os insumos de cada fornecedor abrem na própria linha: é o "ao abrir o fornecedor" da especificação §4.5 |

## 9. Critérios de aceite

- [x] Cada "Ver todos" abre a página com o mesmo período, e "Voltar para o Painel" o mantém.
- [x] "Ver os 18 insumos" abre filtrada pelo grupo; "Ver quais" abre só os pratos fora do gráfico.
- [x] Um link copiado abre com os mesmos filtros, ordem e página.
- [x] A conta de cada linha de insumo fecha com o que está escrito nela.
- [x] Itens 1 a 3 da §7 feitos, com o que ficou "não verificado" escrito.

### 9.1. Conferência do lote (2026-12-31)

- **Suíte do frontend:** 527 arquivos, 4.635 testes, todos passando. `vue-tsc` e lint sem erros.
- **No app, com o backend local e o novembro do exemplo, com o menu:** telas 1, 2, 3, 5, 6, 7, 9, 10, 10-1, 10-2, 11, 11-1, 12 e 13, os três perfis pela NAV-03 e os caminhos entre as páginas, sem erro no console nem rolagem horizontal. O Painel em 1280, 1024, 768 e 390 px; as listas em 1280, 768 e 390 px.
- **Só em stories e testes, porque o exemplo não tem o caso:** telas 4 (11 grupos), 6-1 (lançamento que atravessa), 8 (primeira contagem) e as variações da 14.
- **Não verificado no navegador:** os links "Ver quais" e "Ver os 18 insumos" (o exemplo não tem prato fora do gráfico nem grupo com mais de 5 insumos; cobertos por teste) e um leitor de tela de verdade.

## 10. Casos de teste

**`schemas/list-filters.schema.test.ts`**
1. Cada página: URL → filtros → parâmetros → URL; valores inválidos caem no padrão.

**`composables/useListFilters.test.ts`**
2. Busca espera 300 ms e volta à página 1; mudar o período tira `grupo` e `pagina`.
3. Página 9 de 3: vai para a 3.

**`service.test.ts`**
4. Os parâmetros de `/items`, `/dishes`, `/prices` e `/suppliers`, com `out_of_chart` e `direction`.

**`ItemsListView.test.ts`**
5. Colunas, "Exibindo 1 a 20 de 186 insumos", filtro de grupo vindo da URL.
6. "Por grupo": sem busca nem páginas; clicar em Carnes abre "Por insumo" filtrada.
7. Insumo com ajuste, CMV negativo e Preparos.

**`DishesListView.test.ts`**
8. Selo, "Sem preço próprio" e "Ficha sem custo"; sem vendas, sem a coluna e sem a ordem "Mais vendidos".
9. `fora=1` manda `out_of_chart`.

**`PricesListView.test.ts`**
10. Aumento e baixa, unidade, data da última compra; "Só baixas" manda `direction=down`.

**`SuppliersListView.test.ts`**
11. Os quatro textos da última coluna; a faixa com os insumos; "e mais 9 insumos".

**`ListPage.test.ts`**
12. Vazio com busca e sem busca; erro com "Tentar novamente"; esqueleto na primeira carga.

**`router.test.ts`**
13. `/painel?periodo=ano&ano=2026` mantém a query; as quatro páginas exigem admin; o menu fica aceso em `/painel/pratos`.
