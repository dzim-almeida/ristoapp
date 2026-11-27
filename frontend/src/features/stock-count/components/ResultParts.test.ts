import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { executionItem, RESULT_ITEMS, RESULT_SUMMARY, SALES_STATUS } from '../fixtures'
import { signIn, testRouter } from '../test-utils'
import CauseSelect from './CauseSelect.vue'
import ExcludedItemsBlock from './ExcludedItemsBlock.vue'
import ItemAlerts from './ItemAlerts.vue'
import MovedItemsNotice from './MovedItemsNotice.vue'
import ResultFilters from './ResultFilters.vue'
import ResultItemMenu from './ResultItemMenu.vue'
import ResultSummaryCards from './ResultSummaryCards.vue'
import SalesStatusNotice from './SalesStatusNotice.vue'
import SignedValue from './SignedValue.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function withRouter(component: object, props: Record<string, unknown>, extraRoutes: { path: string; name: string }[] = []) {
  signIn('admin')
  const router = testRouter()
  for (const route of extraRoutes) router.addRoute({ ...route, component: { render: () => null } })
  await router.push('/contagem')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(component, props)) }, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return { router, wrapper }
}

describe('SignedValue', () => {
  it('writes shortage, surplus, zero and no cost, without an arrow', () => {
    // Stock-Count 11 · case 09
    const shortage = mount(SignedValue, { props: { value: '-87.50', kind: 'money' } })
    expect(shortage.text()).toBe('−R$ 87,50')
    expect(shortage.classes()).toContain('text-danger-text')
    const surplus = mount(SignedValue, { props: { value: '3.000', kind: 'quantity', unit: 'un' } })
    expect(surplus.text()).toBe('+3 un')
    expect(surplus.classes()).toContain('text-success-text')
    expect(mount(SignedValue, { props: { value: '0.000', kind: 'quantity', unit: 'un' } }).text()).toBe('igual')
    expect(mount(SignedValue, { props: { value: null, kind: 'money', costMissing: true } }).text()).toBe('sem custo')
    expect(shortage.html()).not.toMatch(/arrow/i)
  })
})

describe('ResultSummaryCards', () => {
  it('shows four cards to the admin, and only the counts without the values', () => {
    // Stock-Count 11 · case 10
    const admin = mount(ResultSummaryCards, { props: { summary: RESULT_SUMMARY } })
    expect(admin.get('[data-part="summary-accuracy"]').text()).toBe('Acuracidade86%, acuracidade crítica12 de 14 itens sem divergência')
    // Stock-Count 14 · case 6: the color of the band, below 90%
    expect(admin.get('[data-part="accuracy-value"]').classes()).toContain('text-danger-text')
    expect(admin.get('[data-part="summary-shortage"]').text()).toBe('Faltas−R$ 214,403 itens')
    expect(admin.get('[data-part="summary-surplus"]').text()).toBe('Sobras+R$ 38,001 item')
    expect(admin.get('[data-part="summary-net"]').text()).toBe('Líquido−R$ 176,401 item sem custo fica fora')

    const { shortage_value: _a, surplus_value: _b, net_value: _c, items_without_cost: _d, ...read } = RESULT_SUMMARY
    const stockist = mount(ResultSummaryCards, { props: { summary: read } })
    expect(stockist.text()).not.toContain('R$')
    expect(stockist.find('[data-part="summary-net"]').exists()).toBe(false)
  })
})

describe('CauseSelect', () => {
  it('emits the cause chosen and shows "Não identificada" without one', () => {
    // Stock-Count 11 · case 14 (the item without divergence has no select: ResultTable)
    const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(CauseSelect, { cause: 'unidentified', itemName: 'Cerveja' })) })
    const select = wrapper.getComponent(BaseSelect)
    expect(select.props('modelValue')).toBe('unidentified')
    expect(select.props('options').find((option: { value: string | null }) => option.value === 'unidentified')!.label).toBe('Não identificada')
    select.vm.$emit('update:modelValue', 'breakage')
    expect(wrapper.getComponent(CauseSelect).emitted('change')).toEqual([['breakage']])
  })
})

describe('ItemAlerts', () => {
  it('shows moved, accepted and no cost', () => {
    // Stock-Count 11 · case 15
    expect(mount(ItemAlerts, { props: { moved: true, accepted: false, costMissing: false } }).text()).toBe('Movimentado')
    expect(mount(ItemAlerts, { props: { moved: true, accepted: true, costMissing: true } }).text()).toBe('Movimento aceitoSem custo')
    expect(mount(ItemAlerts, { props: { moved: false, accepted: false, costMissing: false } }).text()).toBe('')
  })
})

describe('ResultItemMenu', () => {
  it('offers the previous rounds only for an item already recounted', async () => {
    // Stock-Count 11 · case 16
    const items = async (recountCount: number) => {
      wrapper = mount(
        { render: () => h(BaseTooltipProvider, () => h(ResultItemMenu, { item: { ...RESULT_ITEMS[0]!, recount_count: recountCount } })) },
        { attachTo: document.body },
      )
      await wrapper.get('button').trigger('keydown', { key: 'Enter' })
      await flushPromises()
      const texts = [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim())
      wrapper.unmount()
      document.body.innerHTML = ''
      return texts
    }
    expect(await items(1)).toEqual(['Pedir recontagem', 'Ver rodadas anteriores', 'Excluir item'])
    expect(await items(0)).toEqual(['Pedir recontagem', 'Excluir item'])
    wrapper = undefined
  })
})

describe('SalesStatusNotice', () => {
  const started = '2026-11-24T13:32:00Z'

  it('warns about late sales with the button, and not when in day', async () => {
    // Stock-Count 11 · case 17
    await withRouter(SalesStatusNotice, { status: SALES_STATUS, startedAt: started, canPost: true }, [{ path: '/vendas/novo', name: 'vendas-novo' }])
    expect(wrapper!.get('[data-part="sales-notice"]').text()).toContain('As vendas estão lançadas só até 22/11')
    expect(wrapper!.text()).toContain('Lançar vendas')

    expect(mount(SalesStatusNotice, { props: { status: { ...SALES_STATUS, posted_until: null }, startedAt: started }, global: { plugins: [testRouter()] } }).text()).toContain(
      'Nenhuma venda foi lançada ainda',
    )
    expect(mount(SalesStatusNotice, { props: { status: { ...SALES_STATUS, posted_until: '2026-11-23' }, startedAt: started }, global: { plugins: [testRouter()] } }).text()).toBe('')
    // A failed reading arrives as null: nothing is shown
    expect(mount(SalesStatusNotice, { props: { status: null, startedAt: started }, global: { plugins: [testRouter()] } }).text()).toBe('')
  })

  it('has no button without the sales route', async () => {
    // Stock-Count 11 · case 39
    await withRouter(SalesStatusNotice, { status: SALES_STATUS, startedAt: started, canPost: true })
    expect(wrapper!.text()).toContain('As vendas estão lançadas só até 22/11')
    expect(wrapper!.text()).not.toContain('Lançar vendas')
  })
})

describe('MovedItemsNotice', () => {
  it('says how many are left to decide', async () => {
    // Stock-Count 11 · case 18
    await withRouter(MovedItemsNotice, { total: 2, decided: 1 })
    expect(wrapper!.get('[data-part="moved-notice"]').text()).toContain('2 itens tiveram movimento durante a contagem')
    expect(wrapper!.text()).toContain('Revise cada um: aceite ou peça recontagem. Falta decidir 1 de 2.')
  })
})

describe('ResultFilters', () => {
  it('offers "Sem custo" to the admin only', async () => {
    // Stock-Count 11 · case 41
    const labels = (isAdmin: boolean) => {
      const filters = mount(
        { render: () => h(BaseTooltipProvider, () => h(ResultFilters, { filters: { search: '', groupId: null, divergence: 'all', page: 1 }, groups: [], isAdmin, searchText: '' })) },
      )
      return filters.findAllComponents(BaseSelect).at(-1)!.props('options').map((option: { label: string }) => option.label)
    }
    expect(labels(true)).toContain('Sem custo')
    expect(labels(false)).not.toContain('Sem custo')
  })
})

describe('ExcludedItemsBlock', () => {
  it('lists an excluded item with who excluded it and why', () => {
    // Stock-Count 11 · case 42
    const block = mount(ExcludedItemsBlock, {
      props: {
        items: [
          executionItem({
            status: 'excluded',
            item: { ...executionItem().item, name: 'Água com Gás 500 ml' },
            excluded: { reason: 'Garrafa quebrada, item descontinuado.', by: 'Carlos André', at: '2026-11-24T12:00:00Z' },
          }),
        ],
      },
    })
    expect(block.text()).toContain('Itens excluídos (1)')
    expect(block.text()).toContain('· ficam fora dos totais e do envio')
    expect(block.get('[data-part="excluded-item"]').text()).toBe('Água com Gás 500 mlExcluído por Carlos André: "Garrafa quebrada, item descontinuado."Excluído')
  })
})
