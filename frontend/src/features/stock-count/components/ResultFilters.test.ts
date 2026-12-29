import { mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import ResultFilters from './ResultFilters.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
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

  it('filters by card in a count with cards and by group in an old one (Stock-Count 58 · case 05)', () => {
    const GROUPS = [{ id: '4e5f6071-8293-4d0e-9f2a-3b4c5d6e7f80', name: 'Laticínios' }]
    const mountFilters = (byCard: boolean) =>
      mount({
        render: () =>
          h(BaseTooltipProvider, () =>
            h(ResultFilters, { filters: { search: '', groupId: null, divergence: 'all', page: 1 }, groups: GROUPS, isAdmin: true, searchText: '', byCard }),
          ),
      })
    wrapper = mountFilters(true)
    const [group] = wrapper.findAllComponents(BaseSelect)
    expect(group!.props('label')).toBe('Filtrar por cartão')
    expect(group!.props('options')[0]).toEqual({ value: null, label: 'Todos os cartões' })
    wrapper.unmount()

    wrapper = mountFilters(false)
    const [old] = wrapper.findAllComponents(BaseSelect)
    expect(old!.props('label')).toBe('Filtrar por grupo')
    expect(old!.props('options')[0]).toEqual({ value: null, label: 'Todos os grupos' })
  })
})
