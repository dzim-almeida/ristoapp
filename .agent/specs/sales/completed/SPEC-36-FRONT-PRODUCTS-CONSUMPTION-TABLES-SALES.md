# Sales 36 — Tabelas de produtos vendidos e de consumo esperado (telas)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-31) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Sales 32](./SPEC-32-FRONT-READ-REVENUE-SALES.md), [Sales 34](./SPEC-34-RESALE-SUGGESTIONS-SALES.md) |
| Bloqueia     | [Sales 37](./SPEC-37-FRONT-ONE-PAGE-POSTING-SALES.md), [Sales 42](./SPEC-42-FRONT-POSTING-DETAIL-SALES.md) |
| Referência   | [Acordo](../../../docs/sales/ACORDO-REMODELAGEM-VENDAS.md) decisões **244, 252 a 254, 256, 258**; fato F10; [aprendizado da coluna larga](../../../docs/sales/learn/2026-11-21-wide-table-hides-actions-column.md). Sem frame no Figma |

> **Revisão 1 (2026-12-31), implementação.** (1) "Aceitar todas" e "Ignorar restantes" aparecem em "A ligar" e em "Todas as situações", havendo produto a ligar. (2) Os textos do diálogo de lote da tela de pareamento ganharam os nomes novos, e o aviso conta as sugestões de ficha e de item de revenda ("sugestão de ligação"). (3) `TargetPicker` não mudou. (4) `ReviewItemsTable` e `PostingItemsTable` e os testes saíram (confirmado pela coordenação); os casos da primeira viraram os 08 a 10 e o da segunda os 09 a 11 (seis linhas por página viraram vinte). (5) Larguras e axe conferidos nas stories com Playwright (cartão de 958 px em 1280, 768 e 390 px). (6) Só os testes de vendas foram rodados; `vue-tsc` e lint no fim do grupo B.
>
> **Revisão 2 (2026-12-31), sessão de UX no navegador.** (1) O filtro de situação mostrava a contagem antiga ("A ligar (169)") depois de ligar: corrigido no `BaseSelect`. (2) "Escolher" leva o foco à busca, e "Cancelar" o devolve; depois de um lote ou de "Ver todos", o foco vai para o filtro. (3) Fora de "A ligar", a ordem é a do detalhe: maior faturamento primeiro, sem valor no fim (vinham primeiro os itens de rodízio). (4) De 640 a 1279 px, "Aceitar" fica sobre "Escolher" e "Ignorar", para a coluna "Ligado a" caber em 768 px, e "Selecionar grupo" vem logo depois do título do grupo. (5) O botão mostra "Aceitar todas (n)"; o leitor de tela segue ouvindo "as sugestões". A barra de filtros cabe numa linha em 1280 px. (6) O código da ficha não quebra no hífen.

---

## 1. Objetivo

As duas tabelas da página nova, prontas e testadas sozinhas: ligar produtos com todas as ações à vista em qualquer largura, e ver o consumo do insumo mais caro para o mais barato.

## 2. Escopo

**Dentro do escopo:** `ProductsTable` (refaz a `PairingTable`), `ConsumptionTable` (junta `ReviewItemsTable` e `PostingItemsTable`), cartões no celular. Elas entram **já** nas telas de hoje, no lugar das antigas.

**Fora do escopo:** a página única, abas entre as duas e avisos (Sales 37); produtos do lançamento gravado (Sales 42).

**Continua, sem mudar regra:** sugestões, "Aceitar todas", "Ignorar" (linha, seleção e restantes), desfazer (linha e seleção), trocar, marcar insumo como revenda, ligação salva na hora, busca, grupos e ajuda da sugestão.

## 3. Inventário do Figma

Não há frame. Referência: `RecipeImportTable.vue` (cartões, filtro por situação, rodapé) e a `PairingTable.vue` atual (grupos, seleção, ações).

## 4. Estrutura de arquivos

Em `frontend/src/features/sales/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `components/ProductsTable.vue` + teste | criar (`git mv` de `PairingTable`) | §8.1 a §8.3 |
| `components/ProductActions.vue` | criar | As três ações, usadas na linha e no cartão |
| `components/ConsumptionTable.vue` + teste | criar | §8.4 |
| `components/ReviewItemsTable.vue`, `PostingItemsTable.vue` + testes | remover | Entram na `ConsumptionTable` |
| `components/SuggestionCell.vue`, `TargetPicker.vue` + testes | alterar | Ficha inativa; textos |
| `composables/useExpectedItems.ts` | alterar | Ordem por valor; % do total |
| `composables/usePairing.ts` + teste | alterar | Textos "ligação" |
| `views/PairingView.vue`, `ReviewView.vue`, `PostingDetailView.vue` + testes | alterar | Usam as tabelas novas |
| `components/ProductsTable.stories.ts`, `ConsumptionTable.stories.ts` | criar | §12 |
| `schemas/pairing.schema.ts`, `constants.ts`, `utils.ts`, `fixtures.ts`, `README.md` | alterar | — |

## 5. Rota e navegação

Nenhuma. "Abrir ficha" usa o nome `ficha-tecnica` como texto (uma feature não importa a outra) e só aparece se a rota existir.

## 6. Contrato consumido

`inactive_recipe: recipeTargetSchema.nullable().default(null)` em `pairingProductSchema` (Sales 34). `unit_cost` nulo na conferência = sem custo.

## 7. Dados

- `ProductsTable` recebe os produtos e emite, como hoje: nenhuma chamada no componente. A prop `unreadKeys` traz as chaves das linhas do arquivo com `unread_value` (Sales 30): a resposta das ligações não diz se o valor estava em branco ou ilegível.
- `ConsumptionTable` recebe linhas já no formato comum:

```ts
interface ConsumptionRow {
  id: string; name: string; category: string; kind: 'raw' | 'semi_prepared'; isResale: boolean
  unit: StockUnit; quantity: string; value: string
  /** undefined: the posting does not keep it, so there is no column. null: no cost. */
  unitCost?: string | null
}
```

`toConsumptionRows(items, resaleIds?)` em `utils.ts` monta a partir de `PreviewItem` ou `PostingItem`.
- Ordem: maior valor primeiro (`compareDecimal`), depois nome. `% do total` = valor ÷ soma, uma casa, na regra de `shareOf`; soma zero: "—".

## 8. Componentes e textos

### 8.1. Barra de `ProductsTable`

- Busca "Buscar produto...".
- **Situação** (`BaseSelect`, no lugar das três abas, porque a página nova já tem abas): "Todas as situações", "A ligar ({n})", "Ligados ({n})", "Ignorados ({n})". Abre em "A ligar" se houver algum, senão em "Todas". Ligar o último de "A ligar" **não** troca o filtro sozinho: a lista mostra o vazio com "Ver todos".
- "Aceitar todas as sugestões ({n})" e "Ignorar restantes ({n})", nas mesmas condições de hoje.
- Seleção: barra "3 produtos selecionados" com "Limpar seleção", "Ignorar selecionados" (só entre os a ligar) e "Desfazer selecionados" (só entre ligados e ignorados). Em "Todas", cada botão age na parte que lhe cabe e mostra a quantidade: "Ignorar 2", "Desfazer 1".

### 8.2. Colunas (a partir de 640 px)

| Coluna | Conteúdo |
|--------|----------|
| Selecionar | Caixa |
| Produto do caixa (fixa ao rolar) | Nome; "Código 774" |
| Vendido (à direita) | "6,5 un"; embaixo "R$ 313,89", "Sem valor" (selo `amber`) ou "Valor não lido" (selo `amber`) |
| Ligado a | A ligar: a sugestão, como hoje. Ligado: "Ficha · Pizza de Calabresa G · REC-014" ou "Revenda · Chopp 350 ml", com o selo de aviso. Ignorado: "Ignorado" |
| Ações | `ProductActions` |

Quantidade e faturamento ficam **numa coluna só**: é o que devolve a largura para as ações. De 640 a 1279 px, "Ações" vem logo depois de "Produto do caixa", como a situação nas fichas.

Grupos, só em "A ligar": "Com sugestão", "Sem valor de venda", "Sem sugestão · mais vendidos" ("Ordenados pelo faturamento, para o mais importante vir primeiro."). 20 por página.

**Ficha inativa**, no lugar de "Sem sugestão": "A ficha {nome} está inativa." e o link "Abrir ficha" (nova aba, com aviso ao leitor de tela). Com sugestão "revisar", a frase vem embaixo dela.

**Ajuda da sugestão:** "O sistema compara o nome do produto do caixa com o das fichas ativas e dos itens de revenda. Alta confiança: nome igual ou quase igual, entra em “Aceitar todas”. Revisar: nome parecido, confira antes. Sugere ignorar: preço de R$ 0,01 ou nome entre parênteses, típico de marcadores do caixa."

### 8.3. Cartão do produto (abaixo de 640 px)

`BaseTable` `stacked`, um cartão por produto:

1. Caixa de seleção, nome e "Código 774".
2. "Vendido" e "Faturamento", em duas linhas de rótulo e valor.
3. "Ligado a", com a sugestão ou o destino.
4. Ações: "Aceitar" na largura toda; "Escolher" e "Ignorar" lado a lado. Ligado: "Trocar" e "Desfazer".
5. "Escolher" abre o campo de busca **dentro do cartão**: `rowExpanded` e `groupOf` só valem para tabela.

Sem faixa de grupo, a ordem é a mesma dos grupos. "Selecionar todos os produtos da página" fica acima do primeiro cartão.

### 8.4. `ConsumptionTable`

- Barra: busca "Buscar insumo..." e tipo "Todos os tipos", "**Comprado**", "Produzido", "Revenda".
- Colunas: Insumo (nome; "Proteínas · comprado") · Esperado ("8,7 kg") · Custo médio ("R$ 25,00 / kg"; só na conferência) · Valor ("R$ 217,50"; embaixo "18,4% do total").
- **Sem custo:** custo "—" e valor "Sem custo", com o selo `amber`, no lugar de R$ 0,00. No lançamento gravado, valor `0.00` mostra "Sem custo" (254).
- Cartão no celular: nome e tipo; Esperado, Custo médio e Valor em rótulo e valor.
- 20 por página. Vazio: "Nenhum insumo no consumo esperado."; com busca, "Nenhum insumo encontrado."

### 8.5. Textos trocados

| Hoje | Passa a ser |
|------|-------------|
| "Não foi possível salvar o vínculo. Tente de novo." | "Não foi possível salvar a ligação. Tente de novo." |
| "Este vínculo já não existe." | "Esta ligação já não existe." |
| "Nenhum vínculo foi desfeito." | "Nenhuma ligação foi desfeita." |
| "Desfazer 1 vínculo?", "Desfazer {n} vínculos?" | "Desfazer 1 ligação?", "Desfazer {n} ligações?" |
| "Nenhum produto pendente.", "pareado", "ignorado" | "Nenhum produto a ligar.", "Nenhum produto ligado.", "Nenhum produto ignorado." |
| "Não foi possível carregar o pareamento." | "Não foi possível carregar os produtos." |

## 9. Ações e erros

Os de hoje, pelo `code` (`usePairing`): `LINK_TARGET_INVALID` mostra a mensagem da API na linha; falha de lote mostra "Nenhuma sugestão foi aplicada." e semelhantes acima da tabela.

## 10. Larguras e acessibilidade

| Largura | O que conferir |
|---------|----------------|
| 1280 px (conteúdo de 958 a 1024 px) | `table.scrollWidth` ≤ largura do cartão nas duas tabelas |
| 768 px | A tabela rola dentro do cartão; nome fixo e ações visíveis sem rolar |
| 390 px | Cartões; nada fora da tela; botões com 44 px de altura de toque |

Caixas "Selecionar {produto}"; ações com o nome do produto para o leitor de tela ("Aceitar sugestão de {produto}"); `aria-expanded` em "Escolher"; depois de ligar, o foco vai para a linha seguinte, ou para o filtro se a lista acabou; contagem da seleção em `aria-live`.

## 11. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Filtro de situação em `BaseSelect` | Duas fileiras de abas, uma dentro da outra, confundem; é o que as fichas fazem |
| D2 | Uma tabela de consumo para conferência e detalhe | Hoje são duas cópias com uma coluna de diferença |
| D3 | Trocar já nas telas de hoje | O grupo B pode sair em partes, e a tabela é vista em uso antes da página nova |
| D4 | % calculada na tela | É apresentação, como a cobertura (`computeCoverage`); a soma é a da própria lista |

## 12. Critérios de aceite

- [x] Toda ação da tabela de hoje existe na nova, na tabela e no cartão.
- [x] Medidas da §10 feitas no Storybook com Playwright, com nomes de 40 caracteres e todas as três ações.
- [x] `grep -rniE "pareament|paread|vínculo|\bbruto\b" frontend/src/features/sales` só acha identificadores e as telas que a Sales 37 remove.
- [x] axe sem violações nas stories; `test`, `lint` e `vue-tsc` verdes. _axe ok nas stories._ Suíte completa verde em 2026-12-31, no fim do grupo C: backend 4588, frontend 4167, `vue-tsc`, lint, build e `alembic check`.

Stories: a ligar, todos, ligados, ignorados, vazio, sugestão de revenda, ficha inativa, celular; consumo com e sem custo, detalhe, celular.

## 13. Casos de teste

`ProductsTable.test.ts` mantém todos os casos da `PairingTable.test.ts`, com os nomes novos, e acrescenta:

| # | Caso |
|---|------|
| 01 | Abre em "A ligar" com pendentes e em "Todas" sem |
| 02 | Ligar o último de "A ligar": vazio com "Ver todos", filtro igual |
| 03 | Seleção misturada em "Todas": cada botão com a sua quantidade e os códigos certos |
| 04 | "Vendido" com valor, sem valor e valor não lido |
| 05 | Ficha inativa, com e sem sugestão "revisar"; sem a rota, sem link |
| 06 | Cartão: aceitar, escolher dentro dele, ignorar, trocar, desfazer, selecionar |
| 07 | Foco depois de ligar: próxima linha; filtro no fim |

`ConsumptionTable.test.ts`

| # | Caso |
|---|------|
| 08 | Ordem por valor, desempate por nome; % do total; soma zero |
| 09 | Sem custo na conferência e no lançamento gravado |
| 10 | Filtro "Comprado"; sem coluna de custo quando ausente |
| 11 | Cartão com todos os campos |

`utils.test.ts`

| # | Caso |
|---|------|
| 12 | `toConsumptionRows` dos dois formatos, com revenda deduzida pelo rascunho |

**Testes que mudam:** `PairingView.test.ts`, `ReviewView.test.ts`, `PostingDetailView.test.ts` e `usePairing.test.ts` (textos, abas viram filtro); `ReviewItemsTable.test.ts` e `PostingItemsTable.test.ts` viram os casos 08 a 11.
