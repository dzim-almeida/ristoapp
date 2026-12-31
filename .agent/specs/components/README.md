# Specs de Componentes (série UI) — RistoApp

Specs dos componentes base do frontend (`frontend/src/shared/components/`), dos tokens de design (`shared/assets/style.css`) e dos layouts compartilhados (`shared/layout/`). Servem o sistema inteiro, não só uma feature.

**Como usar este índice:** encontre a tarefa ou o arquivo nas tabelas abaixo e abra **só a spec e a seção indicadas**.

---

## 1. Mapa das specs

> A UI-04 faz parte da série da gestão de equipe. Ordem de implementação: [roteiro do `team`](../team/ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Situação | O que entrega |
|------|---------|----------|---------------|
| UI-01 | [`SPEC-01-BASE-COMPONENTS-UI.md`](./completed/SPEC-01-BASE-COMPONENTS-UI.md) | Concluída (revisão 6) | Tokens de design, fontes, 13 componentes `Base*`, Storybook; `BrandLogo` com a variante `mark` (revisão 6) |
| UI-02 | [`SPEC-02-BASE-DROPDOWN-MENU-UI.md`](./completed/SPEC-02-BASE-DROPDOWN-MENU-UI.md) | Concluída | `reka-ui`, menu suspenso (seis peças), regra de lint, complementos do jsdom |
| UI-03 | [`SPEC-03-BASE-MAIN-LAYOUT-UI.md`](./completed/SPEC-03-BASE-MAIN-LAYOUT-UI.md) | Concluída | `BaseAvatar`, `BaseIconButton`, `BaseBreadcrumb`, `BaseTooltip`, `BaseDrawer`, `MainLayout` responsivo, contrato de navegação, favicon |
| UI-04 | [`SPEC-04-BASE-DIALOG-DATA-UI.md`](./completed/SPEC-04-BASE-DIALOG-DATA-UI.md) | Concluída (revisão 1) | `BaseDialog`, `BaseConfirmDialog`, `BaseSelect`, `BaseTable`, `BasePagination`, `BaseOptionCardGroup`, `BaseStatCard`, `BaseCopyButton`, `BaseSkeleton`; tons novos em `BaseBadge` e `BaseIconTile` |
| UI-05 | [`SPEC-05-FORM-INPUTS-UI.md`](./completed/SPEC-05-FORM-INPUTS-UI.md) | Concluída (2026-10-08) | `BaseTextarea`, `BaseDecimalInput`, `BaseSegmentedControl`, `BaseStatCard` clicável, `shared/utils/decimal.ts` (série do `inventory`, [roteiro](../inventory/ROTEIRO-IMPLEMENTACAO.md)) |
| UI-06 | [`SPEC-06-DATE-RANGE-COMBOBOX-UI.md`](./completed/SPEC-06-DATE-RANGE-COMBOBOX-UI.md) | Concluída | `BaseDateRangePicker`, `BaseCombobox`, `BaseDrawer` com variante `panel` (série do `transactions`, [roteiro](../transactions/ROTEIRO-IMPLEMENTACAO.md)) |
| UI-07 | [`SPEC-07-FIGMA-PARITY-MOVEMENTS-UI.md`](./completed/SPEC-07-FIGMA-PARITY-MOVEMENTS-UI.md) | Concluída | `BaseStatCard` e cartão de opção `compact` no padrão do Figma, tom `success`, `BaseIconTile` `look`, alternador que corta texto longo, painel sem a dica "Fechar" ao abrir (remodelação de Movimentações) |
| UI-08 | [`SPEC-08-QR-READER-CODE-FIELD-UI.md`](./completed/SPEC-08-QR-READER-CODE-FIELD-UI.md) | Concluída (2026-11-06) | `BaseQrScanner`, `BaseLotCodeInput` e `parseLotQr` (série da [parte 3 do `production`](../production/README.md#5-parte-3--lotes-validade-e-etiquetas-planejada)) |
| UI-09 | [`SPEC-09-LABEL-PRINT-UI.md`](./completed/SPEC-09-LABEL-PRINT-UI.md) | Concluída (2026-11-06) | `BaseQrCode`, `BaseLabel` 60×40 e `useLabelPrint` (série da [parte 3 do `production`](../production/README.md#5-parte-3--lotes-validade-e-etiquetas-planejada)) |

**Numeração:** componentes futuros continuam a série (Select passa a UI-04, ver UI-02). A navegação entre módulos tem série própria: [`../nav/README.md`](../nav/README.md).

---

### Série do `operational`

Specs deste módulo na série do Modo Operacional ([acordo](../../docs/operational/ACORDO.md) revisado em 2026-11-13). Ordem da série inteira no [roteiro do `operational`](../operational/ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| UI 11 | [`SPEC-11-PIN-INPUT-PAD-UI.md`](./completed/SPEC-11-PIN-INPUT-PAD-UI.md) | Frontend | Concluída | `PinInput`, `PinPad` e `useTouchInput` |
| UI 12 | [`SPEC-12-OPERATOR-PICKER-UI.md`](./completed/SPEC-12-OPERATOR-PICKER-UI.md) | Frontend | Concluída | `OperatorStrip` e `OperatorGrid` |
| UI 13 | [`SPEC-13-DEVICE-LAYOUT-UI.md`](./completed/SPEC-13-DEVICE-LAYOUT-UI.md) | Frontend | Concluída | `DeviceLayout`, a casca do aparelho |

### Série do `sales`

Specs deste módulo na série de Vendas e baixa de estoque ([acordo](../../docs/sales/ACORDO.md), [roteiro](../sales/ROTEIRO-IMPLEMENTACAO.md)). Escritas em 2026-11-18.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| UI-14 | [`SPEC-14-STALE-BALANCE-NOTICE-UI.md`](./completed/SPEC-14-STALE-BALANCE-NOTICE-UI.md) | Frontend | Concluída | Marcador, legenda e lembrete de saldo desatualizado em `shared/components` |
| UI 15 | [`SPEC-15-FILTER-BAR-UI.md`](./completed/SPEC-15-FILTER-BAR-UI.md) | Frontend | Concluída (2026-11-20) | `BaseFilterBar` (busca na largura total quando os filtros não cabem) e `BaseTableFooter` (contador só no rodapé da tabela) nas 13 barras |
| UI 16 | [`SPEC-16-TABLE-EXPANDED-ROW-UI.md`](./completed/SPEC-16-TABLE-EXPANDED-ROW-UI.md) | Frontend | Concluída (2026-11-22) | `BaseTable` com `rowExpanded` e o espaço `expanded`: uma faixa na largura toda abaixo da linha (busca do pareamento) |
| UI 17 | [`SPEC-17-COUNT-BASE-COMPONENTS-UI.md`](./completed/SPEC-17-COUNT-BASE-COMPONENTS-UI.md) | Frontend | Concluída | `BaseProgress`, `BaseChipGroup` (seleção múltipla) e a variante tracejada do `BaseButton`, que as telas de contagem pedem (série `stock-count`) |
| UI 18 | [`SPEC-18-ACTION-BAR-UI.md`](./completed/SPEC-18-ACTION-BAR-UI.md) | Frontend | Concluída (2026-12-19) | `BaseActionBar`: o rodapé flutuante de compras vira um componente só e é aplicado ao módulo de compras |
| UI 19 | [`SPEC-19-ALERT-SCROLL-UI.md`](./completed/SPEC-19-ALERT-SCROLL-UI.md) | Frontend | Concluída (2026-12-19) | `BaseAlert` de erro (`danger` + `live`) rola a página até aparecer |
| UI 20 | [`SPEC-20-ALERT-FLOATING-UI.md`](./completed/SPEC-20-ALERT-FLOATING-UI.md) | Frontend | Concluída (2026-12-19) | `BaseAlert floating`: o aviso de conclusão flutua no rodapé e some sozinho, no lugar do cartão no topo |

### Série da remodelagem de vendas

Ordem no [roteiro](../sales/ROTEIRO-IMPLEMENTACAO-REMODELAGEM.md).

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| UI 21 | [`SPEC-21-IMPORT-FILE-UPLOAD-SLOTS-UI.md`](./completed/SPEC-21-IMPORT-FILE-UPLOAD-SLOTS-UI.md) | Frontend | Concluída (2026-12-31) | `ImportFileUpload` com conteúdo lido, lista de erros e ação opcionais |

### Série do `dashboard`

Ordem no [índice do Painel](../dashboard/README.md) §1.1.

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| UI 22 | [`SPEC-22-DASHBOARD-BASE-UI.md`](./SPEC-22-DASHBOARD-BASE-UI.md) | Frontend | Backlog (aprovada em 2026-12-31) | Tokens de gráfico, `BaseStatCard` `lg`, `BasePopover`, `BaseDrawer` inferior e `useScreen` em `shared` |

## 2. Dependências e ordem de implementação

| Spec | Depende de | Por quê |
|------|------------|---------|
| UI-02 | UI-01 | Tokens, `BaseBadge`, `BaseButton` e a convenção de componentes |
| UI-03 | UI-01 (rev. 6), UI-02, Specs 10 e 12 (auth) | Símbolo na sidebar recolhida; menu do usuário; `reka-ui`; sessão e logout |

---

## 3. Roteamento por tarefa

| Preciso... | Onde |
|------------|------|
| Saber qual token de cor, fonte, sombra ou raio usar | UI-01 §7 (revisões 4 e 5); UI-02 §7; UI-03 §7 |
| Conhecer as convenções dos componentes (props, acessibilidade, estilo) | UI-01 §8; UI-02 §8; UI-03 §8 |
| Ver divergências do Figma já decididas | UI-01 §9; UI-02 §9; UI-03 §9 |
| Usar o logotipo ou o símbolo | UI-01 §10.13 (revisão 6) |
| Criar um menu de ações ou de opções | UI-02 §10 |
| Escrever testes que abrem menus, dicas ou gavetas | UI-02 §11 |
| Montar uma tela interna dentro do layout | UI-03 §10.7, §10.13; NAV-01 |
| Mudar a sidebar, o header ou o footer | UI-03 §10.10 a §10.12 |
| Trocar o favicon | UI-03 §10.14 |

## 4. Roteamento por arquivo

| Arquivo | Spec |
|---------|------|
| `frontend/src/shared/assets/style.css` | UI-01 §7; UI-02 §7; UI-03 §7 |
| `frontend/src/shared/components/index.ts` e `index.test.ts` | UI-01; UI-02 §10.1; UI-03 §10.4, §10.5 |
| `frontend/src/shared/components/Base*/` (UI-01) | UI-01 §10 |
| `frontend/src/shared/components/BrandLogo/`, `shared/assets/brand/logo-mark.svg` | UI-01 §10.13 (revisão 6) |
| `frontend/src/shared/components/BaseDropdownMenu/` | UI-02 §10 |
| `frontend/src/shared/components/Base{Avatar,IconButton,Breadcrumb,Tooltip,Drawer}/` | UI-03 §10.1 a §10.5 |
| `frontend/src/shared/components/BaseLink/` (variante `subtle`) | UI-03 §10.6 |
| `frontend/src/shared/layout/MainLayout/` | UI-03 §10.7 a §10.13 |
| `frontend/index.html`, `frontend/public/favicon.*`, `apple-touch-icon.png` | UI-03 §10.14 |
| `frontend/.storybook/` | UI-01 (revisão 3) |

## 5. Referências de design

Frames do Figma com `node-id` em [`../../docs/components/figma/LINKS.md`](../../docs/components/figma/LINKS.md). Telas públicas (login, cadastro) e o logotipo em [`../../docs/auth/figma/`](../../docs/auth/figma/).

## 6. Ajustes da revisão

| Spec | Arquivo | Camada | Situação | O que entrega |
|------|---------|--------|----------|---------------|
| UI 10 | [`SPEC-10-ALERT-INLINE-WARNING-UI.md`](./completed/SPEC-10-ALERT-INLINE-WARNING-UI.md) | Frontend | Concluída (2026-11-10) | `BaseAlert`: uma linha alinhada ao ícone e tom `warning` (R12, R14) |
