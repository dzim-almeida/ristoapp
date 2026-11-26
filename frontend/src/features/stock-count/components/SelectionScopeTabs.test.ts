import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseCheckbox, BaseSegmentedControl, BaseTooltipProvider } from '@/shared/components'
import { h, ref } from 'vue'

import { CATEGORIES, GROUP_OPTIONS, SELECTION_PREVIEW } from '../fixtures'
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
