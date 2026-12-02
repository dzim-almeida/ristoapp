import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Component } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { RegisterFeedback } from '../composables/useRegister'
import type { RegisterFormValues } from '../schemas/register.schema'
import { authService } from '../service'
import type { CnpjLookupResult, CompanyAddress } from '../types'
import RegisterForm from './RegisterForm.vue'

type Submit = (values: RegisterFormValues, address: CompanyAddress | null) => Promise<RegisterFeedback | null>

const ADDRESS: CompanyAddress = {
  zip_code: '63500000',
  street: 'Rua Floriano Peixoto',
  number: '120',
  complement: null,
  district: 'Centro',
  city: 'Iguatu',
  state: 'CE',
}

const FOUND: CnpjLookupResult = {
  status: 'found',
  corporate_name: 'La Piazza Restaurante Ltda.',
  trade_name: 'La Piazza',
  address: ADDRESS,
}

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

beforeEach(() => {
  // No test reaches the API: the lookup answers "not supported" unless the test says otherwise
  vi.spyOn(authService, 'lookupCnpj').mockResolvedValue({ status: 'not_supported', corporate_name: null, trade_name: null, address: null })
})

afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount())
  vi.unstubAllEnvs()
  vi.resetModules()
  vi.restoreAllMocks()
  vi.useRealTimers()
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
  await input(wrapper, 'cnpj').setValue('12ABC34501DE35')
  await input(wrapper, 'corporateName').setValue('Bistrô e Trattoria Bella Ltda.')
  await input(wrapper, 'tradeName').setValue('Bistrô & Trattoria Bella')
  await wrapper.get('input[type="checkbox"]').setValue(true)
}

/** Types a CNPJ and lets the lookup wait pass and answer. */
async function typeCnpj(wrapper: Wrapper, cnpj: string) {
  await input(wrapper, 'cnpj').setValue(cnpj)
  await vi.advanceTimersByTimeAsync(400)
  await flushPromises()
}

const alertText = (wrapper: Wrapper) => wrapper.find('[data-part="cnpj-lookup"]').text()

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
      'Informe o CNPJ.',
      'Informe a razão social.',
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

    expect(submit).toHaveBeenCalledWith(
      {
        name: 'Carlos André Silveira',
        email: 'helena@seurestaurante.com',
        phone: '(11) 98765-4321',
        password: 'uma-senha-longa',
        cnpj: '12.ABC.345/01DE-35',
        corporateName: 'Bistrô e Trattoria Bella Ltda.',
        tradeName: 'Bistrô & Trattoria Bella',
        acceptTerms: true,
      },
      null,
    )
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
      ['cnpj', '12ABC34501DE35'],
      ['corporateName', 'Bistrô e Trattoria Bella Ltda.'],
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

  it('submits with Enter right after typing the last field (no blur on it)', async () => {
    const submit = vi.fn<Submit>().mockResolvedValue(null)
    const wrapper = mountForm(submit)
    await wrapper.get('input[type="checkbox"]').setValue(true)
    for (const [name, value] of [
      ['name', 'Carlos André Silveira'],
      ['email', 'helena@seurestaurante.com'],
      ['phone', '11987654321'],
      ['password', 'uma-senha-longa'],
      ['cnpj', '12ABC34501DE35'],
    ] as const) {
      await input(wrapper, name).setValue(value)
      await input(wrapper, name).trigger('blur')
      await flushPromises()
    }

    await input(wrapper, 'corporateName').setValue('Bistrô e Trattoria Bella Ltda.')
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
      dropAddress: false,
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
    expect(input(wrapper, 'corporateName').attributes('autocomplete')).toBe('organization')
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

  describe('CNPJ lookup (Auth 22)', () => {
    beforeEach(() => {
      vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    })

    it('fills the names, shows the green notice and the address found', async () => {
      // Auth 22 case 6
      vi.spyOn(authService, 'lookupCnpj').mockResolvedValue(FOUND)
      const wrapper = mountForm()

      await typeCnpj(wrapper, '11222333000181')

      expect(valueOf(wrapper, 'corporateName')).toBe('La Piazza Restaurante Ltda.')
      expect(valueOf(wrapper, 'tradeName')).toBe('La Piazza')
      expect(alertText(wrapper)).toBe('Encontramos os dados deste CNPJ na Receita Federal. Confira e ajuste se precisar.')
      expect(wrapper.get('[data-part="company-help"]').text()).toBe(
        'Endereço encontrado: Rua Floriano Peixoto, 120 · Centro · Iguatu/CE. Você pode revisar depois em Configurações › Dados da Empresa.',
      )
    })

    it('sends the address found with the sign-up', async () => {
      // Auth 22 §6.4
      vi.spyOn(authService, 'lookupCnpj').mockResolvedValue(FOUND)
      const submit = vi.fn<Submit>().mockResolvedValue(null)
      const wrapper = mountForm(submit)
      await fillValid(wrapper)

      await typeCnpj(wrapper, '11222333000181')
      await submitForm(wrapper)

      expect(submit.mock.calls[0]![1]).toEqual(ADDRESS)
    })

    it('keeps the corporate name the user typed', async () => {
      // Auth 22 case 7
      vi.spyOn(authService, 'lookupCnpj').mockResolvedValue(FOUND)
      const wrapper = mountForm()
      await input(wrapper, 'corporateName').setValue('Minha Razão Ltda.')

      await typeCnpj(wrapper, '11222333000181')

      expect(valueOf(wrapper, 'corporateName')).toBe('Minha Razão Ltda.')
      expect(valueOf(wrapper, 'tradeName')).toBe('La Piazza')
    })

    it('shows the yellow notice when the lookup is unavailable and still submits', async () => {
      // Auth 22 case 8
      vi.spyOn(authService, 'lookupCnpj').mockResolvedValue({ status: 'unavailable', corporate_name: null, trade_name: null, address: null })
      const submit = vi.fn<Submit>().mockResolvedValue(null)
      const wrapper = mountForm(submit)

      await typeCnpj(wrapper, '11222333000181')

      expect(alertText(wrapper)).toBe('Não conseguimos consultar o CNPJ agora. Preencha os dados abaixo; isso não impede o cadastro.')
      expect(valueOf(wrapper, 'corporateName')).toBe('')
      expect(input(wrapper, 'corporateName').attributes('disabled')).toBeUndefined()
      expect(wrapper.get('[data-part="company-help"]').text()).toBe(
        'Sem nome fantasia, exibimos a razão social. O endereço pode ser informado depois em Configurações › Dados da Empresa.',
      )
      await fillValid(wrapper)
      await submitForm(wrapper)
      expect(submit).toHaveBeenCalledOnce()
    })

    it('shows the neutral notice when the CNPJ is not found', async () => {
      // Auth 22 case 9
      vi.spyOn(authService, 'lookupCnpj').mockResolvedValue({ status: 'not_found', corporate_name: null, trade_name: null, address: null })
      const wrapper = mountForm()

      await typeCnpj(wrapper, '11222333000181')

      expect(alertText(wrapper)).toBe('Não encontramos este CNPJ na Receita Federal. Confira o número ou preencha os dados abaixo.')
    })

    it('shows no notice for an alphanumeric CNPJ', async () => {
      // Auth 22 §7: not_supported
      const wrapper = mountForm()

      await typeCnpj(wrapper, '12ABC34501DE35')

      expect(wrapper.find('[data-part="cnpj-lookup"]').exists()).toBe(false)
    })

    it('says it is looking the CNPJ up while the answer does not arrive', async () => {
      // Auth 22 §7: loading, the fields stay editable
      vi.spyOn(authService, 'lookupCnpj').mockReturnValue(new Promise(() => {}))
      const wrapper = mountForm()

      await typeCnpj(wrapper, '11222333000181')

      const status = wrapper.get('[data-part="cnpj-loading"]')
      expect(status.text()).toBe('Buscando os dados do CNPJ…')
      expect(status.attributes('aria-live')).toBe('polite')
    })

    it('clears the notice and the address when the CNPJ changes', async () => {
      // Auth 22 case 10
      vi.spyOn(authService, 'lookupCnpj').mockResolvedValue(FOUND)
      const submit = vi.fn<Submit>().mockResolvedValue(null)
      const wrapper = mountForm(submit)
      await typeCnpj(wrapper, '11222333000181')

      await input(wrapper, 'cnpj').setValue('1122233300018')
      await flushPromises()

      expect(wrapper.find('[data-part="cnpj-lookup"]').exists()).toBe(false)
      expect(wrapper.get('[data-part="company-help"]').text()).toContain('Sem nome fantasia')
    })

    it('sends again without the address after the API refused it', async () => {
      // Auth 22 §7: 422 on address.*
      vi.spyOn(authService, 'lookupCnpj').mockResolvedValue(FOUND)
      const submit = vi.fn<Submit>().mockResolvedValueOnce({
        alert: 'Não foi possível usar o endereço encontrado. Você pode informá-lo depois em Configurações.',
        fields: {},
        focus: null,
        code: 'VALIDATION_ERROR',
        dropAddress: true,
      })
      const wrapper = mountForm(submit)
      await fillValid(wrapper)
      await typeCnpj(wrapper, '11222333000181')

      await submitForm(wrapper)
      expect(wrapper.text()).toContain('Não foi possível usar o endereço encontrado.')
      await submitForm(wrapper)

      expect(submit.mock.calls[0]![1]).toEqual(ADDRESS)
      expect(submit.mock.calls[1]![1]).toBeNull()
    })
  })
})
