# Relatório: importação e revisão das fichas numa branch só

- **Data:** 2026-12-30
- **Branch:** `feat/recipes-review-and-import`, criada da `feat/recipes-review` (`f1ded976`), com o merge da `feat/recipes-import-remodel` (`9d5900ee`). Base das duas: `develop` em `45f0734e`
- **Pedido do usuário:** preparar a subida das duas séries para a `develop`. A `feat/dashboard` fica de fora
- **Base:** [ajustes da importação](./RELATORIO-AJUSTES-IMPORTACAO.md), [acordo da importação](./ACORDO-IMPORTACAO.md), [acordo da revisão](./ACORDO-REVISAO-FICHAS.md) e [ADR-005](../inventory/adr/ADR-005-NOMENCLATURA-PREPARO.md)

**Resultado:** as duas séries funcionam juntas. Falta uma parte de uma spec, que espera a `feat/dashboard` (§5).

## 1. O merge

20 arquivos em conflito e 23 mudados pelos dois lados sem conflito, todos revistos.

| Ponto | Como ficou |
|-------|------------|
| Composição da ficha | O `BaseTable` da revisão com o foco e a rolagem por teclado da importação, agora também no detalhe (`useScrollFocus`) |
| Formulário e detalhe | O formulário só edita; quem lê usa o detalhe. O aviso de 4 porções, a divisão e a volta do foco continuam no formulário e passam a existir no detalhe |
| Rotas | `importar` antes de `:recipeId`; "Abrir ficha", na importação, abre o detalhe |
| **Conflito escondido** | `RecipeFormView.vue` ficou com `costing` declarado duas vezes, sem marca do git ([aprendizado](../_shared/learn/2026-12-30-clean-merge-duplicates-code.md)) |
| Nomes repetidos | `namesText` e `joinNames` faziam o mesmo: ficou `joinNames` |

## 2. Itens do relatório de ajustes

| Item | Situação |
|------|----------|
| 1 e 2. Nomes novos na planilha e nas telas | Feitos na série da importação. A planilha antiga é **recusada**, por decisão do usuário |
| 3. Histórico na importação | Feito: cada ficha importada nasce com "Ficha cadastrada". Importação que falha não deixa registro |
| 4. Histórico na divisão | Feito nos dois modos, com o que mudou. Por decisão do usuário (2026-12-30), "Já são de 1 prato" aparece como "Corrigida para 1 prato"; "Dividida para 1 prato" fica só para a divisão |
| 5. Medir 200 fichas (limite de 15 s) | 80 preparos e 120 pratos: 2,7 s e 2.509 consultas. 200 preparos: 6,1 s e 4.429 consultas. Banco local, 10 insumos por ficha |
| 6. Textos do aviso e do rendimento antigo | **Não feito:** só ficam certos com a Sales 24. Mudou "a receita inteira" para "a ficha inteira" |
| 7. Aviso no detalhe | Feito, com o mesmo diálogo |
| 8. Notas nas Tech-spec 28 e 30 | Feitas |

Também: o diálogo da divisão marca o custo de 1 prato quando falta o custo de algum insumo, como as outras telas. O grupo de sistema não é procurado pelo nome em nenhum lugar da importação, e o rótulo "Preparos" é o mesmo nos dois `_GROUP_LABEL`.

## 3. Migrações

`6b805a432c9b` (tabela do histórico) e `d953578246e2` (nome do grupo). Uma head, `alembic check` limpo, subida do zero e a partir de um banco criado com o código da `develop`, com duas empresas:

- O grupo de sistema "Produção" virou "Preparos" nas duas.
- Na empresa que já tinha um grupo comum "Preparos", ele virou "Preparos (comprados)".
- Fichas, insumos, lançamentos e vínculos de categoria não mudaram.

## 4. Verificação

### 4.1. Suítes

Última rodada, depois da última mudança de código.

| Verificação | Resultado |
|-------------|-----------|
| Backend inteiro, em 4 partes com um banco cada | 4.245 passaram |
| Frontend inteiro (Vitest) | 3.968 passaram |
| Lint, `vue-tsc` e `npm run build` com os links de exemplo do CI | sem erros |

### 4.2. Navegador

Pilha local, dados fictícios, sobre o banco migrado da §3. Fluxos dos roteiros da [importação](../../specs/tech-spec/ROTEIRO-IMPLEMENTACAO-IMPORTACAO.md) (I) e da [revisão](../../specs/tech-spec/ROTEIRO-REVISAO-FICHAS.md) (R).

| Fluxo | Resultado |
|-------|-----------|
| I1 a I9 | Passaram. A planilha antiga, o CSV e a planilha vazia recebem a mensagem própria (também R7) |
| I10 | 200 fichas: prévia em 0,3 s e cadastro em 2,8 s, na tela |
| I11 | Um prato de 4 porções dividido no detalhe e outro mantido no formulário. A venda de 1 unidade de cada consumia 1,6 kg de queijo e passou a consumir 1,0 kg |
| I12, R12 | Lista, detalhe, formulário e importação em 390, 768, 1024 e 1280 px, sem rolar a página para o lado e sem violação do axe |
| R1 | "Falta o custo de…" numa ficha importada; depois da entrada do insumo, a saúde aparece e ela volta à média |
| R2 | O mesmo custo por kg na lista, no detalhe e no insumo do Estoque |
| R3, R4 | Excluir e recadastrar com código novo; os três motivos de recusa; "Inativar". Um preparo importado também pode ser excluído, com o insumo dele |
| R5, R6 | Um nome só para cada coisa em Fichas, importação, Estoque, Grupos, Nova Produção, Categorias, Compras e Contagem (a página inicial de cada um) |
| R8 a R10 | Histórico com antes e depois; pergunta ao sair pelo menu, por voltar e ao fechar; duplicar prato e preparo |
| R11 | Cozinheiro e aparelho leem o detalhe, sem R$, sem histórico e sem o aviso de porções |

Papéis: os fluxos que gravam, como admin; o estoquista baixou o modelo, conferiu uma planilha e abriu a divisão, sem gravar. Telas e larguras, como admin, estoquista e cozinheiro. **Console e rede:** só as recusas provocadas.

### 4.3. Não verificado

| O quê | Motivo |
|-------|--------|
| `downgrade` das duas migrações | Apaga dados e pede confirmação do usuário |
| Tempos com o banco de produção | Medidos só no Postgres local; com o banco remoto, cada consulta custa mais |
| Celular e tablet reais, Safari e Firefox | Só o Chromium, com a janela no tamanho de cada aparelho |
| Relatório da contagem com "Só em preparos" | Só pelo teste automático: pede uma contagem fechada |

O modelo novo no Excel foi **aprovado pelo usuário** em 2026-12-30.

## 5. Pendências

1. **Feito em 2026-12-31, na união com a `feat/dashboard` (Sales 24):** trocar os textos da Tech-spec 37 §6.7, com o caso 15. Conferir também a pendência do prato de 1 porção com rendimento antigo ([acordo](./ACORDO-IMPORTACAO.md) §7).
2. **Na publicação:** antes da migração, o usuário roda a consulta da [Inventory 70](../../specs/inventory/completed/SPEC-70-PREPARO-NAMING-INVENTORY.md) §6.1 e avisa as empresas listadas. Ajustar `HISTORY_STARTED_ON` (`frontend/src/features/recipes/constants.ts`), hoje em 30/12/2026, para o dia. Backend antes do frontend.
3. **Sugestões fora desta entrega:** o filtro de tipo de Vendas ainda diz "Bruto", e as outras telas, "Comprado". Na Visão Geral do Estoque, o axe aponta que o filtro de grupo (`GroupFilterSelect.vue`) tem, para o leitor de tela, um nome diferente do texto visível. Esta entrega não mudou esse arquivo.
