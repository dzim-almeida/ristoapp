import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed, h, nextTick } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { routes, tabTitle } from '@/router'
import { BaseTooltipProvider } from '@/shared/components'
import AppUserMenu from '@/shared/layout/MainLayout/AppUserMenu.vue'
import { CURRENT_USER } from '@/shared/layout/MainLayout/useCurrentUser'

import { ACCOUNT_PASSWORD_ROUTE_NAME } from '../constants'
import { authService } from '../service'
import { useAuthStore } from '../store'
import OwnPasswordView from './OwnPasswordView.vue'

let wrapper: VueWrapper | undefined

const text = () => document.body.textContent ?? ''
const field = (name: string) => document.querySelector<HTMLInputElement>(`input[name="${name}"]`)!

async function type(input: HTMLInputElement, value: string) {
  input.value = value
  input.dispatchEvent(new Event('input'))
  input.dispatchEvent(new Event('blur'))
  await flushPromises()
}

beforeEach(() => setActivePinia(createPinia()))

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('OwnPasswordView', () => {
  it('is the route /minha-conta/senha, for any role', () => {
    // Auth 20 · case 24
    const resolved = createRouter({ history: createMemoryHistory(), routes }).resolve({ name: ACCOUNT_PASSWORD_ROUTE_NAME })

    expect(resolved.path).toBe('/minha-conta/senha')
    expect(resolved.matched.flatMap((record) => record.meta.roles ?? [])).toEqual([])
  })

  it('sends /minha-conta to the password page', async () => {
    // Auth 20 · case 25
    const router = createRouter({ history: createMemoryHistory(), routes })

    const resolved = router.resolve('/minha-conta')
    const parent = resolved.matched.find((record) => record.path === '/minha-conta')

    expect(parent?.redirect).toEqual({ name: ACCOUNT_PASSWORD_ROUTE_NAME })
  })

  it('has the tab title "Alterar senha · RistoApp"', () => {
    // Auth 20 · case 28
    const resolved = createRouter({ history: createMemoryHistory(), routes }).resolve({ name: ACCOUNT_PASSWORD_ROUTE_NAME })

    expect(tabTitle(resolved.meta.title)).toBe('Alterar senha · RistoApp')
  })

  it('confirms a saved password and clears the form', async () => {
    // Auth 20 · case 27
    useAuthStore().setSession({
      next_step: 'session',
      access_token: 'access-1',
      token_type: 'bearer',
      user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Helena Martins', email: 'helena@seurestaurante.com' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin' },
    })
    const change = vi.spyOn(authService, 'changeOwnPassword').mockResolvedValue(undefined)
    wrapper = mount(OwnPasswordView, {
      attachTo: document.body,
      global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] },
    })
    await flushPromises()
    expect(document.querySelector<HTMLInputElement>('input[autocomplete="username"]')!.value).toBe('helena@seurestaurante.com')

    await type(field('currentPassword'), 'Senha@2026')
    await type(field('newPassword'), 'Nova@2027x')
    await type(field('confirmPassword'), 'Nova@2027x')
    document.querySelector<HTMLFormElement>('form')!.requestSubmit()
    await flushPromises()
    await nextTick()

    expect(change).toHaveBeenCalledWith({ current_password: 'Senha@2026', new_password: 'Nova@2027x' })
    expect(text()).toContain('Senha alterada. As sessões em outros aparelhos foram encerradas.')
    expect(field('currentPassword').value).toBe('')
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

  it('offers "Alterar senha" to every role and "Meu PIN" only to cooks, after it', async () => {
    // Auth 20 · case 26
    for (const role of ['admin', 'stockist', 'cook']) {
      const items = await menuItems(role)
      expect(items).toContain('Alterar senha')
      if (role === 'cook') {
        expect(items).toContain('Meu PIN')
        expect(items.indexOf('Alterar senha')).toBeLessThan(items.indexOf('Meu PIN'))
      } else {
        expect(items).not.toContain('Meu PIN')
      }
      wrapper!.unmount()
      document.body.innerHTML = ''
    }
  })
})
