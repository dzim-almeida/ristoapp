# Tech-spec 29 — Tela de importação de pratos e produções (frontend)

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-30) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | [Tech-spec 25](./SPEC-25-IMPORT-TEMPLATE-TECH-SPEC.md), [Tech-spec 26](./SPEC-26-IMPORT-PREVIEW-TECH-SPEC.md), [Tech-spec 27](./SPEC-27-IMPORT-CONFIRM-TECH-SPEC.md) |
| Bloqueia     | — |
| Referência   | [Acordo da importação](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisões 2, 4 a 6, 14 a 19, 30, 34 e 36 a 38; [Figma](../../../docs/tech-spec/figma/LINKS.md) Importação 01 (`2270:4777`), 02 (`2270:4949`), 03 (`2270:5350`), 04 (`2270:5935`), 05 (`2271:5277`), 06 (`2271:5735`) e 07 (`2271:5903`) |

> **Revisão 1 (2026-12-30) — implementação e comparação com os frames em 1280 px:**
> - **Diferenças que ficaram, por usarem os componentes e o padrão do sistema:** a contagem da barra fica ao lado de "Cancelar" (`BaseActionBar`), os títulos dos cartões usam a fonte de título, as linhas da tabela de insumos têm 64 px e o ícone dos avisos neutros vem numa caixa.
> - Entre 640 e 1279 px, o detalhe aberto fica na largura visível, parado enquanto a tabela rola para o lado.
> - "Lista vazia" do filtro sem frame: "Nenhuma produção com erro.", "Nenhum prato já cadastrado."
> - Arquivo que o navegador não consegue ler: "Não foi possível ler o arquivo. Selecione outra vez."
> - Fora da lista: `components/NewTabLink.vue` (os links em nova aba), `components/RecipeImportUnassigned.vue` (linhas sem ficha), `views/import-recipes.fixture.ts` (resposta real da API, usada nos testes e nas stories), `utils.ts` e `types.ts`. No backend, a Tech-spec 26 ganhou a Revisão 2.

> **Revisão 2 (2026-12-30) — correções da [verificação](../../../docs/tech-spec/VERIFICACAO-IMPORTACAO.md), sem mudar textos nem telas aprovadas:**
> - A falha ao cadastrar vem à vista, acima da barra, e recebe o foco (achado 1).
> - O foco não se perde quando o botão usado some: "Marcar de novo", "Conferir de novo", "Escolher arquivo", "Tentar de novo", "Ver todos" e "Importar outro arquivo" (achados 2 e 19).
> - Abaixo de 640 px, os cartões de situação ficam 2 por linha, sem ícone (`BaseStatCard` `compact`, achado 11).
> - Sair durante a gravação destaca "Não feche esta página." e fecha o menu do celular (achado 16).

> **Revisão 3 (2026-12-30) — ajustes da [verificação da importação](../../../docs/tech-spec/VERIFICACAO-IMPORTACAO.md), aprovados pelo usuário:**
> - **Situação** (§6.4): embaixo do selo não há mais texto de erro nem de aviso; o motivo fica nos detalhes. Continuam "Abrir ficha" e "Está inativa" na já cadastrada (achado 18).
> - **De 640 a 1279 px** (§6.8): "Situação" e o botão de detalhes vêm logo depois do nome (achado 7).
> - **Fichas desmarcadas junto** (§6.5): "{A} e {B} dependem de {produção}, que ainda não existe no RistoApp.", com o aviso preso acima da barra, não mais acima da tabela (achados 3 e 13).
> - **Sair da conferência** com alguma ficha desmarcada pergunta antes: "Sair da conferência?" · "O que você desmarcou não fica guardado. Para voltar a conferir, envie o arquivo de novo." · "Continuar conferindo" e "Sair". Recarregar mostra a pergunta do navegador (achado 10).
> - **Resultado** (§6.7): a partir de 3 produções sem limites, uma linha só, "80 produções estão sem estoque mínimo e máximo" ("ou máximo", se a alguma falta só um), com "Definir limites" para o Estoque filtrado (achado 8).
> - **Insumos que faltam** (§6.3): "Cadastrar insumo" abre o cadastro com o nome preenchido, o que o §2 tinha deixado fora (achado 9).

> **Revisão 4 (2026-12-30) — nomes da [ADR-005](../../../docs/inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md) do `inventory`, decididos pelo usuário ([acordo](../../../docs/tech-spec/ACORDO-IMPORTACAO.md) decisões 40 a 42):** (1) toda a tela diz preparo, insumo e preço de venda, com a concordância no masculino: "Pronto" e "Já cadastrado" nas duas abas, "Nenhum preparo com erro.", "Este preparo tem 3 erros. Corrija o preparo e o prato fica pronto junto." No guia, Pratos é "O que é vendido ao cliente, com o preço". (2) Com todas as fichas já cadastradas, a barra diz "Todas as fichas deste arquivo já estão cadastradas." (achado 20). O Figma não muda.

---

## 1. Objetivo

Refazer `/fichas-tecnicas/importar`: baixar o modelo, enviar o Excel, conferir produções e pratos, confirmar e ver o que falta completar.

## 2. Escopo

**Dentro do escopo**
- As quatro fases da tela (envio, prévia, confirmação, resultado) e os estados do frame 07.
- Seleção com dependência entre fichas.
- Adaptação abaixo de 1280 px (§6.8).

**Fora do escopo**
- Preencher o nome do insumo na tela "Novo Insumo" ao abrir pelo link: muda o `inventory`.
- Guardar o resultado ao recarregar a página.
- Componente novo em `shared/`: os que existem bastam.

## 3. Inventário do Figma

| Frame | O que mostra |
|-------|--------------|
| 01 | "1. Baixe e preencha o modelo" com quatro quadros de aba, "2. Envie o arquivo preenchido" e o aviso final |
| 02 | Arquivo lido, insumos que faltam, quatro cartões, tabela de Produções com erros abertos |
| 03 | Tabela de Pratos com um prato dividido por 8 aberto |
| 04 | Pratos filtrados por "Com erro"; bloqueio por produção e lista de erros |
| 05 | Diálogo de confirmação |
| 06 | Resultado |
| 07 | Lendo, modelo antigo, acima do limite, sem fichas, nenhuma pronta, cadastrando, desmarcadas junto, algo mudou, falha, avisos, ciclo |

**Diferenças entre o desenho e esta spec**

| Ponto | Frame | Esta spec |
|-------|-------|-----------|
| Prazos | "Refrigerado, 72 h" | "Refrigerado, 3 dias" (Tech-spec 26 D3) |
| Detalhe de uma produção pronta | Não desenhado | Mesma tabela do prato, com os valores do lote (§6.4) |
| Linhas sem ficha | Não desenhado | Aviso à parte (§6.3; Tech-spec 26 D4, aprovada) |
| Link "Abrir Categorias de Ficha" | Não aparece | Fica, só para o admin: já existe na tela atual e resolve o erro mais comum |
| Resposta perdida ao cadastrar | Não desenhado | Texto próprio (§6.6) |
| Menu lateral, cabeçalho e usuário | Desenhados | Ilustrativos: valem os do `MainLayout` |

## 4. Estrutura de arquivos

Em `frontend/src/features/recipes/`.

| Arquivo | Ação | O quê |
|---------|------|-------|
| `import-service.ts` | reescrever | Três chamadas, sem `mapping` (§5) |
| `schemas/import.schema.ts` | criar | Respostas da prévia e da confirmação |
| `import-selection.ts` | criar | Marcar, desmarcar e dependências: funções puras (§6.5) |
| `composables/useRecipeImport.ts` | reescrever | Fases, envio, erros e confirmação |
| `components/RecipeImportUpload.vue` | alterar | Só `.xlsx`; contagem de fichas; texto do limite |
| `components/RecipeImportGuide.vue` | criar | Bloco 1 do frame 01 |
| `components/RecipeImportMissingItems.vue` | criar | Insumos que faltam |
| `components/RecipeImportTable.vue` | criar | Tabela e cartões das duas abas |
| `components/RecipeImportDetail.vue` | criar | Conteúdo aberto de uma ficha |
| `components/RecipeImportResult.vue` | criar | Frame 06 |
| `views/ImportRecipesView.vue` | reescrever | Monta as fases |
| `views/ImportRecipesView.stories.ts` | criar | Uma story por fase e estado |
| `views/ImportRecipesView.test.ts` | reescrever | Casos 13 a 40 |
| `import-selection.test.ts`, `import-service.test.ts` | criar | Casos 1 a 12 |
| `views/RecipesView.vue` | alterar | Sai `recipeImportNotice`: o resultado agora é na própria tela |
| `route.ts` | alterar | `meta.title` "Importar fichas", como no frame |
| `constants.ts` | alterar | `ADD_ITEM_ROUTE_NAME = 'estoque-insumo-novo'`, por texto como o `INVENTORY_ITEM_ROUTE_NAME` |
| `README.md` | alterar | Arquivos novos |

Conferido: `recipeImportNotice` só aparece em `RecipesView.vue`, na tela de importação e no teste dela. `RecipeImportUpload.vue` só é usado aqui.

**Rota:** a mesma, com papéis `admin` e `stockist`.

## 5. Contrato consumido e dados

`import-service.ts`, validado com zod campo a campo conforme a Tech-spec 26 §5 e a 27 §5:

```ts
template(): Promise<Blob>
preview(file: File): Promise<RecipeImportPreview>                              // timeout 60 s
confirm(file: File, hash: string, ids: number[]): Promise<RecipeImportResult>  // timeout 120 s
```

Nome do arquivo baixado: `modelo-fichas-tecnicas.xlsx`.

**Cópia do arquivo na memória.** Ao escolher, a tela lê os bytes e monta um `File` novo com o mesmo nome. Sem isso, se a pessoa salvar a planilha no Excel e clicar em "Conferir de novo", o Chrome recusa o envio (`ERR_UPLOAD_FILE_CHANGED`) e a tela culparia a conexão.

Depois de cadastrar: invalidar `recipeKeys.all` e `['inventory']` (a produção cria insumo).

## 6. Especificação técnica

### 6.1. Fases

| Fase | Quando | Mostra |
|------|--------|--------|
| Envio | Sem prévia | Guia, envio e o aviso "A importação só cadastra fichas novas. As que já existem são ignoradas, e insumos que faltam precisam ser cadastrados antes no Estoque." |
| Prévia | Com prévia | Arquivo, insumos que faltam, linhas sem ficha, cartões, tabela e `BaseActionBar` |
| Resultado | Depois do `201` | Frame 06; o subtítulo vira "Importação concluída." |

**Título:** "Importar fichas técnicas". **Subtítulo:** "Cadastre pratos e produções de uma vez. Baixe o modelo, preencha no Excel e confira tudo aqui antes de cadastrar."

Um arquivo novo substitui tudo. Se ele for recusado, a prévia antiga some e a tela volta ao envio com o erro: ninguém confirma um arquivo achando que é outro.

### 6.2. Guia e envio

Textos dos frames 01 e 02:

- "1. Baixe e preencha o modelo" · "O modelo já vem com os insumos, as categorias e os modos de conservação ativos da sua empresa." · botão "Baixar modelo Excel".
- Quadros: Produções, "Molhos, massas e bases, com o lote inteiro"; Pratos, "O que vai para o cardápio, com o preço"; Ingredientes, "O que vai em cada ficha"; Conservação, "Como cada produção é guardada".
- "2. Envie o arquivo preenchido" · "Nada é cadastrado agora: primeiro você confere ficha por ficha." · "Até 5 MB e 200 fichas, só no modelo do RistoApp em Excel (.xlsx)."
- Com prévia: "Arquivo de fichas técnicas" · "Corrigiu a planilha? Troque o arquivo e a conferência é refeita." · "84 KB · Excel · 4 produções e 8 pratos" · "Trocar arquivo".
- Lendo: "Lendo o arquivo e conferindo as fichas…".

A tela recusa antes de enviar: extensão diferente de `.xlsx` ("Envie um arquivo Excel (.xlsx) no modelo do RistoApp.") e mais de 5 MB ("O arquivo excede o limite de 5 MB.").

### 6.3. Avisos da prévia

**Insumos que faltam** (`missing_items`), `BaseAlert` `warning`:

- "{n} insumos da planilha não estão no Estoque" · "Cadastre os que faltam e confira de novo. Não precisa enviar o arquivo outra vez." No singular: "1 insumo da planilha não está no Estoque" e "Cadastre o que falta e confira de novo. …"
- Linha: nome, "Usado em {ficha}" (a partir da terceira: "Usado em {a}, {b} e mais {n}"), "Ingredientes, linha 39" ou "linhas 39 e 44", e "Cadastrar insumo" em nova aba.
- Mais de 10: mostra 10 e "Ver todos ({n})".

**Conferir de novo** repete a prévia com o mesmo arquivo. A aba, o filtro e o que a pessoa desmarcou continuam: os ids são os mesmos para o mesmo arquivo. Fichas que passaram a poder entrar já vêm marcadas.

**Linhas sem ficha** (`unassigned`), `BaseAlert` `warning`: "{n} linhas da planilha não entram em nenhuma ficha" · "Confira o nome da ficha nessas linhas. Se era um ingrediente, a ficha entra sem ele." e a lista "Ingredientes, linha 40 · {mensagem}", com o mesmo corte em 10.

**Cartões:** Prontas, "Já marcadas para cadastrar"; Com aviso, "Entram, mas vale conferir"; Com erro, "Não entram: corrija no Excel"; Já cadastradas, "Serão ignoradas" (com 1: "Já cadastrada", "Será ignorada"). Contam o arquivo inteiro e não mudam com aba nem filtro.

### 6.4. Conferência

"Conferência das fichas" · "Os números já são os que vão para o RistoApp. Para mudar algo, corrija no Excel e envie de novo."

- **Abas:** `BaseSegmentedControl` `brand`, "Produções (4)" e "Pratos (8)". Abre em Produções; sem produções, em Pratos.
- **Filtro:** Todas as situações, Prontas, Com aviso, Com erro, Já cadastradas. Trocar de aba mantém o filtro e volta à página 1.
- **Marcar todas / Desmarcar todas:** age no arquivo inteiro, nas duas abas, como a contagem da barra. Some quando a lista filtrada não tem ficha que possa entrar.
- **Tabela:** `BaseTable` com `rowExpanded`, 20 por página, na ordem do arquivo. Rodapé "Exibindo 1 a 4 de 4 produções"; com filtro, "2 pratos com erro".

| Aba | Colunas |
|-----|---------|
| Produções | Marcar · Produção e categoria · Rende ("8 kg", "40 porções") · Insumos · Conservação (um modo por linha) · Situação · Abrir |
| Pratos | Marcar · Prato e categoria · Rende ("8 pratos", "dividido por 8") · Insumos · Preço no cardápio · Situação · Abrir |

Insumos: "4 insumos" e, com `uses`, "2 produções do arquivo". Valor `null`: "—". Ficha que não entra mostra "—" no lugar da caixa. A já cadastrada fica esmaecida.

**Situação** (o selo concorda com o tipo: Pronta/Pronto, Já cadastrada/Já cadastrado):

| Caso | Selo | Embaixo |
|------|------|---------|
| Pronta | `success` | — |
| Com aviso | `amber` | "1 aviso", "2 avisos" |
| Com erro próprio | `danger` | "1 erro para corrigir", "3 erros para corrigir" |
| Só bloqueada | `danger` "Com erro" | "Usa {nome}, que tem erro" ou "Usa {n} produções com erro" |
| Já cadastrada | `neutral` | "Abrir ficha" (nova aba); se inativa, também "Está inativa" |

**Aberta** (`RecipeImportDetail.vue`):

- **Erros:** "O que corrigir na planilha" e, por erro, "Ingredientes, linha 39", o campo e a mensagem. Várias linhas: "linhas 12 e 19". No erro de categoria, o admin tem "Abrir Categorias de Ficha" em nova aba, no grupo da aba.
- **Bloqueios:** "Por que não pode entrar" e, por produção, "Produção {nome}", "Usada na linha {n} de Ingredientes" e o texto:
  - "Esta produção tem {n} erros. Corrija a produção e o prato fica pronto junto." (numa produção: "…e esta fica pronta junto."; com erros próprios também: "Esta produção tem {n} erros. Corrija a produção também.")
  - `error_count` 0: "Esta produção usa outra que tem erro. Corrija a outra primeiro."
  - Link "Ver {nome} na aba Produções": troca de aba, tira o filtro, vai à página dela, abre a linha e leva o foco.
- **Avisos:** ícone e "{aba}, linha {n} · {mensagem}".
- **Ficha que entra:** prato com rendimento maior que 1 mostra "A receita rende 8 pratos. O RistoApp dividiu quantidades e custos por 8 para cadastrar a ficha de 1 prato." Tabela Insumo, Na planilha, Bruta por prato, Líquida por prato, Fator, com o selo "Do arquivo" (`violet`). Sem divisão, sai "Na planilha" e os títulos são "Bruta" e "Líquida".
- **Quadros do prato:** Mão de obra e Gastos adicionais ("R$ 40,00 na planilha", só com divisão), Markup ("padrão do sistema", se vazio), Preço no cardápio ("de 1 prato, não é dividido", só com divisão).
- **Quadros da produção:** Mão de obra do lote, Perdas do lote, Estoque mínimo, Estoque máximo (vazio: "Definir depois").
- **Já cadastrada:** "Esta ficha já está no RistoApp e será ignorada."

Quantidades gravadas em kg e L com 3 casas ("0,150 kg"); as outras e as da planilha sem zeros no fim. Tudo com `formatDecimal` e `formatMoney`; nenhuma conta na tela.

### 6.5. Seleção (`import-selection.ts`)

```ts
/** Marks a recipe and every production of the file below it. */
export function check(selected: ReadonlySet<number>, id: number, recipes: ImportRecipe[]): Set<number>
/** Unmarks a recipe and everything above it that can't enter without it. */
export function uncheck(selected: ReadonlySet<number>, id: number, recipes: ImportRecipe[]): { selected: Set<number>; dragged: number[] }
```

- As duas seguem `uses` em todos os níveis. Começam marcadas as fichas prontas e com aviso (decisão 30).
- `dragged` com alguém abre o aviso (decisão 37), acima da tabela, com "Marcar de novo", que restaura a seleção anterior ao clique:
  - "2 pratos foram desmarcados junto" · "1 prato foi desmarcado junto"; com produções no meio, "3 fichas foram desmarcadas junto".
  - "{A} e {B} usam {produção}, que ainda não existe no RistoApp." Acima de três nomes: "{A}, {B}, {C} e mais {n} usam…".
  - Some na próxima mudança de seleção.

**Barra de ações:** "Cancelar" (volta a Fichas Técnicas) · "8 fichas marcadas: 3 produções e 5 pratos" · "Cadastrar 8 fichas". Só um tipo: "3 fichas marcadas: 3 produções".

| Caso | Texto | Botão desabilitado |
|------|-------|--------------------|
| Nada pode entrar | Corrija os erros no Excel e envie de novo. | Cadastrar fichas |
| Nada marcado | Nenhuma ficha marcada. | Cadastrar fichas |
| Cadastrando | Não feche esta página. | "Cadastrando 8 fichas", com carregamento |

### 6.6. Confirmação e erros

**Diálogo** (`BaseConfirmDialog`, `neutral`): "Cadastrar 8 fichas?" · "Vão entrar 3 produções e 5 pratos. 3 fichas têm aviso." · "Não há como desfazer a importação. Depois, cada ficha pode ser editada ou inativada." · "Voltar" e "Cadastrar 8 fichas". Com `unassigned`, acrescenta "{n} linhas da planilha não entram em nenhuma ficha."

Ao confirmar, o diálogo fecha e a barra mostra o andamento. Enquanto grava: caixas, botões e abas travados; sair pela navegação do sistema é impedido e o navegador pede confirmação (`onBeforeRouteLeave` e `beforeunload`, como em `MeasureView.vue`).

| Código ou situação | Tela |
|--------------------|------|
| `IMPORT_TEMPLATE_INVALID` | `danger`, "Este arquivo não está no modelo atual" · "Baixe o modelo novo e copie os dados para ele. Nada foi cadastrado." · "Baixar modelo Excel" |
| `IMPORT_EMPTY` | `warning`, mensagem da API |
| Outros `IMPORT_*` de arquivo | `danger`, mensagem da API |
| `IMPORT_CHANGED` | `warning`, "Os cadastros mudaram desde a conferência" · "Nada foi cadastrado. Confira de novo para ver o que mudou." · "Conferir de novo"; cadastrar fica travado até lá |
| Sem resposta ao **cadastrar** (`status` 0) ou erro sem o corpo padrão (`UNKNOWN`) | `warning`, "Não recebemos a resposta do cadastro" · "As fichas podem ter entrado. Confira de novo: as que entraram aparecem como já cadastradas." · "Conferir de novo"; cadastrar travado |
| Outro erro com resposta da API ao cadastrar | `INTERNAL_ERROR`: "Não foi possível cadastrar agora, e nenhuma ficha entrou. Tente de novo."; os demais, a mensagem da API |
| Falha na prévia sem código `IMPORT_*` | `danger`, mensagem do `toApiError`; o arquivo fica, com "Tentar de novo" |
| Falha ao baixar o modelo | "Não foi possível baixar o modelo Excel. Tente novamente." |

### 6.7. Resultado

- "8 fichas cadastradas" · "3 produções e 5 pratos já estão em Fichas Técnicas." · "Importar outro arquivo" (volta ao envio) e "Ver fichas técnicas". O foco vai para o título.
- "O que falta completar" · "As fichas já valem. Estes pontos deixam o estoque e o custo certos."

| Origem | Título | Texto | Link (nova aba) |
|--------|--------|-------|-----------------|
| `pending_limits` | "{nome} está sem estoque mínimo e máximo" (ou só um) | Sem os limites, o RistoApp não avisa quando a produção está acabando. | Definir limites |
| `pending_costs` | "{nome} está sem custo" | O custo de {fichas} fica incompleto até a primeira entrada com valor. | Abrir insumo |
| Prévia: com erro | "{n} fichas com erro ficaram de fora" | {nomes}. Corrija a planilha e envie de novo: as já cadastradas são ignoradas. | — |
| Prévia: desmarcadas | "{n} fichas desmarcadas ficaram de fora" | {nomes}. Envie o arquivo de novo para cadastrar. | — |

Nomes: até três, depois "e mais {n}". Cada origem mostra 10 e "Ver todos". Sem nenhum ponto, o cartão não aparece.

### 6.8. Telas menores

Sem desenho abaixo de 1280 px. Segue o padrão da contagem e da troca de unidade:

- **640 a 1279 px:** a tabela rola para o lado dentro do cartão, com a coluna do nome fixa. Quadros e cartões em duas colunas.
- **Abaixo de 640 px:** `BaseTable` `stacked`. Cada ficha é um cartão com a caixa, o nome, a categoria, rende, insumos, conservação ou preço, a situação e "Ver detalhes". O detalhe abre dentro do cartão, com um bloco por insumo no lugar da tabela. Uma coluna em tudo.
- Botões e barra pelo que `BaseActionBar` já faz. A página nunca rola para o lado.

### 6.9. Acessibilidade

Caixa com nome "Marcar {ficha}"; botão de abrir com "Ver detalhes de {ficha}" e `aria-expanded`; situação sempre com texto; avisos novos com `live`; contagem da barra em `aria-live`. Links em nova aba dizem isso ao leitor de tela.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Desmarcar arrasta também as **produções** que usam a desmarcada | A decisão 37 cita pratos, mas uma produção também não entra sem a de baixo (decisão 14); o servidor recusaria |
| D2 | "Conferir de novo" preserva o que foi desmarcado | A pessoa não refaz a escolha a cada insumo cadastrado |
| D3 | Resposta perdida não diz "nenhuma ficha entrou" | Seria falso quando a gravação terminou e só a resposta se perdeu (Tech-spec 27 §7) |
| D4 | O texto e o destino do erro saem do `code`; o link de categoria, do campo `Categoria` | `api-contract` §5.4 |

## 8. Ajustes em outras specs

[Tech-spec 21](./SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md): nota de revisão, §10 (importação) substituída.

## 9. Critérios de aceite

- [x] Cada fase e estado confere com o frame em 1280 px, salvo as diferenças do §3 (skill `design`).
- [x] Marcar e desmarcar nunca deixam uma seleção que a API recuse.
- [x] Corrigir a planilha no Excel e clicar em "Conferir de novo" não dá erro de conexão.
- [x] Nada na tela afirma que nenhuma ficha entrou sem resposta da API.
- [x] Em 390, 768 e 1024 px a página não rola para o lado e todo dado continua acessível.
- [x] axe sem violações nas stories.
- [x] Skill `verify`: arquivo com 1 produção sem limites, 1 prato que rende 8, 1 insumo que falta e 1 erro. Cadastrar o insumo, conferir de novo, importar e abrir as fichas gravadas.
- [x] Vitest, lint e `vue-tsc -p tsconfig.app.json` verdes.

## 10. Casos de teste

**`import-selection.test.ts`**

1. Marcar um prato marca as produções dele em todos os níveis.
2. Marcar uma produção não marca os pratos.
3. Desmarcar uma produção tira pratos e produções que dependem dela e devolve `dragged`.
4. Desmarcar um prato não tira a produção.
5. Produção usada por dois caminhos aparece uma vez.
6. Ficha com erro ou já cadastrada nunca entra na seleção.

**`import-service.test.ts`**

7. `preview` envia só `file`; `confirm` envia `file`, `file_hash` e `ids`.
8. A resposta da prévia passa com todos os campos anuláveis em `null`.
9. A resposta fora do contrato vira `INVALID_RESPONSE`.
10. Tempos de 60 s e 120 s.
11. `template` devolve o arquivo.
12. A fixture da confirmação passa com as listas vazias e cheias.

**`ImportRecipesView.test.ts`**

13. Envio: textos do frame 01; baixar o modelo com o nome certo; falha ao baixar.
14. `.csv` e arquivo de 6 MB recusados sem chamar a API.
15. O arquivo enviado é a cópia em memória.
16. Prévia: contagem no arquivo, cartões e abas; abre em Pratos sem produções.
17. Tudo que pode entrar começa marcado; barra com a contagem por tipo.
18. Produção: rende, porções, conservação em linhas, "Definir depois".
19. Prato dividido: nota, "Na planilha", valores por prato e quadros.
20. Prato de 1: sem "Na planilha" e sem a nota.
21. Erros abertos com aba, linhas e campo.
22. Bloqueio com 3 erros, com 0 e junto de erro próprio; o link leva à produção e abre a linha.
23. Avisos com aba e linha.
24. Já cadastrada: esmaecida, "Abrir ficha" em nova aba; inativa.
25. Filtro por situação, rodapé com o filtro e "Desmarcar todas" oculto em "Com erro".
26. Desmarcar uma produção: aviso com os nomes; "Marcar de novo" restaura.
27. Insumos que faltam: singular, plural, corte em 10 e link de cadastro.
28. Conferir de novo mantém aba, filtro e o que foi desmarcado, e marca a ficha que ficou pronta.
29. Linhas sem ficha: aviso e frase no diálogo.
30. Link de categoria só para o admin, no grupo da aba.
31. Diálogo com os totais e avisos; "Voltar" não envia nada.
32. Cadastrando: controles travados e saída impedida.
33. `IMPORT_CHANGED`: aviso, cadastrar travado e liberado depois de conferir.
34. Sem resposta ao cadastrar: texto do D3. `INTERNAL_ERROR`: "nenhuma ficha entrou".
35. `IMPORT_TEMPLATE_INVALID` com o botão do modelo; `IMPORT_EMPTY` em `warning`; limite com a mensagem da API.
36. Arquivo novo recusado: a prévia antiga some.
37. Nenhuma ficha pronta e nenhuma marcada: texto e botão da barra.
38. Resultado: totais, cada origem de pendência, links; sem pendência, sem cartão.
39. Resultado: "Importar outro arquivo" volta ao envio; consultas de fichas e de estoque invalidadas.
40. Abaixo de 640 px: cartões com caixa, situação e detalhe.

**`RecipesView.test.ts` e `route.test.ts`:** sem o aviso antigo; título "Importar fichas".
