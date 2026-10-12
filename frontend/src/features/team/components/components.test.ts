import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h, nextTick } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { TeamMember } from '../types'
import EditMemberDialog from './EditMemberDialog.vue'
import TeamFilters from './TeamFilters.vue'
import TeamMembersTable from './TeamMembersTable.vue'
import TeamSummaryCards from './TeamSummaryCards.vue'

const ME = '11111111-1111-4111-8111-111111111111'

function member(overrides: Partial<TeamMember>): TeamMember {
  return {
    id: crypto.randomUUID(),
    user_id: crypto.randomUUID(),
    name: 'Marcos Silva',
    email: 'marcos.silva@ristoapp.com',
    phone: '11987654321',
    role: 'stockist',
    status: 'active',
    joined_at: '2024-08-20T12:00:00Z',
    ...overrides,
  }
}

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

function mountTable(members: TeamMember[], props: Record<string, unknown> = {}) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(TeamMembersTable, { members, currentUserId: ME, ...props })) },
    { attachTo: document.body },
  )
  return wrapper
}

const row = (name: string) => [...document.querySelectorAll('tbody tr')].find((tr) => tr.textContent?.includes(name))!

async function openMenu(name: string): Promise<string[]> {
  const trigger = document.querySelector<HTMLButtonElement>(`button[aria-label="Ações para ${name}"]`)!
  trigger.focus()
  trigger.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
  await flushPromises()
  await nextTick()
  return [...document.querySelectorAll('[role="menu"] [role^="menuitem"], [role="menu"] [role="group"]')].map(
    (item) => item.getAttribute('aria-label') ?? item.textContent?.trim() ?? '',
  )
}

describe('TeamMembersTable', () => {
  it('marks the own row with "Você" and a lock instead of the menu', () => {
    // case 26
    mountTable([member({ user_id: ME, name: 'Carlos André', role: 'admin' })])

    const own = row('Carlos André')
    expect(own.textContent).toContain('Você')
    expect(own.querySelector('button[aria-label="Seu próprio acesso não pode ser alterado aqui"]')).not.toBeNull()
    expect(own.querySelector('button[aria-label^="Ações para"]')).toBeNull()
  })

  it('dims an inactive row, greys its role and offers only edit and reactivate', async () => {
    // case 27
    mountTable([member({ name: 'Gabriel Toledo', status: 'inactive' })])

    const inactive = row('Gabriel Toledo')
    expect(inactive.className).toContain('text-text-muted')
    expect(inactive.querySelector('[data-part="role"]')!.className).toContain('bg-surface-subtle')
    const items = await openMenu('Gabriel Toledo')
    expect(items).toContain('Reativar acesso')
    expect(items.some((item) => item.includes('Cargo'))).toBe(false)
  })

  it('shows the pending badge and offers deletion', async () => {
    // case 28
    mountTable([member({ name: 'Fernanda Santos', status: 'pending' })])

    const badge = row('Fernanda Santos').querySelector('[data-part="status"]')!
    expect(badge.textContent?.trim()).toBe('Aguardando primeiro acesso')
    expect(badge.className).toContain('uppercase')
    expect(await openMenu('Fernanda Santos')).toContain('Excluir')
  })

  it('offers neither delete nor reactivate for an active member', async () => {
    // case 29
    mountTable([member({ name: 'Marcos Silva' })])

    const items = await openMenu('Marcos Silva')
    expect(items).not.toContain('Excluir')
    expect(items).not.toContain('Reativar acesso')
    expect(items).toContain('Desativar acesso')
  })

  it('names each menu after its member', () => {
    // case 30
    mountTable([member({ name: 'Marcos Silva' }), member({ name: 'Mariana Costa' })])

    expect(document.querySelector('button[aria-label="Ações para Marcos Silva"]')).not.toBeNull()
    expect(document.querySelector('button[aria-label="Ações para Mariana Costa"]')).not.toBeNull()
  })

  it('offers to clear the filters when nothing matches', async () => {
    // case 33
    mountTable([], { hasFilters: true })
    const table = wrapper!.findComponent(TeamMembersTable)

    expect(document.body.textContent).toContain('Nenhum colaborador encontrado')
    const clear = [...document.querySelectorAll('button')].find((b) => b.textContent?.trim() === 'Limpar filtros')!
    clear.click()
    await flushPromises()
    expect(table.emitted('clearFilters')).toHaveLength(1)
  })

  it('shows the error with a retry', async () => {
    // case 34
    mountTable([], { error: 'Não foi possível conectar ao servidor.' })
    const table = wrapper!.findComponent(TeamMembersTable)

    expect(document.body.textContent).toContain('Não foi possível carregar a equipe')
    const retry = [...document.querySelectorAll('button')].find((b) => b.textContent?.trim() === 'Tentar novamente')!
    retry.click()
    await flushPromises()
    expect(table.emitted('retry')).toHaveLength(1)
  })

  it('emits the requested action with the member', async () => {
    const marcos = member({ name: 'Marcos Silva' })
    mountTable([marcos])
    const table = wrapper!.findComponent(TeamMembersTable)

    await openMenu('Marcos Silva')
    const deactivate = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((i) => i.textContent?.includes('Desativar acesso'))!
    deactivate.click()
    await flushPromises()

    expect(table.emitted('request')?.[0]).toEqual([{ kind: 'deactivate' }, marcos])
  })
})

describe('MemberActionsMenu — new temporary password (Team 05)', () => {
  it.each(['active', 'pending', 'inactive'] as const)('offers it to a %s member, right after "Editar dados"', async (status) => {
    // Team 05, cases 36 and D7
    mountTable([member({ name: 'Marcos Silva', status })])

    const items = await openMenu('Marcos Silva')
    expect(items.indexOf('Gerar nova senha provisória')).toBe(items.indexOf('Editar dados') + 1)
  })

  it('never shows it on the own row, which has no menu', () => {
    // Team 05, case 36
    mountTable([member({ user_id: ME, name: 'Carlos André', role: 'admin' })])

    expect(row('Carlos André').querySelector('button[aria-label^="Ações para"]')).toBeNull()
  })
})

describe('TeamFilters', () => {
  function mountFilters(props: Record<string, unknown> = {}) {
    wrapper = mount(TeamFilters, {
      props: { searchText: '', role: null, status: null, total: 6, ...props },
      attachTo: document.body,
    })
    return wrapper
  }

  it('highlights the selects in use instead of a "Filtro ativo" badge', async () => {
    // case 31 (Team 04 revision: the badge became the highlight of the chosen filters)
    mountFilters({ searchText: 'ana' })
    const highlighted = () => wrapper!.findAllComponents({ name: 'BaseSelect' }).map((select) => select.props('highlighted'))

    expect(wrapper!.text()).not.toContain('Filtro ativo')
    expect(highlighted()).toEqual([false, false])
    await wrapper!.setProps({ role: 'cook', status: 'inactive' })
    expect(highlighted()).toEqual([true, true])
  })

  it('counts in the singular and the plural', async () => {
    // case 32
    mountFilters({ total: 1 })
    expect(wrapper!.get('[data-part="count"]').text()).toBe('Exibindo 1 membro')

    await wrapper!.setProps({ total: 6 })
    expect(wrapper!.get('[data-part="count"]').text()).toBe('Exibindo 6 membros')
    expect(wrapper!.get('[data-part="count"]').attributes('aria-live')).toBe('polite')
  })

  it('clears the search with the X and applies it at once', async () => {
    // Revision of the filters: the X of the design in place of the blue one of the browser
    mountFilters({ searchText: 'ana' })

    await wrapper!.get('button[aria-label="Limpar busca"]').trigger('click')

    expect(wrapper!.emitted('update:searchText')?.at(-1)).toEqual([''])
    expect(wrapper!.emitted('applySearch')).toHaveLength(1)
  })

  it('applies the search on Enter', async () => {
    mountFilters({ searchText: 'ana' })

    await wrapper!.get('input[type="search"]').trigger('keydown', { key: 'Enter' })

    expect(wrapper!.emitted('applySearch')).toHaveLength(1)
  })
})

describe('TeamSummaryCards', () => {
  it('shows four loading cards', () => {
    // case 35
    wrapper = mount(TeamSummaryCards, { props: { summary: null, loading: true, error: false } })

    expect(wrapper.findAll('li')).toHaveLength(4)
    expect(wrapper.findAll('dd .animate-pulse')).toHaveLength(4)
  })

  it('shows the counts of each role', () => {
    wrapper = mount(TeamSummaryCards, {
      props: { summary: { total: 8, admin: 2, stockist: 3, cook: 3 }, loading: false, error: false },
    })

    expect(wrapper.findAll('dd').map((dd) => dd.text())).toEqual(['8', '2', '3', '3'])
  })
})

describe('EditMemberDialog', () => {
  it('opens with the current name and the formatted phone, and the e-mail as text', async () => {
    // case 46
    const marcos = member({ name: 'Marcos Silva', phone: '11987654321' })
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(EditMemberDialog, { open: true, member: marcos, errors: {}, pending: false })) },
      { attachTo: document.body },
    )
    await flushPromises()

    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.querySelector<HTMLInputElement>('input[name="name"]')!.value).toBe('Marcos Silva')
    expect(dialog.querySelector<HTMLInputElement>('input[name="phone"]')!.value).toBe('(11) 98765-4321')
    expect(dialog.textContent).toContain('marcos.silva@ristoapp.com')
    expect(dialog.textContent).toContain('O e-mail não pode ser alterado.')
    expect(dialog.querySelector('input[type="email"]')).toBeNull()
  })
})
