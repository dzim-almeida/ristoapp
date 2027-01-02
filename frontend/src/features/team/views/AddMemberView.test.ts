import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { teamService } from '../service'
import type { IssuedPassword } from '../types'
import AddMemberView from './AddMemberView.vue'

const PASSWORD = 'K7QM-9XRT-4HWZ'

const ISSUED: IssuedPassword = {
  member: {
    id: '6b1f8c3e-2f4a-4c1b-9d2e-1a2b3c4d5e6f',
    user_id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
    name: 'Fernanda Santos',
    email: 'fernanda.santos@exemplo.com',
    phone: null,
    role: 'cook',
    status: 'pending',
    joined_at: '2026-10-01T12:00:00Z',
    is_owner: false,
  },
  temporary_password: PASSWORD,
}

function apiError(status: number, code: string, field?: string): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const message = `Mensagem de ${code}.`
  const data = { success: false, error: { code, message, field: field ?? null, details: field ? [{ field, message }] : [] } }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_RESPONSE', config, {}, response)
}

let router: Router
let wrapper: VueWrapper | undefined
const stub = { render: () => null }

async function mountView() {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/configuracoes/equipe', name: 'equipe', component: stub },
      { path: '/configuracoes/equipe/novo', name: 'equipe-novo', component: AddMemberView },
      { path: '/login', name: 'login', component: stub },
    ],
  })
  await router.push('/configuracoes/equipe')
  await router.push('/configuracoes/equipe/novo')
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const input = (name: string) => document.querySelector<HTMLInputElement>(`input[name="${name}"]`)!
const text = () => document.body.textContent ?? ''

async function type(name: string, value: string): Promise<void> {
  const element = input(name)
  element.value = value
  element.dispatchEvent(new Event('input'))
  element.dispatchEvent(new Event('blur'))
  await flushPromises()
}

async function chooseRole(label: string): Promise<void> {
  const radio = [...document.querySelectorAll<HTMLElement>('[role="radio"]')].find((item) => item.textContent?.includes(label))!
  radio.click()
  await vi.advanceTimersByTimeAsync(0)
  await flushPromises()
}

async function waitForCheck(): Promise<void> {
  await vi.advanceTimersByTimeAsync(400)
  await flushPromises()
}

async function submit(): Promise<void> {
  document.querySelector('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
  await flushPromises()
  await vi.advanceTimersByTimeAsync(0)
  await flushPromises()
}

async function fillValid(): Promise<void> {
  await type('email', 'fernanda.santos@exemplo.com')
  await waitForCheck()
  await type('name', 'Fernanda Santos')
  await chooseRole('Cozinheiro')
}

beforeEach(() => {
  vi.useFakeTimers()
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Admin', email: 'admin@ristoapp.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
  })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('AddMemberView', () => {
  it('shows generic examples in the fields, with no real person in them', async () => {
    await mountView()

    expect(input('email').placeholder).toBe('rafael.souza@seurestaurante.com')
    expect(input('name').placeholder).toBe('Ex: Rafael Souza')
    expect(input('phone').placeholder).toBe('(11) 91234-5678')
  })

  it.each([
    [false, ['Estoquista', 'Cozinheiro']],
    [true, ['Administrador', 'Estoquista', 'Cozinheiro']],
  ])('offers the role cards when the viewer is the owner: %s', async (isOwner, roles) => {
    // Team 07, case 16
    const auth = useAuthStore()
    auth.company = { ...auth.company!, is_owner: isOwner }

    await mountView()

    const cards = [...document.querySelectorAll('[role="radio"]')].map((card) => card.textContent ?? '')
    expect(cards).toHaveLength(roles.length)
    roles.forEach((role, index) => expect(cards[index]).toContain(role))
    // No empty column where the admin card would be
    expect(document.querySelector('[role="radiogroup"]')!.className).toContain(isOwner ? 'md:grid-cols-3' : 'md:grid-cols-2')
  })

  it('keeps what was typed when only the owner may do it', async () => {
    // Team 07, case 17 on the screen: the session changed with the page open
    vi.spyOn(teamService, 'checkEmail').mockResolvedValue('available')
    vi.spyOn(teamService, 'createMember').mockRejectedValue(apiError(403, 'OWNER_ONLY_ACTION'))
    await mountView()

    await fillValid()
    await submit()

    expect(document.querySelector('[role="alert"]')!.textContent).toContain('Mensagem de OWNER_ONLY_ACTION.')
    expect(input('email').value).toBe('fernanda.santos@exemplo.com')
    expect(input('name').value).toBe('Fernanda Santos')
    expect(document.querySelector('[role="radio"][aria-checked="true"]')!.textContent).toContain('Cozinheiro')
  })

  it('shows the green notice for a new e-mail after a pause, with one request', async () => {
    // case 11 and criterion "uma requisição"
    const check = vi.spyOn(teamService, 'checkEmail').mockResolvedValue('available')
    await mountView()

    await type('email', 'fernanda.santos@exemplo.com')
    await waitForCheck()

    expect(check).toHaveBeenCalledTimes(1)
    expect(document.querySelector('[data-part="email-check-message"]')?.textContent).toContain('Novo usuário elegível:')
    expect(document.querySelector('[data-part="email-check-icon"] svg')).not.toBeNull()
  })

  it.each([
    ['already_member', 'Este e-mail já faz parte da sua equipe.'],
    ['email_in_use', 'Este e-mail já está em uso no RistoApp.'],
  ] as const)('shows %s as the field error and blocks the submit', async (status, message) => {
    // cases 12 and 13
    vi.spyOn(teamService, 'checkEmail').mockResolvedValue(status)
    const create = vi.spyOn(teamService, 'createMember')
    await mountView()

    await fillValid()
    await submit()

    expect(text()).toContain(message)
    expect(input('email').getAttribute('aria-invalid')).toBe('true')
    expect(create).not.toHaveBeenCalled()
    expect(document.activeElement).toBe(input('email'))
  })

  it('focuses the blocked e-mail before the missing role, in screen order', async () => {
    vi.spyOn(teamService, 'checkEmail').mockResolvedValue('already_member')
    await mountView()

    await type('email', 'marcos.silva@ristoapp.com')
    await waitForCheck()
    await type('name', 'Marcos Silva')
    await submit()

    expect(text()).toContain('Escolha o cargo do colaborador.')
    expect(document.activeElement).toBe(input('email'))
  })

  it('lets the submit go when the check fails', async () => {
    // case 14
    vi.spyOn(teamService, 'checkEmail').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))
    const create = vi.spyOn(teamService, 'createMember').mockResolvedValue(ISSUED)
    await mountView()

    await fillValid()
    expect(text()).toContain('Não foi possível verificar o e-mail agora. Ele será conferido ao salvar.')

    await submit()

    expect(create).toHaveBeenCalledWith({ email: 'fernanda.santos@exemplo.com', name: 'Fernanda Santos', phone: null, role: 'cook' })
  })

  it('asks for the role', async () => {
    // criterion "Escolha o cargo do colaborador."
    vi.spyOn(teamService, 'checkEmail').mockResolvedValue('available')
    const create = vi.spyOn(teamService, 'createMember')
    await mountView()

    await type('email', 'fernanda.santos@exemplo.com')
    await type('name', 'Fernanda Santos')
    await submit()

    expect(text()).toContain('Escolha o cargo do colaborador.')
    expect(create).not.toHaveBeenCalled()
    expect(document.activeElement?.getAttribute('role')).toBe('radio')
  })

  it('shows MEMBER_ALREADY_EXISTS under the e-mail with the focus there', async () => {
    // case 17
    vi.spyOn(teamService, 'checkEmail').mockResolvedValue('available')
    vi.spyOn(teamService, 'createMember').mockRejectedValue(apiError(409, 'MEMBER_ALREADY_EXISTS', 'email'))
    await mountView()

    await fillValid()
    await submit()

    expect(text()).toContain('Se você acabou de cadastrá-lo, gere uma nova senha provisória pela lista da equipe.')
    expect(document.activeElement).toBe(input('email'))
  })

  it('shows a 422 of the role under the cards', async () => {
    // case 19
    vi.spyOn(teamService, 'checkEmail').mockResolvedValue('available')
    vi.spyOn(teamService, 'createMember').mockRejectedValue(apiError(422, 'VALIDATION_ERROR', 'role'))
    await mountView()

    await fillValid()
    await submit()

    const group = document.querySelector('[role="radiogroup"]')!
    const errorId = group.getAttribute('aria-describedby')!
    expect(document.getElementById(errorId)?.textContent).toContain('Mensagem de VALIDATION_ERROR.')
  })

  it('keeps the fields and shows an alert on a network error', async () => {
    // case 20
    vi.spyOn(teamService, 'checkEmail').mockResolvedValue('available')
    vi.spyOn(teamService, 'createMember').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))
    await mountView()

    await fillValid()
    await submit()

    expect(document.querySelector('[role="alert"]')).not.toBeNull()
    expect(input('name').value).toBe('Fernanda Santos')
  })

  it('opens the password dialog, holds "Back" and goes to the list on "Concluir e Fechar"', async () => {
    // cases 33 and the success flow
    vi.spyOn(teamService, 'checkEmail').mockResolvedValue('available')
    vi.spyOn(teamService, 'createMember').mockResolvedValue(ISSUED)
    await mountView()

    await fillValid()
    await submit()

    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.textContent).toContain(PASSWORD)

    router.back()
    await vi.advanceTimersByTimeAsync(0)
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('equipe-novo')

    const finish = [...dialog.querySelectorAll('button')].find((button) => button.textContent?.includes('Concluir e Fechar'))!
    finish.click()
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('equipe')
    expect(text()).not.toContain(PASSWORD)
  })

  it('lets a dropped session leave and drops the password', async () => {
    // case 34
    vi.spyOn(teamService, 'checkEmail').mockResolvedValue('available')
    vi.spyOn(teamService, 'createMember').mockResolvedValue(ISSUED)
    await mountView()
    await fillValid()
    await submit()

    await router.replace({ name: 'login' })
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('login')
    expect(text()).not.toContain(PASSWORD)
  })
})
