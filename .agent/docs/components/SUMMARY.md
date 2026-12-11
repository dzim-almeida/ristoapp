# Componentes — Resumo da implementação

_Última atualização: 2026-11-25 (UI 17); 2026-11-22 (UI 16); 2026-11-20 (UI 15, UI-14 e os ajustes da série do `sales`); 2026-11-06 (UI-08 e UI-09, série da parte 3 do `production`)_

## O que está pronto
| Área | Entrega | Spec |
|------|---------|------|
| Tokens | `style.css`: cores com o hex exato do Figma, fontes (Inter, Plus Jakarta Sans, Playfair Display, auto-hospedadas), sombras, `text-caption` e `text-2xs` | UI-01 |
| Tokens | `shadow-popover`, animações de menu e gaveta, área interna (`app-background`, `sidebar`, `surface-strong`, `avatar-text`, `primary-ring`, `overlay`) e destaque (`highlight`, `highlight-border`) | UI-02, UI-03 |
| Componentes | `BaseAlert`, `BaseBadge`, `BaseButton`, `BaseCard`, `BaseCheckbox`, `BaseField`, `BaseIconTile`, `BaseInput`, `BaseLink` (com `subtle` e `xs`), `BasePasswordInput`, `BaseSectionHeader`, `BaseSpinner`, `BrandLogo` (com `mark`) | UI-01 |
| Menu suspenso | `BaseDropdownMenu` + `Item`, `Label`, `Separator`, `RadioGroup`, `RadioItem` (Reka UI), item desabilitado focável (D2), um só destaque para teclado e mouse | UI-02 |
| Primitivos do layout | `BaseAvatar` (+ `getInitials`), `BaseIconButton` (`hoverTone`), `BaseBreadcrumb`, `BaseTooltip` (`decorative`) + `BaseTooltipProvider`, `BaseDrawer` | UI-03 |
| Layout principal | `shared/layout/MainLayout/`: sidebar fixa (recolhível, preferência no navegador), gaveta abaixo de 1024 px, header com breadcrumb, sino desabilitado e menu do usuário, footer, "Pular para o conteúdo" e foco no conteúdo a cada navegação | UI-03 |
| Navegação | Contrato de `meta` (`title`, `nav`), `HOME_ROUTE_NAME`, `LOGOUT_ROUTE_NAME`, `useNavigation`, `useSidebar`, `useCurrentUser` (fornecido pelo `main.ts`) | UI-03 |
| Logout | Rota `/sair` em `features/auth/route.ts`; a guarda não interfere numa navegação pendente para rota pública | UI-03 |
| Ícones do navegador | `favicon.svg`, `favicon.ico` (16/32/48) e `apple-touch-icon.png` (180), ligados no `index.html` | UI-03 |
| Lint | `eslint.config.js` mínimo e `npm run lint`: só `shared/components/` importa `reka-ui` | UI-02 |
| Diálogos | `BaseDialog` (foco no corpo, `dismissible`, rodapé cinza, evento `close`) e `BaseConfirmDialog` (`alertdialog`, foco em "Cancelar", `loading`, não fecha no `confirm`) | UI-04 |
| Dados | `BaseSelect` (opção `null`, opção desabilitada focável, `BaseField`, ação no fim da lista), `BaseTable` (genérica, slots `cell-{key}`, carregando, vazio, linha atenuada, primeira coluna fixa), `BasePagination` (some com uma página, reticências, "Página X de Y") | UI-04 |
| Formulário e indicadores | `BaseOptionCardGroup` + `BaseOptionCard` (rádio em cartões, tom por opção), `BaseStatCard`, `BaseCopyButton` (confirmação e falha honesta), `BaseSkeleton` | UI-04 |
| Campos numéricos e texto | `BaseTextarea` (contador), `BaseDecimalInput` (pt-BR sobre `vue-currency-input`, `v-model` em string ponto fixo, sufixo decorativo, `alignEnd`), `BaseSegmentedControl` (Reka `RadioGroup`, `block`), `BaseStatCard` com `interactive`/`pressed` (botão de alternar), `BaseInput` com `align` | UI-05 |
| Decimais | `shared/utils/decimal.ts`: `formatDecimal`, `formatMoney`, `multiplyDecimal` (BigInt), `compareDecimal`, `addDecimal`, sem `Number` | UI-05, Transactions 06 |
| Período e busca | `BaseDateRangePicker` (`DateRangePicker` da Reka, pt-BR, `YYYY-MM-DD` na entrada e na saída, `max`, `label` por `aria-labelledby`), `BaseCombobox` (sugestões entregues pela tela, carregando, vazio, dica, limpar); `@internationalized/date` declarado | UI-06 |
| Painel lateral | `BaseDrawer` `variant="panel"`: cabeçalho fixo com descrição, corpo rolável, slot `footer`, largura `lg` (460 px; tela inteira abaixo de 640 px) | UI-06 |
| Tons | `violet`, `amber`, `info` (`BaseBadge`, com `dot`) e `violet`, `amber` (`BaseIconTile`); tokens `secret` e `secret-text`; animações de diálogo | UI-04 |
| Storybook | Stories de todos os componentes; layout em "Layout/MainLayout" (desktop, recolhida, tablet, celular, gaveta e menu abertos) | UI-01 a UI-03 |
| Testes | 474 no frontend; `index.test.ts` confere o elemento raiz dos 39 componentes exportados (com as exceções justificadas) | UI-01 a UI-04 |
| Lotes | `BaseQrScanner` (câmera com `BarcodeDetector` e o polyfill `barcode-detector`, `qr-decoder.ts`), `BaseLotCodeInput` (prefixo do ano editável, Enter busca) | UI-08 |
| Etiquetas | `BaseLabel` (60 × 40 mm em `--label-mm`, escala na tela), `BaseQrCode` (`qrcode`), `useLabelPrint` (`@page` só durante a impressão, `afterprint`), `shared/utils/lot-qr.ts` (`parseLotQr`), `ApiError.details` | UI-09 |
| Saldo desatualizado | `StaleBalanceMarker`, `StaleBalanceCaption`, `StaleBalanceReminder` e `describeStaleBalance` (estado por props); `BaseAlert` com `actions`, `BaseTable` com `header-{key}` | UI-14 |
| Barra de filtros e rodapé da tabela | `BaseFilterBar` (uma linha quando cabe; senão busca na largura total e filtros embaixo) e `BaseTableFooter` (intervalo da página e paginação); contador só no rodapé | UI 15 |
| Linha expansível | `BaseTable` com `rowExpanded` e o espaço `expanded` (faixa na largura toda abaixo da linha) | UI 16 |
| Progresso | `BaseProgress` (`role="progressbar"`, rótulo obrigatório, tons e tamanhos `md`/`sm`, limitado a 0–`max`) | UI 17 |
| Seleção múltipla | `BaseChipGroup` (chips sobre o `ToggleGroup` da Reka, valor na ordem das opções, `invalid`) | UI 17 |
| Botão tracejado | `BaseButton` `variant="dashed"` (ações de adicionar, a cor da marca só no hover) | UI 17 |
| Ajustes da série `sales` | `BaseStatCard` `caption`; `BaseOptionCard` espaço `badge`; `BaseTable` `groupOf` e espaço `group`; `BaseCombobox` com `group`/`disabled` na opção, espaços `option` e `status` e `searchOnly` | Sales 10, 12 e 13 |

## Arquivos principais
- `frontend/src/shared/assets/style.css`: tokens (e a regra que devolve o cursor `pointer` aos botões)
- `frontend/src/shared/components/index.ts`: barril de exportação
- `frontend/src/shared/components/Base*/`: componente, teste e história por pasta
- `frontend/src/shared/components/BaseDropdownMenu/menu-styles.ts`: classes comuns dos itens do menu
- `frontend/src/shared/layout/MainLayout/`: `MainLayout.vue`, peças `App*.vue`, `navigation.ts`, `useNavigation.ts`, `useSidebar.ts`, `useCurrentUser.ts`
- `frontend/src/shared/assets/brand/`: `logo.svg`, `logo-on-dark.svg`, `logo-mark.svg`
- `frontend/eslint.config.js`, `frontend/.storybook/`, `.claude/launch.json` (Storybook e frontend no navegador do app)

## Como usar / integrar
- `import { BaseButton, BaseField, BaseInput } from '@/shared/components'`.
- Tela interna: rota filha do `MainLayout` com `meta: { title, nav: { icon, order } }` (só as de primeiro nível têm `nav`). A sidebar, o breadcrumb e o título vêm do `meta` (NAV-01 cria as rotas).
- O `MainLayout` precisa de `CURRENT_USER` fornecido (o `main.ts` já fornece); fora dele, os componentes com dica precisam de um `BaseTooltipProvider` acima.
- Menu: `<BaseDropdownMenu>` com o gatilho no slot `trigger` (um único elemento focável). Testes abrem pelo teclado, com `attachTo: document.body`.
- `reka-ui` só dentro de `shared/components/` (`npm run lint`).
- Botão só de ícone: `BaseIconButton` com `label` (nome e dica); desabilitado continua focável.
- `BasePagination` e `BaseDialog` usam `BaseIconButton`: precisam de um `BaseTooltipProvider` acima (o `MainLayout` já tem).
- Tabela: `<BaseTable :columns :rows :row-key>` com `#cell-<key>="{ row }"`; a ordem e os filtros são da tela.
- Decimais da API (string): `BaseDecimalInput` no formulário e `formatDecimal`/`formatMoney` na exibição. Nenhuma conta com `Number`; a única conta (prévia de conversão) é `multiplyDecimal`.

## Pendências conhecidas
- UI-06: teclado (Tab, setas, Enter, Esc) nas stories ainda não conferido (o axe foi feito, sem violações).
- As stories e os testes do `MainLayout` usam rotas fictícias; as rotas reais estão em "Layout/AppShell" e em `src/router.test.ts` (NAV-01).
- Roteiro manual da Etapa 5 do plano: favicon em abas claras e escuras e no iPad real, leitor de tela, movimento reduzido ativado no sistema.
- Versão do símbolo e do logotipo para fundo escuro (junto com o tema escuro).
- Cargo do usuário: `toCurrentUser` devolve `role: null` até o módulo de cargos (`TODO(cargos)`).
- Validar com o design as divergências D1–D13 da UI-01 §9 (placeholder D5 e borda do checkbox D6).
- UI-04: validar pelas stories os estados não desenhados (paginação, select aberto, carregamento, vazio) e as divergências da Revisão 1 (selo `brand` e "ATIVO" mantidos por contraste).
- UI 17: divergências de aparência entre a spec e os frames `1090:2` e `1106:2` (chips, trilho da barra, raio do tracejado), na Revisão 1 da spec; rever com o design nas telas de contagem.
- UI-08 e UI-09: câmera e impressão reais não verificadas no container (decisão 87 da parte 3); conferir no tablet e na impressora de etiquetas.
