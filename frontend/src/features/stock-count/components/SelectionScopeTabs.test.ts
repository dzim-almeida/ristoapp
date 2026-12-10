import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { BaseCheckbox, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'
import { h, ref } from 'vue'

import { CATEGORIES, GROUP_OPTIONS, SELECTION_PREVIEW } from '../test-support/fixtures'
import { mockScreenWidth } from '../test-support/test-screen'
import SelectionScopeTabs from './SelectionScopeTabs.vue'

describe('SelectionScopeTabs', () => {
  it('keeps the choice of a tab when the user comes back to it, and changes the help', async () => {
    // Stock-Count 09 · case 32
    const scope = ref<'all' | 'categories' | 'groups' | 'items'>('groups')
    const groupIds = ref<string[]>([])
    const wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(SelectionScopeTabs, {
              scope: scope.value,
              categories: CATEGORIES,
              groups: GROUP_OPTIONS,
              preview: SELECTION_PREVIEW,
              categoryIds: [],
              groupIds: groupIds.value,
              items: [],
              'onUpdate:scope': (next: typeof scope.value) => (scope.value = next),
              'onUpdate:groupIds': (next: string[]) => (groupIds.value = next),
            }),
          ),
      },
      { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    const help = () => wrapper.get('[data-part="scope-help"]').text()
    expect(help()).toBe('Selecione um ou mais grupos ativos. Um insumo que está em mais de um grupo entra uma vez.')

    wrapper.findAllComponents(BaseCheckbox)[1]!.vm.$emit('update:modelValue', true)
    await flushPromises()
    expect(groupIds.value).toEqual([GROUP_OPTIONS[1]!.id])

    wrapper.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'all')
    await flushPromises()
    expect(help()).toBe('Todos os insumos ativos entram na contagem: bruto, revenda e semi-preparado.')
    expect(wrapper.get('[data-part="scope-total"]').text()).toBe('38 insumos ativos')

    wrapper.getComponent(BaseSegmentedControl).vm.$emit('update:modelValue', 'groups')
    await flushPromises()
    expect(wrapper.findAllComponents(BaseCheckbox).map((box) => box.props('modelValue'))).toEqual([false, true])
  })
})

describe('SelectionScopeTabs on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('shows the four scopes in a 2×2 grid, none hidden by a scroll', () => {
    // Stock-Count 13 · case 18
    mockScreenWidth(390)
    const wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(SelectionScopeTabs, { scope: 'all', categories: CATEGORIES, groups: GROUP_OPTIONS, preview: SELECTION_PREVIEW, categoryIds: [], groupIds: [], items: [] }),
          ),
      },
      { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )

    const control = wrapper.get('[data-part="scope-tabs"] [role="radiogroup"]')
    expect(control.classes()).toEqual(expect.arrayContaining(['grid!', 'grid-cols-2']))
    expect(control.findAll('[role="radio"]').map((radio) => radio.text())).toEqual(['Todos os insumos', 'Categorias', 'Grupos', 'Itens'])
    expect(wrapper.find('[data-part="scope-tabs"]').classes()).not.toContain('overflow-x-auto')
  })

  it('keeps the natural width of the tabs on a tablet, inside a scroll area', () => {
    // Stock-Count 13 · case 18
    mockScreenWidth(768)
    const wrapper = mount(
      {
        render: () =>
          h(BaseTooltipProvider, () =>
            h(SelectionScopeTabs, { scope: 'all', categories: CATEGORIES, groups: GROUP_OPTIONS, preview: SELECTION_PREVIEW, categoryIds: [], groupIds: [], items: [] }),
          ),
      },
      { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )

    expect(wrapper.get('[data-part="scope-tabs"] [role="radiogroup"]').classes()).toContain('w-max')
    expect(wrapper.find('[data-part="scope-tabs"]').classes()).toContain('overflow-x-auto')
  })
})
