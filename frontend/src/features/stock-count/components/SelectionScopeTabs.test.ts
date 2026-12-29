import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { BaseCheckbox, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'
import { h, ref } from 'vue'

import { ITEM_GROUP_OPTIONS, SELECTION_PREVIEW } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import { testRouter } from '../test-support/test-utils'
import CountKindCards from './CountKindCards.vue'
import SelectionScopeTabs from './SelectionScopeTabs.vue'

type Scope = 'all' | 'item_groups' | 'items'

describe('SelectionScopeTabs', () => {
  it('keeps the choice of a tab when the user comes back to it, and changes the help', async () => {
    // Stock-Count 09 · case 32
    const scope = ref<Scope>('item_groups')
    const groupIds = ref<string[]>([])
    const wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(SelectionScopeTabs, {
              scope: scope.value,
              itemGroups: ITEM_GROUP_OPTIONS,
              preview: SELECTION_PREVIEW,
              itemGroupIds: groupIds.value,
              items: [],
              'onUpdate:scope': (next: typeof scope.value) => (scope.value = next),
              'onUpdate:itemGroupIds': (next: string[]) => (groupIds.value = next),
            }),
          ),
      },
      { global: { plugins: [testRouter(), [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    const help = () => wrapper.get('[data-part="scope-help"]').text()
    expect(help()).toBe('Entram todos os insumos de cada grupo escolhido, contem ou não no CMV.')

    wrapper.findAllComponents(BaseCheckbox)[1]!.vm.$emit('update:modelValue', true)
    await flushPromises()
    expect(groupIds.value).toEqual([ITEM_GROUP_OPTIONS[1]!.id])

    wrapper.getComponent(CountKindCards).vm.$emit('update:modelValue', 'complete')
    await flushPromises()
    expect(wrapper.find('[data-part="scope-help"]').exists()).toBe(false)
    expect(wrapper.get('[data-part="complete-notice"]').text()).toContain('38 insumos hoje.')

    // Back to "Parcial" it comes back to the tab it was on
    wrapper.getComponent(CountKindCards).vm.$emit('update:modelValue', 'partial')
    await flushPromises()
    expect(scope.value).toBe('item_groups')
    expect(wrapper.findAllComponents(BaseCheckbox).map((box) => box.props('modelValue'))).toEqual([false, true, false])
  })
})

function mountTabs(scope: Scope, extra: Record<string, unknown> = {}) {
  return mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(SelectionScopeTabs, {
            scope,
            itemGroups: ITEM_GROUP_OPTIONS,
            preview: SELECTION_PREVIEW,
            itemGroupIds: [],
            items: [],
            ...extra,
          }),
        ),
    },
    { global: { plugins: [testRouter(), [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
}

describe('SelectionScopeTabs: complete or partial (Stock-Count 37)', () => {
  it('marks "Completa" and shows the notice with the total and the link, with no tabs', () => {
    // case 02 and case 05
    const wrapper = mountTabs('all')

    expect(wrapper.getComponent(CountKindCards).props('modelValue')).toBe('complete')
    const notice = wrapper.get('[data-part="complete-notice"]')
    expect(notice.text()).toContain('Entram só os grupos que contam no CMV')
    expect(notice.text()).toContain('38 insumos hoje.')
    expect(notice.get('a').attributes('href')).toBe('/estoque/grupos')
    expect(wrapper.find('[data-part="scope-tabs"]').exists()).toBe(false)
  })

  it('goes to "Grupos de insumo" with "Parcial", with the tabs Grupos de insumo and Insumos in this order', async () => {
    // Stock-Count 55 · case 03
    const wrapper = mountTabs('all', { 'onUpdate:scope': () => {} })

    wrapper.getComponent(CountKindCards).vm.$emit('update:modelValue', 'partial')
    await flushPromises()

    expect(wrapper.findComponent(BaseSegmentedControl).exists()).toBe(false)
    const partial = mountTabs('item_groups')
    expect(partial.getComponent(CountKindCards).props('modelValue')).toBe('partial')
    expect(partial.get('[data-part="scope-tabs"]').findAll('[role="radio"]').map((radio) => radio.text())).toEqual(['Grupos de insumo', 'Insumos'])
  })

  it('emits the scope item_groups when the user picks "Parcial" for the first time', async () => {
    // Stock-Count 55 · case 03
    const scope = ref<Scope>('all')
    const wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(SelectionScopeTabs, {
              scope: scope.value,
              itemGroups: ITEM_GROUP_OPTIONS,
              preview: SELECTION_PREVIEW,
              itemGroupIds: [],
              items: [],
              'onUpdate:scope': (next: typeof scope.value) => (scope.value = next),
            }),
          ),
      },
      { global: { plugins: [testRouter(), [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )

    wrapper.getComponent(CountKindCards).vm.$emit('update:modelValue', 'partial')
    await flushPromises()

    expect(scope.value).toBe('item_groups')
  })

  it('remembers the last tab of "Parcial" while the user passes by "Completa"', async () => {
    // Stock-Count 55 · case 22
    const scope = ref<Scope>('items')
    const wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(SelectionScopeTabs, {
              scope: scope.value,
              itemGroups: ITEM_GROUP_OPTIONS,
              preview: SELECTION_PREVIEW,
              itemGroupIds: [],
              items: [],
              'onUpdate:scope': (next: typeof scope.value) => (scope.value = next),
            }),
          ),
      },
      { global: { plugins: [testRouter(), [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )

    wrapper.getComponent(CountKindCards).vm.$emit('update:modelValue', 'complete')
    await flushPromises()
    expect(scope.value).toBe('all')
    wrapper.getComponent(CountKindCards).vm.$emit('update:modelValue', 'partial')
    await flushPromises()

    expect(scope.value).toBe('items')
  })

  it('filters the item groups by the search and says when there is none', async () => {
    // Stock-Count 55 · cases 20 and 21
    const picked: string[][] = []
    const wrapper = mountTabs('item_groups', { 'onUpdate:itemGroupIds': (ids: string[]) => picked.push(ids) })
    expect(wrapper.findAll('[data-part="group-choice"]').map((row) => row.text())).toEqual(['Insumos Secos e Grãos', 'Bebidas do Salão', 'Carnes e Aves'])

    await wrapper.get('input[type="search"]').setValue('CAR')
    expect(wrapper.findAll('[data-part="group-choice"]').map((row) => row.text())).toEqual(['Carnes e Aves'])
    wrapper.findAllComponents(BaseCheckbox)[0]!.vm.$emit('update:modelValue', true)
    expect(picked).toEqual([[ITEM_GROUP_OPTIONS[2]!.id]])

    await wrapper.get('input[type="search"]').setValue('zzz')
    expect(wrapper.get('[data-part="groups-empty"]').text()).toBe('Nenhum grupo encontrado.')

    expect(mountTabs('item_groups', { itemGroups: [] }).get('[data-part="groups-empty"]').text()).toBe('Nenhum grupo de insumo cadastrado.')
  })

  it('warns that no group counts in the CMV, instead of the total', () => {
    // case 06, as the view passes it
    const wrapper = mountTabs('all', { noCmvGroups: true })

    const notice = wrapper.get('[data-part="complete-notice"]')
    expect(notice.text()).toContain('Nenhum grupo conta no CMV')
    expect(notice.text()).toContain('Marque "Conta no CMV" em ao menos um grupo para fazer a contagem completa.')
  })
})

describe('SelectionScopeTabs on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('shows the two tabs of "Parcial" in one row, none hidden by a scroll', () => {
    // Stock-Count 13 · case 18, two tabs since Stock-Count 55
    mockScreenWidth(390)
    const wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(SelectionScopeTabs, { scope: 'items', itemGroups: ITEM_GROUP_OPTIONS, preview: SELECTION_PREVIEW, itemGroupIds: [], items: [] }),
          ),
      },
      { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )

    const control = wrapper.get('[data-part="scope-tabs"] [role="radiogroup"]')
    expect(control.classes()).toEqual(expect.arrayContaining(['grid!', 'grid-cols-2']))
    expect(control.findAll('[role="radio"]').map((radio) => radio.text())).toEqual(['Grupos de insumo', 'Insumos'])
    expect(wrapper.find('[data-part="scope-tabs"]').classes()).not.toContain('overflow-x-auto')
  })

  it('keeps the natural width of the tabs on a tablet, inside a scroll area', () => {
    // Stock-Count 13 · case 18
    mockScreenWidth(768)
    const wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(SelectionScopeTabs, { scope: 'items', itemGroups: ITEM_GROUP_OPTIONS, preview: SELECTION_PREVIEW, itemGroupIds: [], items: [] }),
          ),
      },
      { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )

    expect(wrapper.get('[data-part="scope-tabs"] [role="radiogroup"]').classes()).toContain('w-max')
    expect(wrapper.find('[data-part="scope-tabs"]').classes()).toContain('overflow-x-auto')
  })
})
