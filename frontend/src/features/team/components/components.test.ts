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
    is_owner: false,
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

describe('TeamMembersTable — owner and admins (Team 07)', () => {
  const lock = (name: string, label: string) => row(name).querySelector(`button[aria-label="${label}"]`)
  const menu = (name: string) => row(name).querySelector(`button[aria-label="Ações para ${name}"]`)

  function mountTeam(currentUserIsOwner: boolean) {
    mountTable(
      [
        member({ name: 'Helena Dona', role: 'admin', is_owner: true }),
        member({ name: 'Beatriz Lima', role: 'admin' }),
        member({ name: 'Mariana Costa', role: 'cook' }),
      ],
      { currentUserIsOwner },
    )
  }

  it("shows the \"Dono\" badge on the owner's row only", () => {
    // Team 07, case 09
    mountTeam(false)

    expect(row('Helena Dona').textContent).toContain('Dono')
    expect(row('Beatriz Lima').textContent).not.toContain('Dono')
    expect(row('Mariana Costa').textContent).not.toContain('Dono')
  })

  it('puts the "Dono" badge before "Você" on the own row of the owner', () => {
    // Team 07 §4
    mountTable([member({ user_id: ME, name: 'Helena Dona', role: 'admin', is_owner: true })], { currentUserIsOwner: true })

    expect(row('Helena Dona').textContent).toMatch(/Dono\s*Você/)
  })

  it('locks another admin and the owner for a common admin, and keeps the menu of a cook', () => {
    // Team 07, case 10
    mountTeam(false)

    expect(lock('Beatriz Lima', 'Só o dono do restaurante pode alterar outro administrador')).not.toBeNull()
    expect(menu('Beatriz Lima')).toBeNull()
    expect(lock('Helena Dona', 'Só o próprio dono pode alterar a conta dele')).not.toBeNull()
    expect(menu('Helena Dona')).toBeNull()
    expect(menu('Mariana Costa')).not.toBeNull()
  })

  it('keeps the menu of another admin for the owner', () => {
    // Team 07, case 11
    mountTable([member({ name: 'Beatriz Lima', role: 'admin' })], { currentUserIsOwner: true })

    expect(menu('Beatriz Lima')).not.toBeNull()
  })

  it.each([
    [false, ['Estoquista', 'Cozinheiro']],
    [true, ['Administrador', 'Estoquista', 'Cozinheiro']],
  ])('offers the roles of the menu when the viewer is the owner: %s', async (currentUserIsOwner, roles) => {
    // Team 07, case 15
    mountTable([member({ name: 'Mariana Costa', role: 'cook' })], { currentUserIsOwner })

    await openMenu('Mariana Costa')

    expect([...document.querySelectorAll('[role="menuitemradio"]')].map((item) => item.textContent?.trim())).toEqual(roles)
  })
})

describe('TeamFilters', () => {
  function mountFilters(props: Record<string, unknown> = {}) {
    wrapper = mount(TeamFilters, {
      props: { searchText: '', role: null, status: null, ...props },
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

  it('leaves the count to the table footer', () => {
    // case 32 (UI 15 D5: "Exibindo N membros" moved to the footer of the table)
    mountFilters()
    expect(wrapper!.find('[data-part="count"]').exists()).toBe(false)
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
