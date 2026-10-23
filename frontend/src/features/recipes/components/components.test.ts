import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { RecipeCategory } from '../types'
import RecipeCategoriesTable from './RecipeCategoriesTable.vue'

const CATEGORY: RecipeCategory = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Massas',
  is_active: true,
  recipe_count: 4,
  created_at: '2026-10-21T15:00:00Z',
  updated_at: '2026-10-21T15:00:00Z',
}

function mountTable(categories: RecipeCategory[], props: Record<string, unknown> = {}) {
  return mount(
    { render: () => h(BaseTooltipProvider, () => h(RecipeCategoriesTable, { categories, ...props })) },
    { attachTo: document.body },
  )
}

async function openMenu(wrapper: ReturnType<typeof mountTable>, name: string): Promise<string[]> {
  await wrapper.get(`button[aria-label="Ações para ${name}"]`).trigger('keydown', { key: 'Enter' })
  await new Promise((resolve) => setTimeout(resolve, 0))
  return [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim() ?? '')
}

describe('RecipeCategoriesTable', () => {
  it('counts the recipes in the "Fichas" column and mutes an inactive row', () => {
    // case 06
    const inactive = { ...CATEGORY, id: '11111111-1111-4111-8111-111111111111', name: 'Bebidas', is_active: false, recipe_count: 0 }
    const wrapper = mountTable([CATEGORY, inactive])

    expect(wrapper.findAll('th').map((cell) => cell.text())).toContain('Fichas')
    const [active, muted] = wrapper.findAll('tbody tr')
    expect(active!.findAll('td').map((cell) => cell.text()).slice(0, 3)).toEqual(['Massas', '4', '21/10/2026'])
    expect(muted!.text()).toContain('Inativa')
    expect(muted!.classes().join(' ')).toMatch(/muted|opacity|text-text-muted/)
    wrapper.unmount()
  })

  it.each([
    [true, ['Renomear', 'Inativar', 'Excluir']],
    [false, ['Renomear', 'Reativar', 'Excluir']],
  ])('offers the actions of a category (active: %s)', async (isActive, actions) => {
    // case 07
    const wrapper = mountTable([{ ...CATEGORY, is_active: isActive }])

    expect(await openMenu(wrapper, 'Massas')).toEqual(actions)
    wrapper.unmount()
  })

  it('offers the suggested categories when there is none', () => {
    const wrapper = mountTable([])

    expect(wrapper.text()).toContain('Nenhuma categoria cadastrada.')
    expect(wrapper.text()).toContain('Usar categorias sugeridas')
    wrapper.unmount()
  })
})
