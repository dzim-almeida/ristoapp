import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { Category } from '../types'
import CategoriesTable from './CategoriesTable.vue'
import CategoryFilters from './CategoryFilters.vue'

const CATEGORY: Category = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Bebidas',
  is_active: true,
  item_count: 12,
  created_at: '2026-10-07T15:00:00Z',
  updated_at: '2026-10-07T15:00:00Z',
}

function mountTable(categories: Category[], props: Record<string, unknown> = {}) {
  return mount({ render: () => h(BaseTooltipProvider, () => h(CategoriesTable, { categories, ...props })) }, { attachTo: document.body })
}

async function openMenu(wrapper: ReturnType<typeof mountTable>, name: string): Promise<string[]> {
  await wrapper.get(`button[aria-label="Ações para ${name}"]`).trigger('keydown', { key: 'Enter' })
  await new Promise((resolve) => setTimeout(resolve, 0))
  return [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim() ?? '')
}

describe('CategoriesTable', () => {
  it('renders an active row with count, date and menu', async () => {
    // case 08
    const wrapper = mountTable([CATEGORY])

    const cells = wrapper.get('tbody tr').findAll('td').map((cell) => cell.text())
    expect(cells.slice(0, 3)).toEqual(['Bebidas', '12', '07/10/2026'])
    expect(await openMenu(wrapper, 'Bebidas')).toEqual(['Renomear', 'Inativar', 'Excluir'])
    wrapper.unmount()
  })

  it('mutes an inactive row and offers to reactivate it', async () => {
    // case 09
    const wrapper = mountTable([{ ...CATEGORY, is_active: false }])

    expect(wrapper.get('tbody tr').text()).toContain('Inativa')
    expect(await openMenu(wrapper, 'Bebidas')).toEqual(['Renomear', 'Reativar', 'Excluir'])
    wrapper.unmount()
  })

  it('shows the three empty states', () => {
    // case 10
    const failed = mountTable([], { error: 'Falha de rede.' })
    expect(failed.text()).toContain('Não foi possível carregar as categorias')
    expect(failed.text()).toContain('Tentar novamente')
    failed.unmount()

    const filtered = mountTable([], { hasFilters: true })
    expect(filtered.text()).toContain('Nenhuma categoria encontrada')
    expect(filtered.text()).toContain('Ajuste a busca ou o filtro.')
    expect(filtered.text()).toContain('Limpar filtros')
    filtered.unmount()

    const empty = mountTable([])
    expect(empty.text()).toContain('Nenhuma categoria cadastrada')
    expect(empty.text()).toContain('Comece pelas categorias mais comuns em restaurantes ou crie as suas.')
    const buttons = empty.findAll('button').map((button) => button.text())
    expect(buttons).toEqual(expect.arrayContaining(['Usar categorias sugeridas', 'Nova Categoria']))
    empty.unmount()
  })
})

describe('CategoryFilters', () => {
  it('counts the categories', () => {
    // case 11
    const one = mount(CategoryFilters, { props: { searchText: '', status: null, total: 1 } })
    const six = mount(CategoryFilters, { props: { searchText: '', status: null, total: 6 } })

    expect(one.get('[data-part="count"]').text()).toBe('Exibindo 1 categoria')
    expect(six.get('[data-part="count"]').text()).toBe('Exibindo 6 categorias')
  })

  it('highlights the status in use instead of a badge', async () => {
    // Inventory 06 revision 3
    const wrapper = mount(CategoryFilters, { props: { searchText: 'carn', status: null, total: 1 } })

    expect(wrapper.text()).not.toContain('Filtro ativo')
    expect(wrapper.getComponent({ name: 'BaseSelect' }).props('highlighted')).toBe(false)
    await wrapper.setProps({ status: 'inactive' })
    expect(wrapper.getComponent({ name: 'BaseSelect' }).props('highlighted')).toBe(true)
  })
})
