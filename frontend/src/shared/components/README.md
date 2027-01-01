# `frontend/src/shared/components/` — Componentes base (design system)

> Os componentes `Base*` e os blocos do aparelho compartilhado.

## Propósito

As telas importam daqui pelo barrel: `import { BaseButton } from '@/shared/components'`. Cada componente vive na própria pasta, com `.vue`, teste e story. Estilo fiel ao Figma, sem regra de negócio.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `index.ts` | Barrel: reexporta cada componente e os tipos dele |
| `BaseButton`, `BaseIconButton`, `BaseLink`, `BaseCopyButton` | Ações (o `BaseButton` tem as variantes `primary`, `secondary`, `ghost` e `dashed`) |
| `BaseField`, `BaseInput`, `BasePasswordInput`, `BaseTextarea`, `BaseSelect`, `BaseCombobox`, `BaseCheckbox`, `BaseDecimalInput`, `BaseLotCodeInput`, `BaseDateRangePicker`, `BaseOptionCardGroup`, `BaseSegmentedControl` | Campos de formulário e escolhas |
| `BaseChipGroup` | Chips de seleção múltipla (os dias da semana da rotina de contagem), sobre o `ToggleGroup` da Reka (UI 17) |
| `BaseProgress` | Barra de progresso acessível (`role="progressbar"`, rótulo obrigatório); o texto da porcentagem é da tela (UI 17) |
| `BaseDialog`, `BaseConfirmDialog`, `BaseDrawer`, `BaseDropdownMenu`, `BaseTooltip` | Sobreposições. O `BaseDrawer` também sobe de baixo (`side="bottom"`, só com `variant="panel"`, UI 22) |
| `BasePopover` | Painel suspenso genérico: o botão vem no espaço `trigger`, o conteúdo no padrão; rola dentro da janela (UI 22) |
| `BaseFilterBar` | Barra de busca e filtros (e uma ação no fim): uma linha quando cabe; senão a busca na largura total e os filtros embaixo (UI 15) |
| `BaseActionBar` | Barra de ações no fim da página: cartão que gruda no fim da janela enquanto a página é mais alta (`sticky bottom-4`), com os espaços `start` (saída ou ação destrutiva), `status` (texto curto, `aria-live`) e `end` (ações de avanço); no celular, o texto em cima e os botões lado a lado quando cabem; `sticky=false` a deixa no fluxo (UI 18) |
| `BaseTableFooter` | Rodapé da tabela: "Exibindo 1 a 10 de 124 insumos", uma nota opcional e a paginação (UI 15) |
| `BaseTable`, `BasePagination`, `BaseBadge`, `BaseStatCard`, `BaseCard`, `BaseAvatar`, `BaseIconTile`, `BaseSectionHeader`, `BaseEmptyState`, `BaseBreadcrumb`, `BaseAlert` | Exibição de dados e estruturas de página |
| `ImportFileUpload` | Envio de planilha CSV ou Excel (arrastar ou escolher), usado pela importação de insumos, de movimentações e de vendas; o limite de linhas vem de `maxRows`; `contents`, `errorList`, `readingText` e o espaço `error-action` são opcionais (UI 21) |
| `BaseSkeleton`, `BaseSpinner` | Carregamento |
| `BaseQrCode`, `BaseQrScanner`, `BaseLabel` | QR Code, leitura por câmera e etiqueta sanitária de 60 x 40 mm (genérica: a feature monta as linhas) |
| `BrandLogo` | Marca |
| `OperatorGrid`, `OperatorStrip`, `PinInput`, `PinPad` | Aparelho compartilhado: escolha do operador (ordem LIFO) e PIN |
| `OperatorStep` | O passo "Responsável e PIN" do aparelho, com as recusas do PIN (movido da `production`, Operational 10 D2) |

## Dependências

- Não importa de `features/`.
- Quem usa: todas as features e `shared/layout`.

## Testes

Testes e stories ao lado do código; `index.test.ts` confere o barrel. Rodar: `cd frontend && npx vitest run src/shared/components`.

## Docs e specs

- [`components/SUMMARY.md`](../../../../.agent/docs/components/SUMMARY.md): estado atual
- [`specs/components/`](../../../../.agent/specs/components/README.md): UI-01 a UI 22
- [Skill `design`](../../../../.agent/skills/design/SKILL.md): como implementar a partir do Figma
