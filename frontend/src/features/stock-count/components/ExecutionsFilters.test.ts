import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { BaseSelect } from '@/shared/components'

import { ORIGIN_OPTIONS } from '../constants'
import { EXECUTIONS_DEFAULTS } from '../schemas/filters.schema'
import ExecutionsFilters from './ExecutionsFilters.vue'

describe('ExecutionsFilters', () => {
  it('searches by name, code or item, and keeps "Rotina" in the origin filter', () => {
    // Stock-Count 54 · case 16
    const wrapper = mount(ExecutionsFilters, { props: { filters: EXECUTIONS_DEFAULTS, searchText: '' } })

    const search = wrapper.get('input[type="search"]')
    expect(search.attributes('placeholder')).toBe('Buscar por nome, código ou insumo...')
    expect(search.attributes('aria-label')).toBe('Buscar por nome, código ou insumo')
    const origin = wrapper.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por origem')!
    expect(origin.props('options')).toEqual(ORIGIN_OPTIONS)
    expect(ORIGIN_OPTIONS.map((option) => option.label)).toEqual(['Origem', 'Rotina', 'Avulsa', 'Corretiva'])
  })
})
