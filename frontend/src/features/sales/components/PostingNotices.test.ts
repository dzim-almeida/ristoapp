import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { importResult, MISSING_VALUE, OVERLAP, preview, previewItem } from '../fixtures'
import type { ImportResult, Preview } from '../types'
import PostingNotices from './PostingNotices.vue'

const PERIOD = { start: '2026-11-08', end: '2026-11-17' }
const REVERSED = {
  posting_id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e05',
  code: 'VD-2026-005',
  confirmed_at: '2026-11-10T12:00:00-03:00',
  reversed_at: '2026-11-11T12:00:00-03:00',
}

const skipped = (count: number): ImportResult['skipped'] =>
  Array.from({ length: count }, (_, n) => ({ line: n + 2, code: String(n), name: `P${n}`, reason: 'INVALID_QUANTITY', value: 'x', ambiguous: false }))

function mountNotices(props: {
  manual?: boolean
  imported?: ImportResult | null
  preview?: Preview | null
  revenue?: string | null
  overlaps?: (typeof OVERLAP)[]
  overlapsTotal?: number
}) {
  const events: string[] = []
  const wrapper = mount({
    render: () =>
      h(BaseTooltipProvider, () =>
        h(PostingNotices, {
          manual: false,
          period: PERIOD,
          revenue: '10.00',
          imported: null,
          preview: null,
          ...props,
          onInformRevenue: () => events.push('revenue'),
          onChooseColumn: () => events.push('column'),
          onSeeConsumption: () => events.push('consumption'),
        }),
      ),
  })
  return { wrapper, events }
}

const parts = (wrapper: ReturnType<typeof mount>) =>
  wrapper.findAll('[data-part="notices"] > [data-part]').map((node) => node.attributes('data-part'))
const button = (wrapper: ReturnType<typeof mount>, text: string) => wrapper.findAll('button').find((node) => node.text() === text)!

describe('PostingNotices', () => {
  it('shows them in the order of the spec, each only when it exists', () => {
    // Sales 37 · case 13
    const [row] = importResult().rows
    const file = importResult({
      skipped: skipped(2),
      rows: [{ ...row!, unread_value: '1.200' }],
      reversed_postings: [REVERSED],
    })
    const full = preview({
      missing_value: MISSING_VALUE,
      closed_days: ['2026-11-10'],
      warnings: [{ code: 'RECIPE_INACTIVE', name: 'Pizza' }],
      items: [previewItem({ unit_cost: null, total_value: '0.00' })],
    })
    const { wrapper } = mountNotices({ imported: file, preview: full, revenue: null, overlaps: [OVERLAP], overlapsTotal: 1 })

    expect(parts(wrapper)).toEqual(['skipped', 'unread-values', 'missing-value', 'overlap', 'reversed', 'closed-days', 'no-value', 'costless', 'inactive'])
  })

  it('shows nothing with nothing to say, even with products accepted before', () => {
    // Sales 32 §8.3
    const quiet = preview({ items: [], missing_value: { count: 0, accepted: 3, products: [] } })
    expect(parts(mountNotices({ imported: importResult(), preview: quiet }).wrapper)).toEqual([])
  })

  it.each([
    [1, '1 linha não lida'],
    [3, '3 linhas não lidas'],
  ])('says %i rows were not read and opens them', (count, title) => {
    // Sales 37 · case 13
    const { wrapper } = mountNotices({ imported: importResult({ skipped: skipped(count) }) })
    const notice = wrapper.get('[data-part="skipped"]')

    expect(notice.text()).toContain(title)
    expect(notice.text()).toContain('Elas não entram no lançamento.')
    expect(button(wrapper, 'Ver linhas').exists()).toBe(true)
  })

  it('warns of a repeated period and of a file posted and cancelled', () => {
    // Sales 37 §8.4
    const { wrapper } = mountNotices({
      imported: importResult({ reversed_postings: [REVERSED] }),
      overlaps: [{ ...OVERLAP, period_start: '2026-11-03', period_end: '2026-11-09' }],
      overlapsTotal: 1,
    })

    const overlap = wrapper.get('[data-part="overlap"]').text()
    expect(overlap).toContain('08/11 e 09/11 já estão no lançamento VD-2026-007 (03/11 a 09/11/2026).')
    expect(overlap).toContain(
      'Você pode lançar mesmo assim. Se os dois tiverem as mesmas vendas, o faturamento desses dias conta em dobro: cancele um deles. Se forem vendas diferentes, marque abaixo.',
    )
    expect(overlap).not.toContain('CMV')
    expect(wrapper.get('[data-part="reversed"]').text()).toBe('Este arquivo já foi lançado em 10/11 e cancelado em 11/11.')
  })

  it('lists every overlap received and says how many are left', async () => {
    // Sales 29 · case 08; Sales 37 §8.4 (up to ten, each declared by the box)
    const many = [1, 2, 3, 4, 5].map((n) => ({
      ...OVERLAP, posting_id: `1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e${n}0`, code: `VD-2026-00${n}`,
    }))
    const { wrapper } = mountNotices({ overlaps: many, overlapsTotal: 12 })
    const notice = wrapper.get('[data-part="overlap"]')

    for (const n of [1, 2, 3, 4, 5]) expect(notice.text()).toContain(`VD-2026-00${n}`)
    expect(notice.text()).toContain('Há mais 7 lançamentos nesses dias. Confirme os outros no detalhe deste lançamento.')
    expect(notice.get<HTMLInputElement>('input[type="checkbox"]').element.checked).toBe(false)
    expect(notice.text()).toContain('São vendas diferentes')
  })

  it.each([
    [['2026-11-10'], '10/11 está marcado como dia sem vendas. Ao lançar, a marcação é desfeita.'],
    [['2026-11-10', '2026-11-11', '2026-11-12'], '10/11, 11/11 e 12/11 estão marcados como dias sem vendas. Ao lançar, as marcações são desfeitas.'],
  ])('warns of the marked days it will undo (%j)', (closed_days, text) => {
    // Sales 29 · case 11
    const { wrapper } = mountNotices({ preview: preview({ closed_days, items: [] }) })

    const notice = wrapper.get('[data-part="closed-days"]')
    expect([notice.text(), notice.attributes('role')]).toEqual([text, 'status'])
  })

  it.each([
    [true, 'Informar o faturamento', 'revenue'],
    [false, 'Escolher a coluna', 'column'],
  ])('says there is no revenue, with the action of the mode (manual: %s)', async (manual, label, event) => {
    // Sales 37 · case 13
    const { wrapper, events } = mountNotices({ manual, imported: manual ? null : importResult(), revenue: null })

    expect(wrapper.get('[data-part="no-value"]').text()).toContain('Este lançamento não tem faturamento. O consumo esperado continua valendo.')
    await button(wrapper, label).trigger('click')
    expect(events).toEqual([event])
  })

  it('does not call a file without value while the question is open', () => {
    const asked = importResult({ value_question: { column: 'Valor', code: '1', name: 'x', quantity: '1.000', value: '1.00', example_as_unit: '1.00', revenue_as_unit: '1.00', revenue_as_total: '1.00' } })

    expect(mountNotices({ imported: asked, revenue: null }).wrapper.find('[data-part="no-value"]').exists()).toBe(false)
  })

  it.each([
    [['Alho'], '1 insumo está sem custo e entra como zero no consumo esperado: Alho.'],
    [['Alho', 'Sal'], '2 insumos estão sem custo e entram como zero no consumo esperado: Alho e Sal.'],
  ])('says which items have no cost (%j)', async (names, text) => {
    // Sales 37 · case 13
    const items = names.map((name, n) => previewItem({ item_id: `id-${n}`, name, unit_cost: null, total_value: '0.00' }))
    const { wrapper, events } = mountNotices({ preview: preview({ items }) })

    expect(wrapper.get('[data-part="costless"]').text()).toContain(text)
    await button(wrapper, 'Ver consumo').trigger('click')
    expect(events).toEqual(['consumption'])
  })

  it.each([
    [['Pizza Quatro Queijos G'], '1 ficha inativa conta mesmo assim: Pizza Quatro Queijos G.'],
    [['Pizza', 'Executivo'], '2 fichas inativas contam mesmo assim: Pizza e Executivo.'],
  ])('says inactive recipes count anyway (%j)', (names, text) => {
    // Sales 21 · case 9; Sales 37 · case 13
    const { wrapper } = mountNotices({
      preview: preview({ items: [], warnings: names.map((name) => ({ code: 'RECIPE_INACTIVE' as const, name })) }),
    })

    expect(wrapper.get('[data-part="inactive"]').text()).toBe(text)
  })

  it('names the resale items made inactive or no longer resale', () => {
    // Sales 21 · case 9
    const { wrapper } = mountNotices({
      preview: preview({
        items: [],
        warnings: [
          { code: 'ITEM_INACTIVE', name: 'Suco de laranja 300 ml' },
          { code: 'ITEM_NOT_RESALE', name: 'Água 500 ml' },
        ],
      }),
    })
    const text = wrapper.get('[data-part="inactive"]').text()

    expect(text).toContain('Itens de revenda inativos contam mesmo assim: Suco de laranja 300 ml.')
    expect(text).toContain('Itens que deixaram de ser de revenda contam mesmo assim: Água 500 ml.')
  })
})
