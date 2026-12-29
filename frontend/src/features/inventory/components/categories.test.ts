import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import CategoryFilters from './CategoryFilters.vue'

describe('CategoryFilters', () => {
  it('leaves the count to the table footer', () => {
    // case 11 (UI 15 D5: "Exibindo N categorias" moved to the footer of the table)
    const wrapper = mount(CategoryFilters, { props: { searchText: '', status: null } })
    expect(wrapper.find('[data-part="count"]').exists()).toBe(false)
  })

  it('highlights the status in use instead of a badge', async () => {
    // Inventory 06 revision 3
    const wrapper = mount(CategoryFilters, { props: { searchText: 'carn', status: null } })

    expect(wrapper.text()).not.toContain('Filtro ativo')
    expect(wrapper.getComponent({ name: 'BaseSelect' }).props('highlighted')).toBe(false)
    await wrapper.setProps({ status: 'inactive' })
    expect(wrapper.getComponent({ name: 'BaseSelect' }).props('highlighted')).toBe(true)
  })
})
