import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { OwnPasswordFeedback } from '../composables/useOwnPasswordChange'
import type { OwnPasswordFormValues } from '../schemas/own-password.schema'
import OwnPasswordForm from './OwnPasswordForm.vue'

type Submit = (values: OwnPasswordFormValues) => Promise<OwnPasswordFeedback | null>

const mounted: { unmount: () => void }[] = []

afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount())
})

function mountForm(props: Partial<{ submit: Submit; isPending: boolean }> = {}) {
  const wrapper = mount(OwnPasswordForm, {
    props: {
      email: 'helena@seurestaurante.com',
      isPending: false,
      submit: vi.fn().mockResolvedValue(null),
      ...props,
    },
    attachTo: document.body,
  })
  mounted.push(wrapper)
  return wrapper
}

type Wrapper = ReturnType<typeof mountForm>
const input = (wrapper: Wrapper, name: string) => wrapper.get<HTMLInputElement>(`input[name="${name}"]`)

/** Real filling: every field blurred (docs/_shared/learn, TanStack Form onBlur trap). */
async function fill(wrapper: Wrapper, current = 'Senha@2026', next = 'Nova@2027x', confirm = next) {
  for (const [name, value] of [
    ['currentPassword', current],
    ['newPassword', next],
    ['confirmPassword', confirm],
  ] as const) {
    await input(wrapper, name).setValue(value)
    await input(wrapper, name).trigger('blur')
  }
}

const sendForm = async (wrapper: Wrapper) => {
  await wrapper.get('form').trigger('submit')
  await flushPromises()
}

describe('OwnPasswordForm', () => {
  it('has a hidden username field, one current-password field, two new-password fields and a strength meter', () => {
    // Auth 20 · case 17
    const wrapper = mountForm()

    const username = wrapper.get<HTMLInputElement>('input[autocomplete="username"]')
    expect(username.element.value).toBe('helena@seurestaurante.com')
    expect(username.attributes('aria-hidden')).toBe('true')
    expect(wrapper.findAll('input[autocomplete="current-password"]')).toHaveLength(1)
    expect(wrapper.findAll('input[autocomplete="new-password"]')).toHaveLength(2)
    expect(wrapper.text()).toContain('Mínimo de 8 caracteres')
    expect(wrapper.find('[data-part="bars"]').exists()).toBe(true)
  })

  it('does not submit an empty form and focuses the current password', async () => {
    // Auth 20 · case 18
    const submit = vi.fn().mockResolvedValue(null)
    const wrapper = mountForm({ submit })

    await sendForm(wrapper)

    expect(submit).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('Informe sua senha atual.')
    expect(document.activeElement).toBe(input(wrapper, 'currentPassword').element)
  })

  it('clears the three fields and shows no error after a successful submit', async () => {
    // Auth 20 · case 19
    const submit = vi.fn().mockResolvedValue(null)
    const wrapper = mountForm({ submit })
    await fill(wrapper)

    await sendForm(wrapper)

    expect(submit).toHaveBeenCalledWith({ currentPassword: 'Senha@2026', newPassword: 'Nova@2027x', confirmPassword: 'Nova@2027x' })
    for (const name of ['currentPassword', 'newPassword', 'confirmPassword']) expect(input(wrapper, name).element.value).toBe('')
    expect(wrapper.text()).not.toContain('Informe sua senha atual.')
    expect(wrapper.text()).not.toContain('Repita a nova senha.')
  })

  it('shows the server error under the current password, erases only it and focuses it', async () => {
    // Auth 20 · case 20
    const submit = vi.fn().mockResolvedValue({
      alert: null,
      fields: { currentPassword: 'Senha atual incorreta.' },
      focus: 'currentPassword',
      clear: ['currentPassword'],
    } satisfies OwnPasswordFeedback)
    const wrapper = mountForm({ submit })
    await fill(wrapper)

    await sendForm(wrapper)

    expect(wrapper.text()).toContain('Senha atual incorreta.')
    expect(input(wrapper, 'currentPassword').element.value).toBe('')
    expect(input(wrapper, 'newPassword').element.value).toBe('Nova@2027x')
    expect(input(wrapper, 'confirmPassword').element.value).toBe('Nova@2027x')
    expect(document.activeElement).toBe(input(wrapper, 'currentPassword').element)
  })

  it('drops the server error when the field is edited', async () => {
    // Auth 20 · case 21
    const submit = vi.fn().mockResolvedValue({
      alert: null,
      fields: { currentPassword: 'Senha atual incorreta.' },
      focus: 'currentPassword',
      clear: ['currentPassword'],
    } satisfies OwnPasswordFeedback)
    const wrapper = mountForm({ submit })
    await fill(wrapper)
    await sendForm(wrapper)

    await input(wrapper, 'currentPassword').setValue('Outra@2026')
    await flushPromises()

    expect(wrapper.text()).not.toContain('Senha atual incorreta.')
  })

  it('shows an alert from the feedback', async () => {
    // Auth 20 · case 22
    const submit = vi.fn().mockResolvedValue({ alert: 'Sem conexão.', fields: {}, focus: null, clear: [] } satisfies OwnPasswordFeedback)
    const wrapper = mountForm({ submit })
    await fill(wrapper)

    await sendForm(wrapper)

    const alert = wrapper.get('[role="alert"]')
    expect(alert.text()).toContain('Sem conexão.')
    expect(input(wrapper, 'newPassword').element.value).toBe('Nova@2027x')
  })

  it('ignores a second submit while pending and shows the button loading', async () => {
    // Auth 20 · case 23
    const submit = vi.fn().mockResolvedValue(null)
    const wrapper = mountForm({ submit, isPending: true })
    await fill(wrapper)

    await sendForm(wrapper)

    expect(submit).not.toHaveBeenCalled()
    expect(wrapper.get('button[type="submit"]').attributes('aria-busy')).toBe('true')
  })
})
