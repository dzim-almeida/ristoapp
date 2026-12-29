import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import type { UnitChangePreview } from '../schemas/unit-change.schema'
import { FULL_PREVIEW, unitChangePreview } from './unit-change.fixtures'
import UnitChangeReview from './UnitChangeReview.vue'

async function mountReview(preview: UnitChangePreview, password = 'segredo') {
  const wrapper = mount(UnitChangeReview, { attachTo: document.body, props: { preview, corrections: {}, password } })
  await flushPromises()
  return wrapper
}
type Review = Awaited<ReturnType<typeof mountReview>>
const effects = (wrapper: Review) => wrapper.findAll('[data-part="effects"] li').map((line) => line.text())

afterEach(() => {
  document.body.innerHTML = ''
})

describe('UnitChangeReview', () => {
  it('sums the change in one line', async () => {
    expect((await mountReview(unitChangePreview())).get('[data-part="summary"]').text()).toBe('10 kg → 50 un · R$ 50,00 / kg → R$ 10,00 / un · R$ 500,00')
    const base = unitChangePreview()
    const empty = unitChangePreview({
      item: { ...base.item, stock: '0.000', average_cost: null, stock_value: '0.00' },
      new_item: { ...base.new_item, stock: '0.000', average_cost: null, stock_value: '0.00' },
    })
    expect((await mountReview(empty)).get('[data-part="summary"]').text()).toBe('1 un = 200 g')
  })

  it('lists only what applies, in the singular and in the plural', async () => {
    // case 10
    const quiet = await mountReview(unitChangePreview({ recipes: [] }))
    expect(effects(quiet)).toEqual(['O insumo atual vira Queijo (kg), sem SKU.'])
    expect(quiet.text()).toContain('Nenhuma ficha usa este insumo.')

    expect(effects(await mountReview(FULL_PREVIEW))).toEqual([
      'O insumo atual vira Queijo (kg), sem SKU.',
      '2 compras em aberto, 1 lista de compra, 1 grupo de contagem, 1 contagem aberta e 3 ordens de produção passam para o novo.',
      'Preços: Laticínios Alvorada, de R$ 50,00 / kg para R$ 10,00 / un.',
      'Os fardos não passam: Caixa e Peça. Cadastre de novo no insumo novo.',
    ])
    const moved = { purchases: 0, purchase_lists: 0, count_groups: 1, open_counts: 0, production_orders: 0 }
    const suppliers = [{ name: 'Sem preço', old_price: null, new_price: null }]
    expect(effects(await mountReview(unitChangePreview({ moved, suppliers })))[1]).toBe('1 grupo de contagem passa para o novo.')
  })

  it('holds the confirmation until every recipe has a quantity and the password is typed', async () => {
    // case 8
    const wrapper = await mountReview(FULL_PREVIEW, '')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(wrapper.emitted('confirm')).toBeUndefined()
    expect(document.activeElement?.getAttribute('aria-label')).toBe('Nova quantidade em Farofa')

    await wrapper.setProps({ corrections: { [FULL_PREVIEW.recipes[2]!.recipe_id]: '0.010' } })
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(wrapper.emitted('confirm')).toBeUndefined()
    expect(document.activeElement?.getAttribute('name')).toBe('password')
    expect(wrapper.text()).toContain('Informe a sua senha.')

    await wrapper.setProps({ password: 'segredo' })
    await wrapper.get('form').trigger('submit')
    expect(wrapper.emitted('confirm')).toHaveLength(1)
  })
})
