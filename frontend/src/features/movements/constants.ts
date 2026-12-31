import type { BadgeTone, SelectOption } from '@/shared/components'

import type { ItemKind, LossCause, LossesQuery, LossPeriod, LossSituation, MovementOrigin, MovementsQuery, MovementType, MovementTypeFilter, Period, PeriodPreset, Unit } from './types'

/**
 * Query keys start with 'inventory': one invalidation of ['inventory'] after a movement
 * reaches the stock screens and these, without one feature importing the other (D1).
 */
/** Last part of the reversal preview key: a reversal reloads the stock, but not the preview it just used. */
export const REVERSAL_PREVIEW_KEY = 'reversal-preview'

export const movementsKeys = {
  // Under 'inventory' too: an Entrada or a loss reloads every screen of the stock (D1)
  losses: (query: LossesQuery, admin: boolean) => ['inventory', 'declared-losses', 'list', query, admin] as const,
  lossesSummary: (admin: boolean) => ['inventory', 'declared-losses', 'summary', admin] as const,
  all: ['inventory', 'movements'] as const,
  list: (query: MovementsQuery) => ['inventory', 'movements', 'list', query] as const,
  summary: (period: Period) => ['inventory', 'movements', 'summary', period] as const,
  categoryOptions: ['inventory', 'movements', 'category-options'] as const,
  itemSearch: (term: string, kind: 'raw' | 'any' = 'raw') => ['inventory', 'movements', 'item-search', term, kind] as const,
  lossItemSearch: (term: string) => ['inventory', 'declared-losses', 'item-search', term] as const,
  item: (itemId: string) => ['inventory', 'movements', 'item', itemId] as const,
  reversalPreview: (movementId: string) => ['inventory', 'movements', movementId, REVERSAL_PREVIEW_KEY] as const,
  /** The suppliers of an item for the Entrada (Transactions 23). */
  itemSuppliers: (itemId: string) => ['inventory', 'movements', 'item-suppliers', itemId] as const,
  /** "Minhas movimentações" (Inventory 34). */
  mine: (page: number) => ['inventory', 'movements', 'mine', page] as const,
}

export const MOVEMENTS_PAGE_SIZE = 20
export const SEARCH_MAX = 120
export const SEARCH_DEBOUNCE_MS = 300

/** What a "tipo" of the URL asks the API (Transactions 20 §6.2). */
export interface TypeFilterQuery {
  type: MovementType
  itemKind?: ItemKind
  origin?: MovementOrigin
}

/** URL word → API filters. The old words (saida, perda, ajuste...) fall back to every type. */
export const TYPE_FILTERS: Record<MovementTypeFilter, TypeFilterQuery> = {
  entrada: { type: 'purchase' },
  'consumo-contagem': { type: 'count_consumption', itemKind: 'raw' },
  'saida-sem-leitura': { type: 'count_consumption', itemKind: 'semi_prepared' },
  'sobra-contagem': { type: 'count_surplus' },
  'leitura-etiqueta': { type: 'label_use' },
  'devolucao-etiqueta': { type: 'label_return' },
  'consumo-producao': { type: 'production_use', origin: 'production' },
  'entrada-producao': { type: 'production_output' },
  // The old manual Perda has the same type: the filter brings both (J03)
  descarte: { type: 'waste' },
  estorno: { type: 'reversal' },
  'ajuste-custo': { type: 'cost_adjustment' },
  'troca-unidade': { type: 'unit_change' },
}

/** Badge of a line: label and tone (J03). */
export interface TypeBadge {
  label: string
  tone: BadgeTone
}

/** Types an operation writes today, plus the ones left only in the history (J03). */
export const TYPE_BADGES = {
  purchase: { label: 'Entrada', tone: 'success' },
  countConsumption: { label: 'Consumo da contagem', tone: 'danger' },
  withoutReading: { label: 'Saída sem leitura', tone: 'danger' },
  countSurplus: { label: 'Sobra da contagem', tone: 'info' },
  labelUse: { label: 'Leitura de etiqueta', tone: 'danger' },
  labelReturn: { label: 'Devolução de etiqueta', tone: 'info' },
  productionUse: { label: 'Consumo em produção', tone: 'neutral' },
  productionOutput: { label: 'Entrada de produção', tone: 'success' },
  discard: { label: 'Descarte', tone: 'danger' },
  reversal: { label: 'Estorno', tone: 'amber' },
  // A correction, as the reversal: neither an entry nor an exit (Transactions 24 D2)
  costAdjustment: { label: 'Ajuste de custo', tone: 'amber' },
  unitChange: { label: 'Troca de unidade', tone: 'amber' },
  // History only
  exit: { label: 'Saída', tone: 'neutral' },
  loss: { label: 'Perda', tone: 'neutral' },
  adjustment: { label: 'Ajuste', tone: 'neutral' },
  saleConsumption: { label: 'Consumo de vendas', tone: 'neutral' },
  initialBalance: { label: 'Saldo inicial', tone: 'brand' },
} as const satisfies Record<string, TypeBadge>

export const TYPE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos os tipos' },
  { value: 'entrada', label: 'Entrada' },
  { value: 'consumo-contagem', label: 'Consumo da contagem' },
  { value: 'saida-sem-leitura', label: 'Saída sem leitura' },
  { value: 'sobra-contagem', label: 'Sobra da contagem' },
  { value: 'leitura-etiqueta', label: 'Leitura de etiqueta' },
  { value: 'devolucao-etiqueta', label: 'Devolução de etiqueta' },
  { value: 'consumo-producao', label: 'Consumo em produção' },
  { value: 'entrada-producao', label: 'Entrada de produção' },
  { value: 'descarte', label: 'Descarte' },
  { value: 'estorno', label: 'Estorno' },
  { value: 'ajuste-custo', label: 'Ajuste de custo' },
  { value: 'troca-unidade', label: 'Troca de unidade' },
]

/** Origin of the lines (production decision 27). */
export const ORIGIN_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as origens' },
  { value: 'stock_count', label: 'Contagem' },
  { value: 'production', label: 'Produção' },
  { value: 'sales', label: 'Vendas (antigas)' }, // only old records: sales no longer write off (decision 267)
  { value: 'purchasing', label: 'Compras' },
]

/** URL word of each origin (the URL stays in Portuguese). */
export const ORIGIN_QUERY: Record<MovementOrigin, string> = {
  production: 'producao',
  sales: 'vendas',
  stock_count: 'contagem',
  purchasing: 'compras',
}

/** The order page, written as text: features do not import each other (Transactions 12 §5). */
export const ORDER_ROUTE_NAME = 'producao-ordem'
/** The posting page, written as text: features do not import each other (Transactions 12 §5). Route of Sales 10. */
export const POSTING_ROUTE_NAME = 'vendas-lancamento'
/** The lot page of Produções, written as text (Transactions 14). */
export const LOT_ROUTE_NAME = 'producao-lote'
/** Lotes e Validade of Produções, written as text: "Ver lote" of Minhas movimentações (Inventory 34). */
export const LOTS_ROUTE_NAME = 'producao-lotes'
/** The purchase page, written as text: features do not import each other (Transactions 12 §5, Transactions 22). */
export const PURCHASE_ROUTE_NAME = 'compras-compra'
/** The result of a stock count, written as text (Transactions 20). */
export const COUNT_RESULT_ROUTE_NAME = 'contagem-resultado'

/** Lines of a production order never change (production decision 25). */
export const PRODUCTION_NOT_REVERSIBLE = 'Lançamentos de ordens de produção não podem ser estornados.'

/** Lines of a sale posting are reversed only with the posting (Transactions 16 D6). */
export const SALE_NOT_REVERSIBLE =
  'Lançamentos de vendas só podem ser estornados pelo lançamento inteiro, na tela de Vendas.'

/** Lines of a stock count are undone only by reversing the count (Stock-Count 17). */
export const COUNT_NOT_REVERSIBLE = 'Lançamentos da contagem só são desfeitos pelo estorno da contagem inteira.'

/** Entradas of a purchase are reversed only through the purchase (Inventory 54 §4.2, `PURCHASE_MOVEMENT_NOT_REVERSIBLE`). */
export const PURCHASE_NOT_REVERSIBLE = 'Entradas de compras só podem ser estornadas pela compra, em Compras.'

/** Saída, Perda and Ajuste left the app (Inventory 29): the old shortcuts and the bridge say so (J03). */
export const MANUAL_MOVEMENT_GONE = 'Este atalho não abre mais a gaveta. Use o botão "Nova movimentação".'

/** "Este mês", as the J01 frame. */
export const DEFAULT_PERIOD: PeriodPreset = 'mes'

export const PERIOD_OPTIONS: { value: PeriodPreset; label: string }[] = [
  { value: 'hoje', label: 'Hoje' },
  { value: '7-dias', label: 'Últimos 7 dias' },
  { value: 'mes', label: 'Este mês' },
  { value: 'personalizado', label: 'Personalizado' },
]

/** Labels of the units the API sends in item.unit (quantity_unit already comes labeled). */
export const UNIT_LABELS: Record<string, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

// --- "Nova Movimentação" (Transactions 06) -----------------------------------------------------

export const REASON_MIN = 3
export const REASON_MAX = 200
export const NOTES_MAX = 1000
export const ITEM_SEARCH_MIN = 2
export const ITEM_SEARCH_SIZE = 10

export const DRAWER_DESCRIPTION = 'Entrada, saída, perda ou ajuste do estoque, lançados pelo admin ou pelo estoquista.'
/** Transactions 21: what the manual lines of the drawer write in the ledger. */
export const DRAWER_NOTICE = 'Saída, Perda e Ajuste entram no livro com a data de hoje e com o nome de quem lançou.'
export const RECEIVED_HINT =
  'A data e a hora do recebimento decidem se a compra entra na contagem em andamento ou na semana seguinte. Não pode ser no futuro.'

/** Description of the "Entrada" card for a semi-prepared item (Inventory 13 §3). */
export const PURCHASE_DISABLED_HINT = 'Insumos produzidos não recebem entrada por compra.'

// --- packages of the entry (Transactions 09) -----------------------------------------------------

/** Value of a package in the unit-or-package select: "package:{id}" (D1). */
export const PACKAGE_VALUE_PREFIX = 'package:'
/** After the stock unit of the item, as the Figma ("Padrão do Sistema"). */
export const DEFAULT_UNIT_MARK = ' • Padrão do estoque'
export const NO_ACTIVE_PACKAGES_HINT = 'Sem fardos ativos. Cadastre no detalhe do insumo.'

/** Units the item takes, by its base unit (decision 22): the same quantity only. */
export const UNITS_BY_BASE: Record<'g' | 'ml' | 'un', { value: Unit; label: string }[]> = {
  g: [
    { value: 'kg', label: 'Quilograma (kg)' },
    { value: 'g', label: 'Grama (g)' },
  ],
  ml: [
    { value: 'l', label: 'Litro (L)' },
    { value: 'ml', label: 'Mililitro (ml)' },
  ],
  un: [{ value: 'un', label: 'Unidade (un)' }],
}

/** Roles shown as the "Responsável" (own labels: no import from features/team, D5). */
export const ROLE_LABELS: Record<string, string> = { admin: 'Administrador', stockist: 'Estoquista', cook: 'Cozinheiro' }

// --- declared losses (Transactions 20) ---------------------------------------------------------

export const LOSSES_PAGE_SIZE = 20

/** The order of LossCause, as the chips of B07. */
export const LOSS_CAUSE_LABELS: Record<LossCause, string> = {
  spoiled: 'Estragou',
  dropped: 'Queda ou quebra',
  contamination: 'Contaminação',
  prep_error: 'Erro de preparo',
  other: 'Outro',
}

export const LOSS_CAUSE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as causas' },
  ...(Object.entries(LOSS_CAUSE_LABELS) as [LossCause, string][]).map(([value, label]) => ({ value, label })),
]

export const LOSS_PERIOD_OPTIONS: { value: LossPeriod; label: string }[] = [
  { value: 'mes', label: 'Este mês' },
  { value: '7-dias', label: 'Últimos 7 dias' },
  { value: 'hoje', label: 'Hoje' },
  { value: 'tudo', label: 'Todo o período' },
]

/** Tone of each situation (H01): "Maior que a saída" in amber, the cancelled one muted. */
export const LOSS_SITUATION_TONES: Record<LossSituation, BadgeTone> = {
  open: 'info',
  counted: 'success',
  exceeds: 'amber',
  cancelled: 'neutral',
}

export const LOSS_BANNER = 'A perda declarada só explica a diferença da contagem. Ela não tira nada do estoque.'
export const LOSS_FUTURE = 'A data da perda não pode estar no futuro.'
export const LOSS_NOT_YOURS = 'Só quem declarou pode corrigir antes da contagem ser validada.'
export const LOSS_CLOSED = 'A contagem já foi validada. Só o administrador pode corrigir.'


// --- supplier of the Entrada (Transactions 23 §8.1) ----------------------------------------------
export const NO_SUPPLIER_LABEL = 'Sem fornecedor'
export const SUPPLIER_LOADING_LABEL = 'Carregando fornecedores…'
export const SUPPLIERS_LOAD_ERROR = 'Não foi possível carregar os fornecedores. Você pode registrar sem fornecedor.'
export const NO_LINKED_SUPPLIER = 'Nenhum fornecedor ativo vinculado a este insumo.'
export const LINK_SUPPLIER_LABEL = 'Vincular no detalhe do insumo'
export const SUPPLIER_INACTIVE_MESSAGE = 'Este fornecedor está inativo. Escolha outro ou registre sem fornecedor.'
export const SUPPLIER_GONE_MESSAGE = 'Este fornecedor não existe mais. Escolha outro ou registre sem fornecedor.'
/** The detail of the item, by route name: features do not import each other. */
export const ITEM_DETAIL_ROUTE_NAME = 'estoque-insumo'
