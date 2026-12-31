# Transactions — Histórico de alterações

> Entradas anteriores a 2026-12-07: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-31 — Sales 43: origem "Vendas (antigas)"
**Módulos afetados:** transactions (frontend, `movements`).
### Alterado
- O filtro de origem "Vendas" passa a "Vendas (antigas)": os registros antigos existem, e novos não entram.

## 2026-12-25 — Busca de insumo sem categoria
**Módulos afetados:** transactions (frontend, `movements`)
### Corrigido
- A busca de insumos da Nova movimentação e a da perda não listavam nada quando a resposta trazia um insumo sem categoria (opcional desde a Inventory 47). Na movimentação ele aparece com "Sem categoria".

## 2026-12-23 — Tipo "Troca de unidade" (Inventory 62 e 64)
**Módulos afetados:** transactions (backend e frontend)
### Adicionado
- `unit_change`: duas linhas por troca, a saída do insumo antigo e a entrada no novo, com o mesmo valor. Não é compra nem consumo, não é estornável e tem opção própria no filtro.
### Alterado
- Lançamento de insumo que trocou de unidade não pode mais ser estornado (`409 ITEM_REPLACED`; `is_reversible` falso).

## 2026-12-23 — Transactions 26: aviso do custo corrigido no estorno (frontend)
**Módulos afetados:** transactions (frontend). Sem frame no Figma.
### Adicionado
- O diálogo de estorno avisa, antes da senha, quando o custo médio foi corrigido depois do lançamento: qual custo continua valendo e quanto o estoque passa a valer. Se a prévia falhar, o estorno segue sem o aviso.
- Na gaveta de detalhes, "Compensa o estorno MV-…" na linha de compensação.
### Verificado
- Vitest do `movements`, `vue-tsc` e lint. No navegador: compra de R$ 700,00, custo corrigido para R$ 45,00/kg, compra estornada; aviso, histórico e gaveta conferidos, sem erro de console.

## 2026-12-23 — Transactions 25: estorno que compensa a correção de custo (backend)
**Módulos afetados:** transactions (backend); inventory; purchasing; stock-count
### Corrigido
- Estornar um lançamento **anterior** a um ajuste de custo deixava a soma do livro diferente do valor do estoque. O estorno agora grava, na mesma transação, uma linha `cost_adjustment` com a diferença, ligada a ele por `compensates_id`. Vale para o estorno manual, o de compra recebida e o de contagem (uma linha por insumo).
### Adicionado
- `GET /inventory/movements/{id}/reversal/preview` (só admin): saldo, custo e valor que ficam depois do estorno. Não grava nada.
- `MovementOut.compensates`.
- Migração `4b7d2f9a6c13`: coluna `compensates_id`, uma compensação por estorno (índice único) e a forma da linha no `CHECK`.
- `python -m scripts.reversal_compensation`: relatório, só leitura, dos estornos antigos sem compensação. Com `--apply --company <uuid>`, grava as que faltam, depois de confirmar.
### Decisões
- A compensação não define o custo médio: fica fora do replay. Sem ajuste no meio, o estorno grava as mesmas linhas de antes.
- A data é a mais recente entre o estorno e o ajuste, para não mudar o valor do estoque de um ciclo já fechado.
### Verificado
- 27 testes novos. Estresse 5 vezes seguidas: 200 livros aleatórios sem um centavo de diferença, 20 estornos paralelos do mesmo lançamento (um passa) e 10 rodadas de 30 pedidos simultâneos no mesmo insumo, sem erro 500 nem deadlock.
- **Pendente do usuário:** rodar o relatório em produção.

## 2026-12-22 — Transactions 24: ajuste de custo no histórico (frontend)
**Módulos afetados:** transactions (frontend). Usa a Inventory 60. Sem frame no Figma.
### Adicionado
- Tipo `cost_adjustment` no histórico de movimentações: selo "Ajuste de custo" (âmbar) e filtro "Ajuste de custo" (`?tipo=ajuste-custo` → `movement_type=cost_adjustment`), depois de "Estorno".
- Na tabela, a linha do ajuste mostra "—" na quantidade, a diferença do valor com sinal (`-R$ 100,00`, `+R$ 55,00`) e "Novo custo R$ 40,00 / kg". Na gaveta, "Custo médio novo" e "Diferença no estoque", sem "Estornar".
### Verificado
- Vitest do `movements` (27 arquivos), `vue-tsc -p tsconfig.app.json` e lint.

## 2026-12-20 — Nomenclatura: "embalagem" passa a se chamar "fardo"
Troca de terminologia nos textos, nas mensagens da API, nos testes, nas specs e nos docs deste módulo, sem mudança de comportamento. Detalhes no [Inventory](../inventory/CHANGELOG.md).

## 2026-12-19 — Transactions 23: fornecedor opcional na Entrada (frontend)

**Módulos afetados:** transactions (frontend). Sem backend novo (usa a Inventory 53 e 54).
### Adicionado
- Campo "Fornecedor (opcional)" na Entrada da "Nova movimentação", entre a Quantidade e o Custo de aquisição: "Sem fornecedor" e os fornecedores **ativos e vinculados** ao insumo, com o preço por unidade de exibição. Não aparece nas outras três movimentações nem para insumo produzido.
- Aviso discreto sob o custo quando o custo (convertido para a unidade de exibição, por unidade, fardo ou valor total) muda o preço do fornecedor ("O preço de X passa de … para …") ou o define ("Esta entrada define o preço de X: …").
- Estados: carregando, sem fornecedor ativo vinculado (com o link "Vincular no detalhe do insumo") e erro de carga com "Tentar novamente" (não bloqueia a Entrada).
- `supplier_id` no corpo da Entrada só quando há fornecedor; erros `SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE` e `SUPPLIER_NOT_FOUND` sob o campo, com a escolha limpa e a lista relida.
- Leitura própria da feature `movements` (`entrySupplierSchema` com 3 campos, `movementsService.listItemSuppliers`, `useItemSuppliers`); a cópia da `purchasing` e a da `inventory` não são importadas.
### Verificado
- Vitest inteiro, `vue-tsc -p tsconfig.app.json` e lint (ver o resumo). No navegador e contra a pilha real: não verificado.

## 2026-12-19 — Transactions 22: origem "Compras" em Movimentações (frontend)

**Módulos afetados:** transactions (frontend); purchasing

### Adicionado
- `movementOriginSchema` aceita `purchasing` (antes, a primeira Entrada de compra derrubava a lista por "resposta fora do contrato").
- Filtro "Compras" (`?origem=compras` ↔ `origin=purchasing`); `CP-NNNN` como link para a compra (`compras-compra`, protegido por `router.hasRoute`); no detalhe, o rótulo "Compra" e o texto de não estornável.
- Não verificado: navegador e pilha real.

## 2026-12-18 — Inventory 54: fornecedor na Entrada e estorno de compras

**Módulos afetados:** transactions (backend); inventory; purchasing

### Adicionado
- A Entrada (`POST /movements`) aceita `supplier_id` (fornecedor ativo e vinculado ao insumo) e atualiza o preço dele; `MovementOut.supplier`.
- Origem `purchasing` no livro: o estorno pela rota recusa a linha (`409 PURCHASE_MOVEMENT_NOT_REVERSIBLE`); o estorno de Entrada manual que definiu o preço do fornecedor devolve o preço anterior.
- `stage_reversal`, extraída de `reverse_movement`, e o card "Estornos" contando as de compras por linha.

## 2026-12-07 — Card de perda vira "Perdas/Desperdício" (Nova movimentação)

**Módulos afetados:** transactions (frontend)

### Alterado
- O título do card de Perda da gaveta é "Perdas/Desperdício" (decisão do usuário), com o subtítulo "Validade / Descarte" mantido. As descartadas da contagem entram no livro como perdas (linhas WASTE), e o CMV as soma como perdas.
- A lista, o selo "Perda" e o botão "Registrar perda" não mudaram.

### Divergência em aberto
- O frame "Nova Movimentação (Slide Lateral Light)" (`317:585`) ainda diz "Perda". Atualizar o Figma ou confirmar a decisão.

## 2026-12-07 — Tipo da movimentação em cartões com ícone (Nova Movimentação)

**Módulos afetados:** transactions (frontend)

### Alterado
- O seletor "Tipo de movimentação" da gaveta Nova Movimentação deixou de ser abas de texto e virou quatro cartões em grade 2×2 (`BaseOptionCardGroup`), como no frame "Nova Movimentação (Slide Lateral Light)" do Figma (`317:585`): Entrada (seta para baixo, verde, "Recebimento / Compra"), Saída (seta para cima, "Consumo / Requisição"), Perda (lixeira, "Validade / Descarte") e Ajuste (balança, "Balanço de Auditoria").
- Cada cartão é um rádio com o título e o subtítulo; o selecionado tem a borda na cor do tom. Só aparência: a escolha do tipo, os campos e as regras não mudaram.

### Divergência em aberto
- O card de perda ainda se chama "Perda" no código e no frame. O pedido de "Perdas/Desperdício" não foi aplicado, a aguardar decisão.

## 2026-12-07 — Operational 13: sem Movimentações no aparelho

**Módulos afetados:** transactions (frontend), inventory (frontend)

### Alterado
- O aparelho não tem mais a rota nem a tela "Movimentações" (decisão 159). A perda do cozinheiro sai pela tela Insumos (`features/inventory/device`), com confirmação e PIN no fim (decisão 160).
- `features/movements` perde o que só o aparelho usava: `device/`, `MyMovementsTable`, `MyMovementBadge`, `MyMovementActionsMenu`, `DeclaredLossFields`, `useLossItemSearch`, `useDeclaredLosses` e os helpers de Minhas movimentações em `utils.ts`.
- Ficaram por causa de testes ou sem consumidor, e não foram removidos (fora da spec): `MyMovement` e o fixture `myMovement`, `loss-form.schema.ts`, `my-movement.schema.ts`.

