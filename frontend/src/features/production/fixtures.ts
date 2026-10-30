// Fictitious orders for the tests and the stories (Production 04 §4).
import type { Order, OrderItem, OrderListItem, OrderPreview, OrdersSummary, Paginated, PreviewItem } from './types'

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

export function page(items: OrderListItem[], total = items.length): Paginated<OrderListItem> {
  return { data: items, meta: { page: 1, page_size: 20, total_items: total, total_pages: Math.ceil(total / 20) } }
}

/** The routes the production screens link to, for the tests and the stories. */
export const PRODUCTION_TEST_ROUTES = [
  ['/producao', 'producao-visao-geral'],
  ['/producao/nova', 'producao-nova'],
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
}
export const CHOSEN_MASSA = {
  id: MASSA.id,
  code: 'REC-004',
  name: 'Massa Fresca',
  category: { name: 'Massas' },
  yield_quantity: '1.000',
  yield_unit: 'kg' as const,
  is_active: true,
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
