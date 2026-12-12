import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { authService } from '../service'
import PasswordResetView from './PasswordResetView.vue'

let wrapper: VueWrapper | undefined

const router = createRouter({
  history: createMemoryHistory(),
  routes: [
    { path: '/login', name: 'login', component: { template: '<div />' } },
    { path: '/recuperar-senha', name: 'recover-password', component: { template: '<div />' } },
  ],
})

async function mountView() {
  await router.push('/recuperar-senha')
  wrapper = mount(PasswordResetView, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] },
  })
  await flushPromises()
  return wrapper
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('PasswordResetView', () => {
  it('starts on the e-mail step with its heading', async () => {
    // Auth 21 · case 43
    const view = await mountView()

    expect(view.get('h1').text()).toBe('Recuperar senha')
    expect(view.find('input[name="email"]').exists()).toBe(true)
  })

  it('shows the code step with the e-mail in the text after the request', async () => {
    // Auth 21 · case 45
    vi.spyOn(authService, 'requestPasswordReset').mockResolvedValue({ expires_in: 900 })
    const view = await mountView()

    await view.get('input[name="email"]').setValue('helena@seurestaurante.com')
    await view.get('form').trigger('submit')
    await flushPromises()

    expect(view.get('h1').text()).toBe('Digite o código')
    expect(view.text()).toContain('helena@seurestaurante.com')
    expect(view.text()).toContain('Ele vale por 15 minutos.')
    expect(view.find('input[name="code"]').exists()).toBe(true)
  })

  it('goes back to the login from the e-mail step', async () => {
    // Auth 21 · case 46
    const view = await mountView()

    await view.findAll('button').find((button) => button.text() === 'Voltar ao login')!.trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('login')
  })

  it('walks the three steps and ends at the login with the e-mail and a success notice', async () => {
    vi.spyOn(authService, 'requestPasswordReset').mockResolvedValue({ expires_in: 900 })
    vi.spyOn(authService, 'verifyPasswordReset').mockResolvedValue({ challenge_token: 'step-token', expires_in: 600 })
    const confirm = vi.spyOn(authService, 'confirmPasswordReset').mockResolvedValue({ email: 'helena@seurestaurante.com' })
    const view = await mountView()
    const replace = vi.spyOn(router, 'replace')

    await view.get('input[name="email"]').setValue('helena@seurestaurante.com')
    await view.get('form').trigger('submit')
    await flushPromises()
    await view.get('input[name="code"]').setValue('482913')
    await view.get('form').trigger('submit')
    await flushPromises()
    expect(view.get('h1').text()).toBe('Crie uma nova senha')
    await view.get('input[name="newPassword"]').setValue('Nova@2027x')
    await view.get('input[name="confirmPassword"]').setValue('Nova@2027x')
    await view.get('form').trigger('submit')
    await flushPromises()

    expect(confirm).toHaveBeenCalledWith({ challenge_token: 'step-token', new_password: 'Nova@2027x' })
    expect(router.currentRoute.value.name).toBe('login')
    expect(replace).toHaveBeenCalledWith({
      name: 'login',
      state: { email: 'helena@seurestaurante.com', notice: 'Senha redefinida. Entre com a nova senha.', noticeTone: 'success' },
    })
  })

  it('keeps the step token out of storage, the URL and the history state', async () => {
    vi.spyOn(authService, 'requestPasswordReset').mockResolvedValue({ expires_in: 900 })
    vi.spyOn(authService, 'verifyPasswordReset').mockResolvedValue({ challenge_token: 'step-token-secret', expires_in: 600 })
    const view = await mountView()

    await view.get('input[name="email"]').setValue('helena@seurestaurante.com')
    await view.get('form').trigger('submit')
    await flushPromises()
    await view.get('input[name="code"]').setValue('482913')
    await view.get('form').trigger('submit')
    await flushPromises()

    expect(view.get('h1').text()).toBe('Crie uma nova senha')
    expect(JSON.stringify({ ...localStorage })).not.toContain('step-token-secret')
    expect(JSON.stringify({ ...sessionStorage })).not.toContain('step-token-secret')
    expect(router.currentRoute.value.fullPath).not.toContain('step-token-secret')
    expect(JSON.stringify(history.state)).not.toContain('step-token-secret')
  })
})
