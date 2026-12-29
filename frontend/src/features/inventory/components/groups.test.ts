import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import type { Group, GroupCategory } from '../types'
import GroupActionsMenu from './GroupActionsMenu.vue'
import GroupCategoriesTable from './GroupCategoriesTable.vue'
import GroupCategoryActionsMenu from './GroupCategoryActionsMenu.vue'
import GroupsTable from './GroupsTable.vue'

const GROUP: Group = {
  id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
  name: 'Bebidas',
  is_system: false,
  counts_in_cmv: true,
  category_count: 3,
  item_count: 19,
  created_at: '2026-10-07T15:00:00Z',
  updated_at: '2026-10-07T15:00:00Z',
}
const SYSTEM: Group = { ...GROUP, id: '1c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Produção', is_system: true, category_count: 4, item_count: 12 }

const CATEGORY: GroupCategory = { id: '5c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Aves', is_active: true, item_count: 14 }

const router = createRouter({
  history: createMemoryHistory(),
  routes: [{ path: '/estoque/grupos/:groupId', name: 'estoque-grupo', component: { render: () => null } }],
})

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

function mountComponent(component: unknown, props: Record<string, unknown>) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(component as never, props)) },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  return wrapper
}

async function openMenu(name: string): Promise<string[]> {
  await wrapper!.get(`button[aria-label="Ações para ${name}"]`).trigger('keydown', { key: 'Enter' })
  await new Promise((resolve) => setTimeout(resolve, 0))
  return [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim() ?? '')
}

describe('GroupsTable', () => {
  it('renders a regular row for the admin', async () => {
    // case 09
    mountComponent(GroupsTable, { groups: [GROUP], canWrite: true })

    const cells = wrapper!.get('tbody tr').findAll('td').map((cell) => cell.text())
    expect(cells.slice(0, 5)).toEqual(['BebidasConta no CMV', 'Conta no CMV', '3', '19', '07/10/2026'])
    const link = wrapper!.get('tbody a')
    expect(link.text()).toBe('Bebidas')
    expect(link.attributes('href')).toBe(`/estoque/grupos/${GROUP.id}`)
    expect(await openMenu('Bebidas')).toEqual(['Visualizar', 'Renomear', 'Excluir'])
  })

  it('marks the system group: badge, text, padlock and no menu', () => {
    // case 10
    mountComponent(GroupsTable, { groups: [SYSTEM], canWrite: true })

    const row = wrapper!.get('tbody tr')
    expect(row.text()).toContain('Sistema')
    expect(row.text()).toContain('Insumos produzidos pelas fichas de produção')
    expect(row.find('[aria-label="Grupo mantido pelo sistema"]').exists()).toBe(true)
    expect(row.find('button').exists()).toBe(false)
  })

  it('has no actions column for a read-only role', () => {
    // case 11
    mountComponent(GroupsTable, { groups: [GROUP, SYSTEM] })

    expect(wrapper!.findAll('thead th').map((cell) => cell.text())).not.toContain('Ações')
    expect(wrapper!.findAll('thead th')).toHaveLength(5)
    expect(wrapper!.find('tbody button').exists()).toBe(false)
  })

  it('shows the empty states', () => {
    // case 12
    mountComponent(GroupsTable, { groups: [], error: 'Falha de rede.' })
    expect(wrapper!.text()).toContain('Não foi possível carregar os grupos')
    expect(wrapper!.text()).toContain('Tentar novamente')
    wrapper!.unmount()

    mountComponent(GroupsTable, { groups: [], hasFilters: true })
    expect(wrapper!.text()).toContain('Nenhum grupo encontrado')
    expect(wrapper!.text()).toContain('Ajuste a busca ou os filtros.')
    expect(wrapper!.text()).toContain('Limpar filtros')
    wrapper!.unmount()

    mountComponent(GroupsTable, { groups: [], canWrite: true })
    expect(wrapper!.text()).toContain('Nenhum grupo cadastrado')
    expect(wrapper!.text()).toContain('Crie o primeiro grupo para organizar os insumos, como Carnes e Aves, Hortifruti ou Bebidas.')
    expect(wrapper!.findAll('button').map((button) => button.text())).toContain('Novo Grupo')
    wrapper!.unmount()

    mountComponent(GroupsTable, { groups: [] })
    expect(wrapper!.text()).toContain('Peça ao administrador para cadastrar os grupos.')
    expect(wrapper!.findAll('button')).toHaveLength(0)
  })
})

describe('GroupCategoriesTable', () => {
  it('renders an active category with the count and the menu', async () => {
    // case 13
    mountComponent(GroupCategoriesTable, { categories: [CATEGORY], canWrite: true })

    const cells = wrapper!.get('tbody tr').findAll('td').map((cell) => cell.text())
    expect(cells.slice(0, 2)).toEqual(['Aves', '14'])
    expect(await openMenu('Aves')).toEqual(['Renomear', 'Inativar', 'Desvincular'])
  })

  it('mutes an inactive category and offers to reactivate it', async () => {
    // case 14
    mountComponent(GroupCategoriesTable, { categories: [{ ...CATEGORY, is_active: false, item_count: 0 }], canWrite: true })

    expect(wrapper!.get('tbody tr').text()).toContain('Inativa')
    expect(await openMenu('Aves')).toEqual(['Renomear', 'Reativar', 'Desvincular'])
  })

  it('has no actions column for a read-only role and for the system group', () => {
    // case 15
    mountComponent(GroupCategoriesTable, { categories: [CATEGORY] })
    expect(wrapper!.findAll('thead th')).toHaveLength(2)
    expect(wrapper!.find('tbody button').exists()).toBe(false)
    wrapper!.unmount()

    mountComponent(GroupCategoriesTable, { categories: [CATEGORY], canWrite: true, isSystem: true })
    expect(wrapper!.findAll('thead th')).toHaveLength(2)
    expect(wrapper!.find('tbody button').exists()).toBe(false)
  })

  it('shows the empty states', () => {
    // case 16
    mountComponent(GroupCategoriesTable, { categories: [], hasFilters: true })
    expect(wrapper!.text()).toContain('Nenhuma categoria encontrada')
    expect(wrapper!.text()).toContain('Ajuste a busca ou o filtro.')
    expect(wrapper!.text()).toContain('Limpar filtros')
    wrapper!.unmount()

    mountComponent(GroupCategoriesTable, { categories: [], canWrite: true })
    expect(wrapper!.text()).toContain('Nenhuma categoria neste grupo')
    expect(wrapper!.text()).toContain('Adicione categorias para classificar os insumos do grupo. No cadastro do insumo, a categoria é opcional.')
    expect(wrapper!.findAll('button').map((button) => button.text())).toContain('Adicionar Categoria')
    wrapper!.unmount()

    mountComponent(GroupCategoriesTable, { categories: [] })
    expect(wrapper!.text()).toContain('O administrador ainda não adicionou categorias a este grupo.')
    expect(wrapper!.findAll('button')).toHaveLength(0)
    wrapper!.unmount()

    mountComponent(GroupCategoriesTable, { categories: [], canWrite: true, isSystem: true })
    expect(wrapper!.text()).toContain('As categorias deste grupo vêm das fichas técnicas de produção.')
    expect(wrapper!.findAll('button')).toHaveLength(0)
  })
})

describe('row menus', () => {
  it('only ask: the group menu emits the action and the group', async () => {
    // case 17
    mountComponent(GroupActionsMenu, { group: GROUP })
    await wrapper!.get('button[aria-label="Ações para Bebidas"]').trigger('keydown', { key: 'Enter' })
    await new Promise((resolve) => setTimeout(resolve, 0))
    const items = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
    items.find((item) => item.textContent?.includes('Excluir'))!.click()
    await new Promise((resolve) => setTimeout(resolve, 0))

    const menu = wrapper!.findComponent(GroupActionsMenu)
    expect(menu.emitted('request')?.[0]).toEqual([{ kind: 'delete' }, GROUP])
  })

  it('only ask: the category menu emits the action and the category', async () => {
    // case 17
    mountComponent(GroupCategoryActionsMenu, { category: CATEGORY })
    await wrapper!.get('button[aria-label="Ações para Aves"]').trigger('keydown', { key: 'Enter' })
    await new Promise((resolve) => setTimeout(resolve, 0))
    const items = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')]
    items.find((item) => item.textContent?.includes('Desvincular'))!.click()
    await new Promise((resolve) => setTimeout(resolve, 0))

    const menu = wrapper!.findComponent(GroupCategoryActionsMenu)
    expect(menu.emitted('request')?.[0]).toEqual([{ kind: 'unlink' }, CATEGORY])
  })
})
