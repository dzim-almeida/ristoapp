import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h, nextTick, ref } from 'vue'

import { MISSING_VALUE } from '../fixtures'
import type { MissingValue } from '../types'
import MissingValueNotice from './MissingValueNotice.vue'

const many = (count: number): MissingValue => ({
  count,
  accepted: 0,
  products: Array.from({ length: Math.min(count, 20) }, (_, index) => ({ code: String(index), name: `RODIZIO ${index + 1}`, quantity: '1.000', unread: false })),
})

/** With the v-model the review uses. */
function mountNotice(initial: MissingValue) {
  const missing = ref(initial)
  const confirmed = ref(false)
  const wrapper = mount({
    render: () =>
      h(MissingValueNotice, {
        missing: missing.value,
        revenue: '6265.09',
        confirmed: confirmed.value,
        'onUpdate:confirmed': (value: boolean) => (confirmed.value = value),
      }),
  })
  return { wrapper, missing, confirmed }
}

const items = (wrapper: ReturnType<typeof mount>) => wrapper.findAll('li').map((item) => item.text())

describe('MissingValueNotice', () => {
  it('lists the products without value, the unread told apart, with the box unmarked', () => {
    // Sales 32 · case 07
    const { wrapper } = mountNotice(MISSING_VALUE)
    const text = wrapper.text()

    expect(text).toContain('2 produtos estão sem valor de venda')
    expect(text).toContain(
      'O faturamento lido, R$ 6.265,09, não inclui esses produtos. Confirme se eles são vendidos sem valor, como itens de rodízio e brindes.',
    )
    expect(items(wrapper)).toEqual(['NHOQUE RODIZIO · 4 un', 'FETTUCCINE RODIZIO · 6 un · valor não lido no arquivo'])
    expect(text).toContain('O faturamento está certo sem eles')
    expect(text).toContain('Os produtos em branco não serão perguntados de novo.')
    expect(text).toContain('Você pode lançar sem confirmar. O faturamento desses dias fica a confirmar no lançamento.')
    expect(wrapper.get<HTMLInputElement>('input[type="checkbox"]').element.checked).toBe(false)
  })

  it('writes one product in the singular', () => {
    // Sales 32 · case 07
    const { wrapper } = mountNotice({ ...MISSING_VALUE, count: 1, products: [MISSING_VALUE.products[0]!] })

    expect(wrapper.text()).toContain('1 produto está sem valor de venda')
    expect(wrapper.text()).toContain('não inclui esse produto. Confirme se ele é vendido sem valor')
  })

  it('shows five, all of them on request and how many are left beyond the list', async () => {
    // Sales 32 · case 07
    const { wrapper } = mountNotice(many(23))

    expect(items(wrapper)).toHaveLength(5)
    const all = wrapper.findAll('button').find((button) => button.text() === 'Ver todos (23)')!
    await all.trigger('click')

    expect(items(wrapper)).toHaveLength(20)
    expect(wrapper.text()).toContain('e mais 3')
  })

  it('unmarks the box when the list changes', async () => {
    // Sales 32 · case 07
    const { wrapper, missing, confirmed } = mountNotice(MISSING_VALUE)
    await wrapper.get('input[type="checkbox"]').setValue(true)
    expect(confirmed.value).toBe(true)

    missing.value = { ...MISSING_VALUE, products: [...MISSING_VALUE.products] }
    await nextTick()
    expect(confirmed.value).toBe(true) // the same list

    missing.value = many(3)
    await nextTick()
    expect(confirmed.value).toBe(false)
  })

  it('says what the file had in a value that was not read, and how to fix it', () => {
    const unread = { ...MISSING_VALUE.products[1]!, code: '7' }
    const wrapper = mount(MissingValueNotice, {
      props: { missing: { count: 1, accepted: 0, products: [unread] }, revenue: '6265.09', unreadValues: { '7': '1.327' } },
    })

    expect(items(wrapper)).toEqual(['FETTUCCINE RODIZIO · 6 un · valor não lido no arquivo: “1.327”'])
    expect(wrapper.text()).toContain('Corrija o valor no arquivo e envie de novo, ou confirme abaixo.')
    expect(wrapper.text()).toContain('O faturamento está certo sem ele')
    // Nothing blank to remember: an unread value always asks again
    expect(wrapper.text()).not.toContain('não serão perguntados de novo')
  })
})
