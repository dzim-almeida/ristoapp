# Componentes — Histórico de alterações

> Entradas anteriores a 2026-11-20: [`archive/CHANGELOG.md`](./archive/CHANGELOG.md).

## 2026-12-31 — UI 22: base visual do Painel
**Módulos afetados:** components (`shared/components`, `shared/composables`, `style.css`), stock-count (só o endereço do `useScreen`).
### Adicionado
- 14 cores de gráfico (`--rs-chart-*`, `bg-chart-red`), com nome pelo tom.
- `BaseStatCard` com `size="lg"`: valor de 24 px e sem ícone abaixo de 1024 px. Tom `info` no `BaseIconTile`.
- `BasePopover`: painel suspenso genérico, que rola dentro da janela.
- `BaseDrawer` com `side="bottom"` (só com `variant="panel"`): sobe de baixo, com puxador e rodapé fixo.
### Alterado
- `useScreen` mudou de `features/stock-count` para `shared/composables`. O endereço antigo só reexporta.

## 2026-12-31 — Rótulo do select e valor longo no cartão
**Módulos afetados:** components (`BaseSelect`, `BaseStatCard`). Achados da revisão de UX de vendas.
### Corrigido
- `BaseSelect`: a opção escolhida acompanha o rótulo novo ("A ligar (64)"). Com rótulo fixo, nada muda.
### Adicionado
- `BaseStatCard` com `fit` (opcional): o valor não quebra, e passando de 13 caracteres fica menor. Só Vendas usa.

## 2026-12-31 — Sales 43: fim do aviso de saldo desatualizado
**Módulos afetados:** components (`shared/components`).
### Removido
- `StaleBalanceMarker`, `StaleBalanceCaption`, `StaleBalanceReminder` e `describeStaleBalance`: sem uso desde 2026-12-03, e a venda não muda mais o saldo.

## 2026-12-31 — UI 21: envio de arquivo com o que foi lido, lista de erros e ação
**Módulos afetados:** components (`ImportFileUpload`), usado por insumos, movimentações e, a partir da Sales 37, vendas.
### Adicionado
- `contents`, `errorList`, `readingText` e o espaço `error-action`, todos opcionais.
### Alterado
- "Trocar arquivo" ocupa a largura toda abaixo de 640 px.

## 2026-12-30 — Barra de ações, aviso flutuante e cartão no celular
**Módulos afetados:** components (`shared/components`); valem para toda tela que usa `BaseActionBar` ou `BaseAlert floating`. Achados 6, 11 e 12 da [verificação da importação](../tech-spec/VERIFICACAO-IMPORTACAO.md).
### Alterado
- `BaseActionBar`: abaixo de 640 px, o texto fica em cima e os dois botões ficam lado a lado quando cabem. Barras com três botões não mudam (UI 18, Revisão 1).
- `BaseAlert floating`: fica acima da barra de ações quando ela chega ao lugar dele (UI 20, Revisão 1).
### Adicionado
- `BaseStatCard` com `compact`: para cartões 2 por linha no celular, sem ícone e com os textos quebrando a linha.
### Verificado
- Em 390 e 1280 px, antes e depois: Novo insumo, Detalhe do insumo, Trocar unidade, Nova produção, Nova contagem, Nova compra, Nova lista e Ficha técnica. No computador nada mudou.

## 2026-12-19 — Barra de ações, rolagem do erro e aviso flutuante (UI 18 a 20)
**Módulos afetados:** components (`shared/components`), consumidores: `purchasing`, `inventory`, `recipes`, `production`, `stock-count`, `team`, `movements`, `operational`, `sales`
### Adicionado
- `BaseActionBar`: o rodapé flutuante do módulo de compras como componente (`sticky bottom-4`), com os espaços `start`, `status` e `end`; `sticky=false` o deixa no fluxo; `label` o torna um grupo nomeado (UI 18).
- `BaseAlert`: o aviso `danger` + `live` rola a página até ele quando aparece fora da vista ou muda o texto (`scroll`, UI 19).
- `BaseAlert floating`: cartão de conclusão no rodapé, centralizado, que some sozinho (`duration`, 6 s) (UI 20).
### Alterado
- As cinco barras de Compras e as telas de Novo insumo, Detalhe do insumo, ficha técnica, Nova produção, Detalhe da ordem e Contagem usam a barra.
- Os avisos de sucesso de página (e as oito cópias do cartão fixo à mão) usam `floating`.
### Decisões
- Verificação no navegador (375 e 1280 px) **não feita**: fica para a skill `verify`.

## 2026-12-07 — Câmera indisponível por papel (ADR-003)
**Módulos afetados:** components (`shared/components/BaseQrScanner`), consumidores: `inventory` (app) e `stock-count` (contagem)
### Alterado
- `BaseQrScanner`: texto de câmera indisponível e de fora de HTTPS depende da prop `canTypeCode` (padrão `true`). Com `true` (admin): "Use Digitar código."; com `false` (cozinheiro e estoquista): "Chame o administrador para ler a etiqueta.". Os demais textos não mudaram. Revisão 12 da SPEC-32.
### Decisões
- O diálogo do aparelho não passa a prop: a aba "Digitar código" não existe nele. Ele segue com o texto do admin até decisão própria.

## 2026-12-04 — Perguntas do `shared` da série da contagem e da etiqueta
**Módulos afetados:** components (`shared/components`, `shared/layout`), consumidores: `inventory`, `stock-count`, `movements`
### Adicionado
- `BaseSegmentedControl`: ícone opcional em cada opção (`icon`), antes do rótulo; o rótulo longo continua terminando em reticências.
- `BaseAlert`: tom `info` (azul dos tokens `info`, ícone `Info` por padrão), para aviso informativo.
- `BaseStatCard`: espaço `caption`, no lugar da legenda em texto, para uma legenda com cor e ícone próprios.
- `meta.nav.label`: rótulo mais curto na barra lateral quando o título não cabe; o título segue na trilha.

## 2026-11-26 — Ponte do painel de ajuste de estoque (Stock-Count 14)
**Módulos afetados:** components (`shared/composables`), consumidores: `stock-count` (pede) e `movements` (host)
### Adicionado
- `shared/composables/useStockAdjustment.ts`: `useStockAdjustment` (`available`, `request`), `requestStockAdjustment` e `registerStockAdjustmentHost`. Só o contrato, sem regra de negócio, como a ponte de sessão; nenhum import de `features/`.

## 2026-11-26 — `BaseTable` em cartões (Stock-Count 13)
**Módulos afetados:** components (consumidor: `stock-count`)
### Adicionado
- `BaseTable` com `stacked` e o slot `card`: as linhas viram cartões, com os mesmos estados de carregando e vazio; opt-in, nenhuma tela que não passe a prop muda. Story `Cartoes`. Revisão 7 da UI-04.

## 2026-11-25 — UI 17 Componentes base das telas de contagem
**Módulos afetados:** components (consumidores na série `stock-count`: Stock-Count 09 e 10)
### Adicionado
- `BaseProgress`: barra de progresso com `role="progressbar"`, rótulo obrigatório, tons `brand`, `success`, `amber` e `danger` e tamanhos `md` (8 px) e `sm` (4 px); preenchimento e `aria-valuenow` limitados a 0–`max`, barra vazia com `max <= 0`.
- `BaseChipGroup`: chips de seleção múltipla sobre o `ToggleGroup` da Reka (setas, Espaço e Enter), valor na ordem das opções, zero marcados aceito, `invalid` com contorno vermelho e `aria-invalid`, quebra em duas linhas no celular.
- `BaseButton` `variant="dashed"`: contorno tracejado neutro, a cor da marca só no hover; story `Tracejado`.
### Decisões
- Na aparência, a spec foi seguida onde o frame diverge (chips, trilho da barra, raio do tracejado): lista na Revisão 1 da UI 17, para rever na verificação das telas.

## 2026-11-22 — UI 16 Linha expansível no `BaseTable`
**Módulos afetados:** components, sales
### Adicionado
- `BaseTable` com `rowExpanded` e o espaço `expanded`: uma faixa na largura toda logo abaixo da linha (a busca do "Escolher" no pareamento). Story `ComLinhaExpandida`.

## 2026-11-20 — UI 15 Barra de filtros e rodapé da tabela
**Módulos afetados:** components, inventory, transactions (movimentações), production, tech-spec, sales, team
### Adicionado
- `BaseFilterBar`: busca, filtros e uma ação numa linha quando cabem; senão a busca na largura total e todos os filtros embaixo (a ação ao lado deles, ou na linha da busca se não couber). Mede a largura real, então acompanha a barra lateral recolhida e os filtros que aparecem ou somem.
- `BaseTableFooter`: "Exibindo 1 a 10 de 124 insumos", uma nota opcional e a paginação.
### Alterado
- As 13 barras de busca usam o `BaseFilterBar`; o contador "Exibindo N ..." saiu delas e fica só no rodapé da tabela.

