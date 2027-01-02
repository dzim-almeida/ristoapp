import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { AxiosError } from 'axios'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, nextTick } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { teamService } from '../service'
import type { Paginated, TeamMember } from '../types'
import TeamView from './TeamView.vue'

function page(names: string[], meta: Partial<Paginated<TeamMember>['meta']> = {}): Paginated<TeamMember> {
  return {
    data: names.map((name, index) => ({
      id: `00000000-0000-4000-8000-00000000000${index}`,
      user_id: `10000000-0000-4000-8000-00000000000${index}`,
      name,
      email: `${index}@ristoapp.com`,
      phone: null,
      role: 'cook',
      status: 'active',
      joined_at: '2024-06-15T12:00:00Z',
      is_owner: false,
    })),
    meta: { page: 1, page_size: 20, total_items: names.length, total_pages: 1, ...meta },
  }
}

let router: Router
let wrapper: VueWrapper | undefined

async function mountView(path: string) {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/configuracoes/equipe', name: 'equipe', component: { render: () => null } },
      { path: '/configuracoes/equipe/novo', name: 'equipe-novo', component: { render: () => null } },
    ],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(TeamView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Admin', email: 'admin@ristoapp.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
  })
  vi.spyOn(teamService, 'getSummary').mockResolvedValue({ total: 1, admin: 1, stockist: 0, cook: 0 })
})

afterEach(() => {
  history.replaceState(null, '')
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('TeamView', () => {
  it('moves to the last page when the page asked is past the end', async () => {
    // case 24
    vi.spyOn(teamService, 'listMembers').mockResolvedValue(page([], { page: 4, total_items: 50, total_pages: 3 }))

    await mountView('/configuracoes/equipe?pagina=4')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ pagina: '3' })
  })

  it('keeps the current rows, busy, while the next page loads', async () => {
    // case 25
    let answer!: (value: Paginated<TeamMember>) => void
    const list = vi.spyOn(teamService, 'listMembers').mockResolvedValueOnce(page(['Pessoa Um'], { total_items: 30, total_pages: 2 }))
    await mountView('/configuracoes/equipe')
    list.mockReturnValueOnce(new Promise((resolve) => (answer = resolve)))

    await router.replace({ query: { pagina: '2' } })
    await flushPromises()

    expect(document.querySelector('table')!.getAttribute('aria-busy')).toBe('true')
    expect(document.body.textContent).toContain('Pessoa Um')

    answer(page(['Pessoa Dois'], { page: 2, total_items: 30, total_pages: 2 }))
    await flushPromises()
    expect(document.querySelector('table')!.getAttribute('aria-busy')).toBeNull()
    expect(document.body.textContent).toContain('Pessoa Dois')
  })

  it('renders the heading and the four indicators', async () => {
    vi.spyOn(teamService, 'listMembers').mockResolvedValue(page(['Pessoa Um']))

    await mountView('/configuracoes/equipe')

    expect(document.querySelector('h1')?.textContent).toBe('Gestão de Equipe')
    expect(document.querySelectorAll('[data-part="summary"] li')).toHaveLength(4)
  })

  it('shows the notice brought from the registration once and removes it from the history', async () => {
    // Team 05, case 35
    vi.spyOn(teamService, 'listMembers').mockResolvedValue(page(['Fernanda Santos']))
    history.replaceState({ teamNotice: 'Cadastro de Fernanda Santos concluído. No primeiro acesso, será pedida uma senha nova.' }, '')

    await mountView('/configuracoes/equipe')

    expect(document.querySelector('[role="status"]')?.textContent).toContain('Cadastro de Fernanda Santos concluído.')
    expect(history.state.teamNotice).toBeUndefined()
  })

  it('goes to the registration from "Adicionar Membro"', async () => {
    // Team 05 §10.1
    vi.spyOn(teamService, 'listMembers').mockResolvedValue(page(['Pessoa Um']))
    await mountView('/configuracoes/equipe')

    const add = [...document.querySelectorAll('button')].find((button) => button.textContent?.includes('Adicionar Membro'))!
    add.click()
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('equipe-novo')
  })

  it.each([
    [false, false],
    [true, true],
  ])('hands is_owner of the session to the table: %s', async (isOwner, hasMenu) => {
    // Team 07, case 14
    const auth = useAuthStore()
    auth.company = { ...auth.company!, is_owner: isOwner }
    const list = page(['Beatriz Lima'])
    vi.spyOn(teamService, 'listMembers').mockResolvedValue({ ...list, data: [{ ...list.data[0]!, role: 'admin' }] })

    await mountView('/configuracoes/equipe')

    expect(document.querySelector('button[aria-label="Ações para Beatriz Lima"]') !== null).toBe(hasMenu)
  })

  it('shows why a reactivation was refused, although it opens no dialog', async () => {
    // Team 07, revision 1
    const list = page(['Marcos Silva'])
    vi.spyOn(teamService, 'listMembers').mockResolvedValue({ ...list, data: [{ ...list.data[0]!, status: 'inactive' }] })
    vi.spyOn(teamService, 'changeStatus').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))
    await mountView('/configuracoes/equipe')

    const trigger = document.querySelector<HTMLButtonElement>('button[aria-label="Ações para Marcos Silva"]')!
    trigger.focus()
    trigger.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
    await flushPromises()
    await nextTick()
    const item = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((el) => el.textContent?.includes('Reativar acesso'))!
    item.click()
    await flushPromises()

    expect(document.querySelector('[role="alert"]')?.textContent).toContain('Não foi possível conectar')
  })

  it('shows the new password of a member in the reset dialog (Team 05)', async () => {
    // Team 05, cases 37 and 40 on the screen
    const list = page(['Marcos Silva'])
    vi.spyOn(teamService, 'listMembers').mockResolvedValue(list)
    vi.spyOn(teamService, 'resetPassword').mockResolvedValue({ member: list.data[0]!, temporary_password: 'K7QM-9XRT-4HWZ' })
    await mountView('/configuracoes/equipe')

    const trigger = document.querySelector<HTMLButtonElement>('button[aria-label="Ações para Marcos Silva"]')!
    trigger.focus()
    trigger.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
    await flushPromises()
    await nextTick()
    const item = [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((el) => el.textContent?.includes('Gerar nova senha provisória'))!
    item.click()
    await flushPromises()
    const confirm = [...document.querySelectorAll('button')].find((button) => button.textContent?.trim() === 'Gerar senha')!
    confirm.click()
    await flushPromises()

    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.textContent).toContain('A senha anterior deixou de funcionar.')
    expect(dialog.textContent).toContain('K7QM-9XRT-4HWZ')

    const finish = [...dialog.querySelectorAll('button')].find((button) => button.textContent?.includes('Concluir e Fechar'))!
    finish.click()
    await flushPromises()

    expect(document.body.textContent).not.toContain('K7QM-9XRT-4HWZ')
    expect(document.body.textContent).toContain('Nova senha provisória de Marcos Silva emitida.')
  })
})
