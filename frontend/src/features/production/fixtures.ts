// Fictitious orders for the tests and the stories (Production 04 §4).
import type {
  Lot,
  LotInput,
  LotLabel,
  LotLabels,
  LotListItem,
  LotMovement,
  LotsSummary,
  Order,
  OrderItem,
  OrderListItem,
  OrderPreview,
  OrdersSummary,
  Paginated,
  PreviewItem,
  SeparationGroup,
  SeparationsSummary,
} from './types'

export const MOLHO = {
  id: '6f1c2a3b-4d5e-4f60-8a71-b2c3d4e5f601',
  code: 'REC-001',
  name: 'Molho de Tomate Rústico',
  category_name: 'Bases, Molhos & Caldos',
}
export const MASSA = {
  id: '6f1c2a3b-4d5e-4f60-8a71-b2c3d4e5f602',
  code: 'REC-004',
  name: 'Massa Fresca',
  category_name: 'Massas',
}

/** A pending order of the Molho, 15 L, opened at 13:00 on 29/10/2026 (UTC 16:00). */
export function order(fields: Partial<OrderListItem> = {}): OrderListItem {
  return {
    id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c01',
    code: 'OP-2026-084',
    created_at: '2026-10-29T16:00:00Z',
    recipe: MOLHO,
    unit: 'l',
    planned_quantity: '15.000',
    actual_quantity: null,
    status: 'pending',
    cancel_kind: null,
    low_yield: false,
    yield_variance_percent: null,
    author_name: 'Rafael Souza',
    responsible_name: 'Rafael Souza',
    separation_status: null,
    lot: null,
    ...fields,
  }
}

export const PENDING = order()
export const LOW_YIELD = order({
  id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c02',
  code: 'OP-2026-083',
  created_at: '2026-10-29T12:30:00Z',
  status: 'completed',
  planned_quantity: '10.000',
  actual_quantity: '7.000',
  low_yield: true,
  yield_variance_percent: '-30.00',
  author_name: 'Juliana Prado',
  responsible_name: 'Juliana Prado',
})
export const COMPLETED = order({
  id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c03',
  code: 'OP-2026-082',
  created_at: '2026-10-28T19:10:00Z',
  status: 'completed',
  actual_quantity: '15.000',
  yield_variance_percent: '0.00',
})
export const LOST = order({
  id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c04',
  code: 'OP-2026-081',
  created_at: '2026-10-28T14:00:00Z',
  recipe: MASSA,
  unit: 'kg',
  planned_quantity: '0.750',
  status: 'cancelled',
  cancel_kind: 'loss',
})
export const UNUSED = order({
  id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c05',
  code: 'OP-2026-080',
  created_at: '2026-10-27T11:00:00Z',
  recipe: MASSA,
  unit: 'kg',
  planned_quantity: '2.000',
  status: 'cancelled',
  cancel_kind: 'unused',
})

export const ORDERS = [PENDING, LOW_YIELD, COMPLETED, LOST, UNUSED]

export const SUMMARY: OrdersSummary = { pending_count: 4, completed_count: 14, cancelled_count: 2 }

export function page<T = OrderListItem>(items: T[], total = items.length): Paginated<T> {
  return { data: items, meta: { page: 1, page_size: 20, total_items: total, total_pages: Math.ceil(total / 20) } }
}

/** The routes the production screens link to, for the tests and the stories. */
export const PRODUCTION_TEST_ROUTES = [
  ['/producao', 'producao-visao-geral'],
  ['/producao/nova', 'producao-nova'],
  ['/producao/separacao', 'producao-separacao'],
  ['/producao/lotes', 'producao-lotes'],
  ['/producao/lotes/:lotId', 'producao-lote'],
  ['/movimentacoes', 'movimentacoes'],
  ['/producao/:orderId', 'producao-ordem'],
] as const

// --- Nova Produção (Production 05) -----------------------------------------------------------

export const CHOSEN_MOLHO = {
  id: MOLHO.id,
  code: 'REC-001',
  name: 'Molho de Tomate Rústico',
  category: { name: 'Bases, Molhos & Caldos' },
  yield_quantity: '3.000',
  yield_unit: 'l' as const,
  is_active: true,
  shelf_lives: [{ name: 'Refrigerado', shelf_life: { value: 3, unit: 'days' as const } }],
}
export const CHOSEN_MASSA = {
  id: MASSA.id,
  code: 'REC-004',
  name: 'Massa Fresca',
  category: { name: 'Massas' },
  yield_quantity: '1.000',
  yield_unit: 'kg' as const,
  is_active: true,
  shelf_lives: [{ name: 'Refrigerado', shelf_life: { value: 3, unit: 'days' as const } }],
}

const ITEM_IDS = {
  tomate: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c01',
  alho: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c02',
  ovo: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c03',
  caldo: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c04',
}

export function previewItem(
  key: keyof typeof ITEM_IDS,
  fields: Partial<PreviewItem> & { name?: string; unit?: PreviewItem['item']['unit'] } = {},
): PreviewItem {
  const { name, unit, ...rest } = fields
  return {
    item: {
      id: ITEM_IDS[key],
      name: name ?? { tomate: 'Tomate Italiano', alho: 'Alho Descascado', ovo: 'Ovo', caldo: 'Caldo Base' }[key],
      unit: unit ?? (key === 'ovo' ? 'un' : 'kg'),
      kind: 'raw',
      is_active: true,
    },
    required_quantity: '1.000',
    free_quantity: '10.000',
    status: 'available',
    separated_quantity: null,
    ...rest,
  }
}

export function preview(items: PreviewItem[], fields: Partial<OrderPreview> = {}): OrderPreview {
  return {
    orders: [
      {
        recipe: MOLHO,
        unit: 'l',
        quantity: '3.000',
        recipe_yield_quantity: '3.000',
        items,
        status: items.some((item) => item.status === 'missing')
          ? 'missing'
          : items.some((item) => item.status === 'partial')
            ? 'partial'
            : 'available',
      },
    ],
    items,
    can_open: items.every((item) => item.status === 'available'),
    ...fields,
  }
}

// --- detail (Production 06) -------------------------------------------------------------------

const MOLHO_ITEM = {
  id: '7f8e9d0c-1b2a-4c3d-8e4f-5a6b7c8d9e0f',
  name: 'Molho de Tomate Rústico',
  unit: 'l' as const,
  kind: 'semi_prepared' as const,
  is_active: true,
}

export function orderItem(key: 'tomate' | 'alho', fields: Partial<OrderItem> = {}): OrderItem {
  return {
    item: previewItem(key).item,
    required_quantity: key === 'tomate' ? '45.000' : '0.750',
    balance_quantity: key === 'tomate' ? '50.000' : '2.000',
    status: 'available',
    posted_total_value: null,
    posted_unit_cost: null,
    separated_quantity: null,
    missing_quantity: null,
    suggested_lot: null,
    planned_lots: [],
    consumed_lots: [],
    ...fields,
  }
}

/** The detail of PENDING (Molho 15 L): Tomate and Alho available, no values yet. */
export function orderDetail(fields: Partial<Order> = {}): Order {
  return {
    ...PENDING,
    recipe_yield_quantity: '3.000',
    output_item: MOLHO_ITEM,
    closed_at: null,
    closed_by_name: null,
    loss_category: null,
    justification: null,
    items: [orderItem('tomate'), orderItem('alho')],
    real_cost: null,
    real_unit_cost: null,
    theoretical_cost: null,
    theoretical_unit_cost: null,
    theoretical_missing_cost: null,
    loss_cost: null,
    shelf_lives: [],
    lot: null,
    ...fields,
  }
}

const posted = (key: 'tomate' | 'alho', value: string, cost: string) =>
  orderItem(key, { balance_quantity: null, status: null, posted_total_value: value, posted_unit_cost: cost })

/** Completed with 10,5 of 15 L (−30%), as the admin sees it. */
export const COMPLETED_DETAIL = orderDetail({
  status: 'completed',
  actual_quantity: '10.500',
  yield_variance_percent: '-30.00',
  low_yield: true,
  closed_at: '2026-10-29T19:30:00Z',
  closed_by_name: 'Rafael Souza',
  items: [posted('tomate', '360.00', '8.0000'), posted('alho', '22.50', '30.0000')],
  real_cost: '382.50',
  real_unit_cost: '36.4286',
  theoretical_cost: '397.55',
  theoretical_unit_cost: '26.5033',
  theoretical_missing_cost: false,
})

/** The same order as the cook gets it: every R$ null (decision 26). */
export const COMPLETED_FOR_COOK = orderDetail({
  ...COMPLETED_DETAIL,
  items: COMPLETED_DETAIL.items.map((row) => ({ ...row, posted_total_value: null, posted_unit_cost: null })),
  real_cost: null,
  real_unit_cost: null,
  theoretical_cost: null,
  theoretical_unit_cost: null,
  theoretical_missing_cost: null,
})

export const LOST_DETAIL = orderDetail({
  status: 'cancelled',
  cancel_kind: 'loss',
  loss_category: 'burn',
  justification: 'Molho queimou no fundo da panela',
  closed_at: '2026-10-29T19:30:00Z',
  closed_by_name: 'Rafael Souza',
  items: [posted('tomate', '360.00', '8.0000'), posted('alho', '22.50', '30.0000')],
  loss_cost: '382.50',
})

export const UNUSED_DETAIL = orderDetail({
  status: 'cancelled',
  cancel_kind: 'unused',
  justification: 'Ajuste de quantidade no planejamento',
  closed_at: '2026-10-29T19:30:00Z',
  closed_by_name: 'Rafael Souza',
  items: [orderItem('tomate', { balance_quantity: null, status: null }), orderItem('alho', { balance_quantity: null, status: null })],
})

// --- lots (Production 08) ----------------------------------------------------------------------

export const LOT_ID = '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e5f'

/** The Molho de Tomate Base of the frame 535-2: 9,5 L in 4 portions of 2 L and 1,5 L left. */
export function lotItem(fields: Partial<LotListItem> = {}): LotListItem {
  return {
    id: LOT_ID,
    code: 'OP-2026-084',
    item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d', name: 'Molho de Tomate Base', category_name: 'Molhos', unit: 'l' },
    produced_at: '2026-11-03T17:32:00Z',
    expires_at: '2026-11-06T17:32:00Z',
    status: 'valid',
    conservation_mode: { name: 'Refrigerado', temperature_range: 'até 4 °C', shelf_life: { value: 3, unit: 'days', hours: 72 } },
    initial_quantity: '9.500',
    balance: '5.500',
    label_count: 5,
    limited_by_shorter_expiry: false,
    created_by_name: 'Ana Souza',
    separated_quantity: '2.000',
    ...fields,
  }
}

export const LOTS: LotListItem[] = [
  lotItem({
    id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e01',
    code: 'OP-2026-079',
    status: 'expired',
    expires_at: '2026-11-04T10:00:00Z',
    balance: '5.000',
    initial_quantity: '10.000',
  }),
  lotItem({
    id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e02',
    code: 'OP-2026-083',
    item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c40', name: 'Molho Bechamel', category_name: 'Molhos', unit: 'l' },
    status: 'expiring',
    expires_at: '2026-11-05T04:00:00Z',
    balance: '3.000',
    initial_quantity: '8.000',
  }),
  lotItem({ limited_by_shorter_expiry: true }),
]

export const LOTS_SUMMARY: LotsSummary = { valid_count: 7, expiring_count: 2, expired_with_balance_count: 2, unlotted_items_count: 0 }

const portion = (number: number, fields: Partial<Lot['portions'][number]> = {}) => ({
  id: `3c4d5e6f-7a8b-4c9d-8e0f-1a2b3c4d5e0${number}`,
  number,
  kind: number === 5 ? ('remainder' as const) : ('portion' as const),
  label: number === 5 ? 'Restante' : `Porção ${number} de 4`,
  quantity: number === 5 ? '1.500' : '2.000',
  status: 'stored' as const,
  ...fields,
})

export const LOT: Lot = {
  ...lotItem(),
  stored_quantity: '3.500',
  reference_id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c84',
  portioning: 'portions',
  portion_quantity: '2.000',
  portion_count: 4,
  remainder_quantity: '1.500',
  origin_unlotted: false,
  limited_by: null,
  portions: [1, 2, 3, 4, 5].map((number) => portion(number)),
}

function label(number: number, fields: Partial<LotLabel> = {}): LotLabel {
  return {
    portion_id: portion(number).id,
    portion_number: number,
    label: portion(number).label,
    quantity: portion(number).quantity,
    status: 'stored',
    printable: true,
    not_printable_reason: null,
    last_printed_at: '2026-11-03T17:33:00Z',
    last_printed_by_name: 'Ana Souza',
    print_count: 1,
    ...fields,
  }
}

export const LOT_LABELS: LotLabels = {
  lot_id: LOT_ID,
  code: 'OP-2026-084',
  item_name: 'Molho de Tomate Base',
  unit: 'l',
  produced_at: '2026-11-03T17:32:00Z',
  expires_at: '2026-11-06T17:32:00Z',
  conservation_mode_name: 'Refrigerado',
  temperature_range: 'até 4 °C',
  responsible_name: 'Ana Souza',
  lot_quantity: '9.500',
  labels: [
    label(1, { status: 'used', printable: false, not_printable_reason: 'Esta porção não está mais no estoque.' }),
    label(2),
    label(3, { print_count: 2, last_printed_by_name: 'Junior Ferreira' }),
    label(4, { status: 'separated' }),
    label(5, { last_printed_at: null, last_printed_by_name: null, print_count: 0 }),
  ],
}

export const LOT_INPUTS: LotInput[] = [
  {
    item: { id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c01', name: 'Tomate Pelado', category_name: 'Enlatados', unit: 'kg' },
    kind: 'raw',
    quantity: '6.000',
    lots: [],
  },
  {
    item: { id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c02', name: 'Fundo de Legumes', category_name: 'Bases', unit: 'l' },
    kind: 'semi_prepared',
    quantity: '2.000',
    lots: [
      {
        lot: { id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e82', code: 'OP-2026-082', item_name: 'Fundo de Legumes', expires_at: '2026-11-30T12:00:00Z' },
        quantity: '1.500',
      },
      { lot: null, quantity: '0.500' },
    ],
  },
]

export const LOT_MOVEMENTS: Paginated<LotMovement> = {
  data: [
    {
      created_at: '2026-11-03T20:55:00Z',
      actor_name: 'Rafaela Torres',
      movement_type: 'production_use',
      label: 'Consumo em OP',
      movement_code: 'MV-7831',
      reference: { id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c91', code: 'OP-2026-091' },
      reason: null,
      quantity: '-2.000',
      lot_balance_after: '5.500',
    },
    {
      created_at: '2026-11-03T17:32:00Z',
      actor_name: 'Ana Souza',
      movement_type: 'production_output',
      label: 'Entrada de produção',
      movement_code: 'MV-7800',
      reference: { id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c84', code: 'OP-2026-084' },
      reason: null,
      quantity: '9.500',
      lot_balance_after: '9.500',
    },
  ],
  meta: { page: 1, page_size: 20, total_items: 2, total_pages: 1 },
}

// --- separation (Production 09) ----------------------------------------------------------------

const lotRef = (code: string, name: string, expiresAt: string, suffix: string) => ({
  id: `7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e${suffix}`,
  code,
  item_name: name,
  expires_at: expiresAt,
})

/** The groups of the preview "Separação" (V2), at 04/11/2026 12:00 UTC. */
export const SEPARATIONS: SeparationGroup[] = [
  {
    item: { id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c02', name: 'Fundo de Legumes', category_name: 'Bases', unit: 'l' },
    separated_valid: '2.000',
    requested: '4.000',
    requested_by: ['OP-2026-091', 'OP-2026-093'],
    missing: '2.000',
    entries: [
      {
        lot: lotRef('OP-2026-087', 'Fundo de Legumes', '2026-11-04T21:00:00Z', '87'),
        portions_label: 'Porção 1 de 6',
        quantity: '2.000',
        status: 'expiring',
        use_first: true,
        separated_at: '2026-11-04T11:25:00Z',
        created_by_name: 'Junior Ferreira',
      },
    ],
  },
  {
    item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d', name: 'Molho de Tomate Base', category_name: 'Molhos', unit: 'l' },
    separated_valid: '6.000',
    requested: '4.000',
    requested_by: ['OP-2026-092'],
    missing: '0.000',
    entries: [
      {
        lot: lotRef('OP-2026-079', 'Molho de Tomate Base', '2026-11-04T20:00:00Z', '79'),
        portions_label: 'Porção 3 de 5',
        quantity: '2.000',
        status: 'expiring',
        use_first: true,
        separated_at: '2026-11-04T10:50:00Z',
        created_by_name: 'Ana Souza',
      },
      {
        lot: lotRef('OP-2026-084', 'Molho de Tomate Base', '2026-11-06T17:32:00Z', '5f'),
        portions_label: 'Porções 1 e 2 de 4',
        quantity: '4.000',
        status: 'valid',
        use_first: false,
        separated_at: '2026-11-04T11:40:00Z',
        created_by_name: 'Ana Souza',
      },
    ],
  },
  {
    item: { id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c03', name: 'Creme de Confeiteiro', category_name: 'Sobremesa', unit: 'kg' },
    separated_valid: '0.000',
    requested: '0.000',
    requested_by: [],
    missing: '0.000',
    entries: [
      {
        lot: lotRef('OP-2026-085', 'Creme de Confeiteiro', '2026-11-04T09:50:00Z', '85'),
        portions_label: 'Porção 4 de 4',
        quantity: '1.000',
        status: 'expired',
        use_first: false,
        separated_at: '2026-11-04T07:00:00Z',
        created_by_name: 'Rafaela Torres',
      },
    ],
  },
  {
    item: { id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c04', name: 'Caldo de Frango', category_name: 'Bases', unit: 'l' },
    separated_valid: '3.000',
    requested: '3.000',
    requested_by: ['OP-2026-094'],
    missing: '0.000',
    entries: [
      {
        lot: null,
        portions_label: null,
        quantity: '3.000',
        status: null,
        use_first: true,
        separated_at: '2026-11-04T10:00:00Z',
        created_by_name: 'Ayo Gonçalves',
      },
    ],
  },
]

export const SEPARATIONS_SUMMARY: SeparationsSummary = { items_count: 4, short_items_count: 1, expired_count: 1 }

