import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed, h, nextTick } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { routes } from '@/router'
import { BaseTooltipProvider } from '@/shared/components'
import AppUserMenu from '@/shared/layout/MainLayout/AppUserMenu.vue'
import { CURRENT_USER } from '@/shared/layout/MainLayout/useCurrentUser'

import { MY_PIN_ROUTE_NAME } from '../constants'
import { operationalService } from '../service'
import MyPinView from './MyPinView.vue'

function wrongPassword(): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code: 'INVALID_PASSWORD', message: 'Senha incorreta.', field: 'password', details: [] } }
  return new AxiosError('x', 'ERR_BAD_REQUEST', config, {}, { status: 422, data, statusText: '', headers: {}, config } as AxiosResponse)
}

function screen(touch: boolean) {
  vi.stubGlobal('matchMedia', (query: string) => ({ matches: touch, media: query, addEventListener: () => {}, removeEventListener: () => {} }))
}

let wrapper: VueWrapper | undefined
let queryClient: QueryClient

async function mountView() {
  queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  wrapper = mount(MyPinView, { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient }]] } })
  await flushPromises()
}

const text = () => document.body.textContent ?? ''
const pins = () => [...document.querySelectorAll<HTMLInputElement>('input[type="password"][inputmode]')]
const password = () => document.querySelector<HTMLInputElement>('input[name="password"]')!

async function type(input: HTMLInputElement, value: string) {
  input.value = value
  input.dispatchEvent(new Event('input'))
  input.dispatchEvent(new Event('blur'))
  await flushPromises()
}

async function fill(pin = '1357', confirm = pin) {
  await type(password(), 'Senha@2026')
  await type(pins()[0]!, pin)
  await type(pins()[1]!, confirm)
}

async function submit() {
  document.querySelector<HTMLFormElement>('form')!.requestSubmit()
  await flushPromises()
}

beforeEach(() => screen(false))

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

describe('MyPinView', () => {
  it('is a route for cooks only', () => {
    // Operational 07 · case 1 (path from NAV-03): the auth guard sends any other role to "Acesso negado"
    const resolved = createRouter({ history: createMemoryHistory(), routes }).resolve({ name: MY_PIN_ROUTE_NAME })
    expect(resolved.path).toBe('/configuracoes/meu-pin')
    expect(resolved.matched.flatMap((record) => record.meta.roles ?? [])).toEqual(['cook'])
  })

  it('takes only digits from the physical keyboard and shows no pad on desktop', async () => {
    // Operational 07 · case 2
    await mountView()
    expect(document.querySelector('[aria-label="Teclado numérico"]')).toBeNull()
    expect(pins()[0]!.getAttribute('inputmode')).toBe('numeric')

    await type(pins()[0]!, '1a3b')
    expect(pins()[0]!.value).toBe('13')
  })

  it('shows the pad on touch devices and types in the focused field', async () => {
    // Operational 07 · case 3
    screen(true)
    await mountView()
    const pad = document.querySelector('[aria-label="Teclado numérico"]')!
    const key = (label: string) => [...pad.querySelectorAll('button')].find((button) => (button.getAttribute('aria-label') ?? button.textContent?.trim()) === label)!

    for (const digit of ['1', '3', '5', '7']) key(digit).click()
    await flushPromises()
    key('9').click()
    await flushPromises()

    expect(pins()[0]!.value).toBe('1357')
    expect(pins()[1]!.value).toBe('9') // the fourth digit moved the pad to the confirmation
    expect(pins()[0]!.getAttribute('inputmode')).toBe('none')
  })

  it('refuses a different confirmation without calling the API', async () => {
    // Operational 07 · case 4
    const setPin = vi.spyOn(operationalService, 'setMyPin')
    await mountView()
    await fill('1357', '1358')

    await submit()

    expect(setPin).not.toHaveBeenCalled()
    expect(text()).toContain('Os PINs não conferem.')
  })

  it('shows a wrong password in its field and keeps the PINs', async () => {
    // Operational 07 · case 5
    vi.spyOn(operationalService, 'setMyPin').mockRejectedValue(wrongPassword())
    await mountView()
    await fill()

    await submit()

    expect(text()).toContain('Senha incorreta.')
    expect(password().getAttribute('aria-invalid')).toBe('true')
    expect(pins().map((input) => input.value)).toEqual(['1357', '1357'])
  })

  it('clears the fields and confirms on success, the password out of the cache', async () => {
    // Operational 07 · case 6
    const setPin = vi.spyOn(operationalService, 'setMyPin').mockResolvedValue({ unlocked: false })
    await mountView()
    await fill()

    await submit()
    await nextTick()

    expect(setPin).toHaveBeenCalledWith('Senha@2026', '1357')
    expect(text()).toContain('PIN atualizado.')
    expect(text()).not.toContain('bloqueio foi removido')
    expect(password().value).toBe('')
    expect(pins().map((input) => input.value)).toEqual(['', ''])
    expect(JSON.stringify(queryClient.getMutationCache().getAll().map((item) => item.state))).not.toContain('Senha@2026')
  })

  it('says the block was removed only with unlocked', async () => {
    // Operational 07 · case 7
    vi.spyOn(operationalService, 'setMyPin').mockResolvedValue({ unlocked: true })
    await mountView()
    await fill()

    await submit()

    expect(text()).toContain('PIN atualizado, e o bloqueio foi removido.')
  })
})

describe('user menu', () => {
  async function menuItems(accessRole: string): Promise<string[]> {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/login')
    const user = computed(() => ({ name: 'Marcos Silva', email: 'marcos@example.com', role: null, accessRole }))
    wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(AppUserMenu)) },
      { attachTo: document.body, global: { plugins: [router], provide: { [CURRENT_USER as symbol]: user } } },
    )
    const trigger = document.querySelector<HTMLButtonElement>('button[aria-label^="Menu do usuário"]')!
    trigger.focus()
    trigger.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))
    await flushPromises()
    await nextTick()
    return [...document.querySelectorAll('[role="menu"] [role="menuitem"]')].map((item) => item.textContent?.trim() ?? '')
  }

  it('shows "Meu PIN" only to cooks', async () => {
    // Operational 07 §6
    expect(await menuItems('cook')).toContain('Meu PIN')
    wrapper!.unmount()
    document.body.innerHTML = ''
    expect(await menuItems('admin')).not.toContain('Meu PIN')
  })
})
