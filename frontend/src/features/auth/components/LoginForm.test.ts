import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { LoginFeedback } from '../composables/useLogin'
import type { LoginFormValues } from '../schemas/login.schema'
import LoginForm from './LoginForm.vue'

const router = createRouter({
  history: createMemoryHistory(),
  routes: ['login', 'register', 'painel', 'recover-password'].map((name) => ({
    path: `/${name}`,
    name,
    component: { template: '<div />' },
  })),
})

type Submit = (values: LoginFormValues) => Promise<LoginFeedback | null>

const mounted: { unmount: () => void }[] = []

afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount())
  history.replaceState(null, '')
  vi.unstubAllEnvs()
})

function mountForm(submit: Submit = vi.fn().mockResolvedValue(null), isPending = false) {
  // Attached to the document so focus can be asserted
  const wrapper = mount(LoginForm, {
    props: { submit, isPending },
    attachTo: document.body,
    global: { plugins: [router] },
  })
  mounted.push(wrapper)
  return wrapper
}

const emailInput = (wrapper: ReturnType<typeof mountForm>) => wrapper.get('input[name="email"]')
const passwordInput = (wrapper: ReturnType<typeof mountForm>) => wrapper.get('input[name="password"]')

async function fill(wrapper: ReturnType<typeof mountForm>, email: string, password: string) {
  await emailInput(wrapper).setValue(email)
  await passwordInput(wrapper).setValue(password)
}

async function submitForm(wrapper: ReturnType<typeof mountForm>) {
  await wrapper.get('form').trigger('submit')
  await flushPromises()
}

const errorTexts = (wrapper: ReturnType<typeof mountForm>) =>
  wrapper.findAll('[data-part="error"]').map((error) => error.text())

describe('LoginForm', () => {
  it('shows no error while the e-mail is typed for the first time, only after leaving it', async () => {
    const wrapper = mountForm()

    await emailInput(wrapper).setValue('carlos')
    await flushPromises()
    expect(errorTexts(wrapper)).toEqual([])

    await emailInput(wrapper).trigger('blur')
    await flushPromises()
    expect(errorTexts(wrapper)).toEqual(['Informe um e-mail válido.'])

    // Once shown, it follows the typing and disappears as soon as the value is fixed
    await emailInput(wrapper).setValue('carlos@restaurante.com')
    await flushPromises()
    expect(errorTexts(wrapper)).toEqual([])
  })

  it('submits with Enter right after typing the password (no blur on it)', async () => {
    // Real typing: leaving the e-mail validates the whole form while the password is empty
    const submit = vi.fn<Submit>().mockResolvedValue(null)
    const wrapper = mountForm(submit)
    await emailInput(wrapper).setValue('carlos@restaurante.com')
    await emailInput(wrapper).trigger('blur')
    await flushPromises()

    await passwordInput(wrapper).setValue('uma-senha')
    expect(errorTexts(wrapper)).toEqual([])
    await submitForm(wrapper)

    expect(submit).toHaveBeenCalledOnce()
  })

  it('shows the errors, does not submit and focuses the first field when empty', async () => {
    // case 25
    const submit = vi.fn()
    const wrapper = mountForm(submit)

    await submitForm(wrapper)

    expect(errorTexts(wrapper)).toEqual(['Informe seu e-mail.', 'Informe sua senha.'])
    expect(submit).not.toHaveBeenCalled()
    expect(document.activeElement).toBe(emailInput(wrapper).element)
  })

  it('validates the e-mail when leaving the field', async () => {
    // case 26
    const wrapper = mountForm()

    await emailInput(wrapper).setValue('carlos')
    await emailInput(wrapper).trigger('blur')
    await flushPromises()

    expect(errorTexts(wrapper)).toEqual(['Informe um e-mail válido.'])
  })

  it('opens without errors', () => {
    // case 27
    const wrapper = mountForm()

    expect(errorTexts(wrapper)).toEqual([])
    expect(wrapper.find('[role="alert"]').exists()).toBe(false)
  })

  it('shows the API alert, clears the password and focuses it', async () => {
    // case 28
    const submit = vi.fn<Submit>().mockResolvedValue({
      alert: 'E-mail ou senha incorretos.',
      fields: {},
      focus: 'password',
      clearPassword: true,
    })
    const wrapper = mountForm(submit)
    await fill(wrapper, 'c@ristoapp.com', 'senha-errada')

    await submitForm(wrapper)

    expect(wrapper.get('[role="alert"]').text()).toContain('E-mail ou senha incorretos.')
    expect((passwordInput(wrapper).element as HTMLInputElement).value).toBe('')
    expect((emailInput(wrapper).element as HTMLInputElement).value).toBe('c@ristoapp.com')
    expect(document.activeElement).toBe(passwordInput(wrapper).element)
  })

  it('shows a server field error until the field is edited', async () => {
    // case 29
    const submit = vi.fn<Submit>().mockResolvedValue({
      alert: null,
      fields: { email: 'E-mail recusado pelo servidor.' },
      focus: 'email',
      clearPassword: false,
    })
    const wrapper = mountForm(submit)
    await fill(wrapper, 'c@ristoapp.com', 'senha')
    await submitForm(wrapper)

    expect(errorTexts(wrapper)).toEqual(['E-mail recusado pelo servidor.'])

    await emailInput(wrapper).setValue('d@ristoapp.com')

    expect(errorTexts(wrapper)).toEqual([])
  })

  it('submits the remember me choice', async () => {
    // case 30
    const submit = vi.fn<Submit>().mockResolvedValue(null)
    const wrapper = mountForm(submit)
    await fill(wrapper, 'c@ristoapp.com', 'senha')
    await wrapper.get('input[type="checkbox"]').setValue(true)

    await submitForm(wrapper)

    expect(submit).toHaveBeenCalledWith({
      email: 'c@ristoapp.com',
      password: 'senha',
      rememberMe: true,
    })
  })

  it('shows the button loading while pending', () => {
    // case 31
    const wrapper = mountForm(vi.fn(), true)

    const button = wrapper.get('button[type="submit"]')
    expect(button.attributes('aria-busy')).toBe('true')
    expect(button.find('[role="status"]').exists()).toBe(true)
  })

  it('hides the password again on submit', async () => {
    // case 32
    const wrapper = mountForm()
    await fill(wrapper, 'c@ristoapp.com', 'senha')
    await wrapper.get('button[aria-controls]').trigger('click')
    expect(passwordInput(wrapper).attributes('type')).toBe('text')

    await submitForm(wrapper)

    expect(passwordInput(wrapper).attributes('type')).toBe('password')
  })

  it('always links "Esqueci minha senha" to the recovery route', () => {
    // Auth 21 · case 40 (replaces case 33 of Spec 10: no environment variable is involved)
    const wrapper = mountForm()

    expect(wrapper.get('a[href="/recover-password"]').text()).toBe('Esqueci minha senha')
  })

  it('sets the attributes password managers and mobile keyboards rely on', () => {
    // case 34
    const wrapper = mountForm()

    expect(wrapper.get('form').attributes()).toHaveProperty('novalidate')
    expect(emailInput(wrapper).attributes()).toMatchObject({
      type: 'email',
      inputmode: 'email',
      autocomplete: 'username',
      autocapitalize: 'none',
      spellcheck: 'false',
    })
    expect(passwordInput(wrapper).attributes('autocomplete')).toBe('current-password')
  })

  it('links to the registration route', () => {
    const wrapper = mountForm()

    expect(wrapper.get('a[href="/register"]').text()).toBe('Cadastre seu restaurante')
  })

  it('prefills the e-mail from the history state and focuses the password (Spec 12 §9.2)', async () => {
    history.replaceState({ email: 'carlos@restaurante.com' }, '')

    const wrapper = mountForm()
    await flushPromises()

    expect((emailInput(wrapper).element as HTMLInputElement).value).toBe('carlos@restaurante.com')
    expect(document.activeElement).toBe(passwordInput(wrapper).element)
  })
})

describe('LoginForm — notice from the password step (Spec 15 §7.3)', () => {
  it('shows the notice once and removes it from the history state', async () => {
    // case 46
    history.replaceState({ ...history.state, email: 'f@ristoapp.com.br', notice: 'Sua etapa de acesso expirou. Entre novamente.' }, '')

    const wrapper = mountForm()
    await flushPromises()

    const alert = wrapper.get('[data-part="notice"]')
    expect(alert.text()).toContain('Sua etapa de acesso expirou. Entre novamente.')
    expect(history.state.notice).toBeUndefined()
    expect(history.state.email).toBe('f@ristoapp.com.br')
    expect((wrapper.get('input[name="email"]').element as HTMLInputElement).value).toBe('f@ristoapp.com.br')
  })
})

describe('LoginForm — notice tone (Auth 21 §6.6)', () => {
  it('shows a success notice after the password reset and removes it from the history state', async () => {
    // Auth 21 · case 41
    history.replaceState(
      { ...history.state, email: 'helena@seurestaurante.com', notice: 'Senha redefinida. Entre com a nova senha.', noticeTone: 'success' },
      '',
    )

    const wrapper = mountForm()
    await flushPromises()

    const alert = wrapper.get('[data-part="notice"]')
    expect(alert.text()).toContain('Senha redefinida. Entre com a nova senha.')
    expect(alert.classes().join(' ')).toMatch(/success/)
    expect(alert.find('[data-icon="clock"], .lucide-clock').exists()).toBe(false)
    expect(history.state.notice).toBeUndefined()
    expect(history.state.noticeTone).toBeUndefined()
    expect(history.state.email).toBe('helena@seurestaurante.com')
  })

  it('keeps the neutral tone with the clock when only the notice comes', async () => {
    // Auth 21 · case 42 (case 46 of Spec 15 keeps passing without edits)
    history.replaceState({ ...history.state, notice: 'Sua etapa de acesso expirou. Entre novamente.' }, '')

    const wrapper = mountForm()
    await flushPromises()

    const alert = wrapper.get('[data-part="notice"]')
    expect(alert.classes().join(' ')).not.toMatch(/success/)
    expect(alert.find('svg').exists()).toBe(true)
  })
})
