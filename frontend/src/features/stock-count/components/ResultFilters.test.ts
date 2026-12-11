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
})
