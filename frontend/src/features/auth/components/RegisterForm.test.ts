import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Component } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { RegisterFeedback } from '../composables/useRegister'
import type { RegisterFormValues } from '../schemas/register.schema'
import RegisterForm from './RegisterForm.vue'

type Submit = (values: RegisterFormValues) => Promise<RegisterFeedback | null>

function makeRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: ['login', 'register', 'painel'].map((name) => ({
      path: `/${name}`,
      name,
      component: { template: '<div />' },
    })),
  })
}

const mounted: { unmount: () => void }[] = []

afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount())
  vi.unstubAllEnvs()
  vi.resetModules()
})

function mountForm(
  submit: Submit = vi.fn().mockResolvedValue(null),
  component: Component = RegisterForm,
  router = makeRouter(),
) {
  const wrapper = mount(component, {
    props: { submit, isPending: false },
    attachTo: document.body,
    global: { plugins: [router] },
  })
  mounted.push(wrapper)
  return wrapper
}

type Wrapper = ReturnType<typeof mountForm>
const input = (wrapper: Wrapper, name: string) => wrapper.get(`input[name="${name}"]`)
const valueOf = (wrapper: Wrapper, name: string) => (input(wrapper, name).element as HTMLInputElement).value
const errorTexts = (wrapper: Wrapper) => wrapper.findAll('[data-part="error"]').map((e) => e.text())

async function fillValid(wrapper: Wrapper) {
  await input(wrapper, 'name').setValue('Carlos André Silveira')
  await input(wrapper, 'email').setValue('helena@seurestaurante.com')
  await input(wrapper, 'phone').setValue('11987654321')
  await input(wrapper, 'password').setValue('uma-senha-longa')
  await input(wrapper, 'tradeName').setValue('Bistrô & Trattoria Bella')
  await input(wrapper, 'cnpj').setValue('12ABC34501DE35')
  await wrapper.get('input[type="checkbox"]').setValue(true)
}

async function submitForm(wrapper: Wrapper) {
  await wrapper.get('form').trigger('submit')
  await flushPromises()
}

describe('RegisterForm', () => {
  it('shows fictitious examples, with no real person in them', () => {
    const wrapper = mountForm()

    expect(input(wrapper, 'name').attributes('placeholder')).toBe('Ex: Helena Martins')
    expect(input(wrapper, 'email').attributes('placeholder')).toBe('helena@seurestaurante.com')
  })

  it('shows every required error, focuses the name and does not submit', async () => {
    // case 37
    const submit = vi.fn()
    const wrapper = mountForm(submit)

    await submitForm(wrapper)

    expect(errorTexts(wrapper)).toEqual([
      'Informe seu nome completo.',
      'Informe seu e-mail.',
      'Informe o telefone do responsável.',
      'A senha precisa ter pelo menos 8 caracteres.',
      'Informe o nome fantasia do restaurante.',
      'Informe o CNPJ.',
      'Para continuar, aceite os Termos de uso e a Política de privacidade.',
    ])
    expect(submit).not.toHaveBeenCalled()
    expect(document.activeElement).toBe(input(wrapper, 'name').element)
  })

  it('masks an alphanumeric CNPJ in uppercase', async () => {
    // case 38
    const wrapper = mountForm()

    await input(wrapper, 'cnpj').setValue('12abc34501de35')

    expect(valueOf(wrapper, 'cnpj')).toBe('12.ABC.345/01DE-35')
  })

  it('ignores letters in the CNPJ check digits', async () => {
    // case 39
    const wrapper = mountForm()

    await input(wrapper, 'cnpj').setValue('12ABC34501DEAB')

    expect(valueOf(wrapper, 'cnpj')).toBe('12.ABC.345/01DE-')
  })

  it('shows "CNPJ inválido." when leaving the field with a wrong check digit', async () => {
    const wrapper = mountForm()

    await input(wrapper, 'cnpj').setValue('11222333000182')
    await input(wrapper, 'cnpj').trigger('blur')
    await flushPromises()

    expect(errorTexts(wrapper)).toEqual(['CNPJ inválido.'])
  })

  it.each([
    ['case 40: mobile', '11987654321', '(11) 98765-4321'],
    ['case 41: landline', '8534125678', '(85) 3412-5678'],
  ])('masks the phone (%s)', async (_name, typed, shown) => {
    const wrapper = mountForm()

    await input(wrapper, 'phone').setValue(typed)

    expect(valueOf(wrapper, 'phone')).toBe(shown)
  })

  it('submits the form values', async () => {
    const submit = vi.fn<Submit>().mockResolvedValue(null)
    const wrapper = mountForm(submit)
    await fillValid(wrapper)

    await submitForm(wrapper)

    expect(submit).toHaveBeenCalledWith({
      name: 'Carlos André Silveira',
      email: 'helena@seurestaurante.com',
      phone: '(11) 98765-4321',
      password: 'uma-senha-longa',
      tradeName: 'Bistrô & Trattoria Bella',
      cnpj: '12.ABC.345/01DE-35',
      acceptTerms: true,
    })
  })

  it('submits after real filling: each field blurred, terms checked last', async () => {
    // Leaving each field validates the whole form while the terms are still unchecked
    const submit = vi.fn<Submit>().mockResolvedValue(null)
    const wrapper = mountForm(submit)
    for (const [name, value] of [
      ['name', 'Carlos André Silveira'],
      ['email', 'helena@seurestaurante.com'],
      ['phone', '11987654321'],
      ['password', 'uma-senha-longa'],
      ['tradeName', 'Bistrô & Trattoria Bella'],
      ['cnpj', '12ABC34501DE35'],
    ] as const) {
      await input(wrapper, name).setValue(value)
      await input(wrapper, name).trigger('blur')
      await flushPromises()
    }

    await wrapper.get('input[type="checkbox"]').setValue(true)
    expect(errorTexts(wrapper)).toEqual([])
    await submitForm(wrapper)

    expect(submit).toHaveBeenCalledOnce()
  })

  it('submits with Enter right after typing the CNPJ (no blur on it)', async () => {
    const submit = vi.fn<Submit>().mockResolvedValue(null)
    const wrapper = mountForm(submit)
    await wrapper.get('input[type="checkbox"]').setValue(true)
    for (const [name, value] of [
      ['name', 'Carlos André Silveira'],
      ['email', 'helena@seurestaurante.com'],
      ['phone', '11987654321'],
      ['password', 'uma-senha-longa'],
      ['tradeName', 'Bistrô & Trattoria Bella'],
    ] as const) {
      await input(wrapper, name).setValue(value)
      await input(wrapper, name).trigger('blur')
      await flushPromises()
    }

    await input(wrapper, 'cnpj').setValue('12ABC34501DE35')
    await submitForm(wrapper)

    expect(submit).toHaveBeenCalledOnce()
  })

  it('offers "Fazer login" with the e-mail in the history state on a duplicated e-mail', async () => {
    // case 44
    const submit = vi.fn<Submit>().mockResolvedValue({
      alert: null,
      fields: { email: 'Este e-mail já está cadastrado.' },
      focus: 'email',
      code: 'EMAIL_ALREADY_REGISTERED',
    })
    const router = makeRouter()
    const push = vi.spyOn(router, 'push')
    const wrapper = mountForm(submit, RegisterForm, router)
    await fillValid(wrapper)
    await submitForm(wrapper)

    expect(errorTexts(wrapper)).toContain('Este e-mail já está cadastrado.')
    expect(document.activeElement).toBe(input(wrapper, 'email').element)
    expect(valueOf(wrapper, 'password')).toBe('uma-senha-longa') // kept

    const login = wrapper.get('[data-part="login-shortcut"] a')
    expect(login.attributes('href')).toBe('/login')
    await login.trigger('click')

    expect(push).toHaveBeenCalledWith({ name: 'login', state: { email: 'helena@seurestaurante.com' } })
  })

  it('opens the terms in a new tab when configured', async () => {
    // case 45
    vi.stubEnv('VITE_TERMS_URL', 'https://termos.exemplo.com')
    vi.stubEnv('VITE_PRIVACY_URL', 'https://privacidade.exemplo.com')
    vi.resetModules()
    const { default: FormWithTerms } = await import('./RegisterForm.vue')

    const wrapper = mountForm(vi.fn(), FormWithTerms)

    const links = wrapper.findAll('a[target="_blank"]')
    expect(links.map((link) => link.attributes('href'))).toEqual([
      'https://termos.exemplo.com',
      'https://privacidade.exemplo.com',
    ])
    expect(links.every((link) => link.attributes('rel') === 'noopener noreferrer')).toBe(true)
  })

  it('sets the autocomplete tokens browsers and password managers rely on', () => {
    // case 46
    const wrapper = mountForm()

    expect(input(wrapper, 'name').attributes('autocomplete')).toBe('name')
    expect(input(wrapper, 'email').attributes('autocomplete')).toBe('email')
    expect(input(wrapper, 'phone').attributes('autocomplete')).toBe('tel-national')
    expect(input(wrapper, 'password').attributes('autocomplete')).toBe('new-password')
    expect(input(wrapper, 'tradeName').attributes('autocomplete')).toBe('organization')
    expect(input(wrapper, 'cnpj').attributes()).toMatchObject({
      inputmode: 'text',
      autocapitalize: 'characters',
      spellcheck: 'false',
    })
  })

  it('shows the strength meter with the password', async () => {
    const wrapper = mountForm()

    await input(wrapper, 'password').setValue('Mesaazul42')

    expect(wrapper.get('[aria-live="polite"]').text()).toBe('Força da senha: Forte')
  })
})

describe('RegisterForm — terms label shared with the password screen (Spec 15)', () => {
  it('keeps the same terms text after the extraction', () => {
    // case 47
    const wrapper = mountForm()

    const label = wrapper.get('input[type="checkbox"]').element.closest('label')!.cloneNode(true) as HTMLElement
    // "(abre em nova aba)" is screen reader text of the links, when the URLs are configured
    label.querySelectorAll('.sr-only').forEach((node) => node.remove())
    expect(label.textContent!.replace(/\s+/g, ' ').trim()).toBe(
      'Eu aceito expressamente os Termos de uso e a Política de privacidade do RistoApp.',
    )
  })
})
