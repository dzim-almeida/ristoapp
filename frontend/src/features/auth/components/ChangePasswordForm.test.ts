import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { ChangePasswordFeedback } from '../composables/useChangePassword'
import type { ChangePasswordFormValues } from '../schemas/change-password.schema'
import ChangePasswordForm from './ChangePasswordForm.vue'

type Submit = (values: ChangePasswordFormValues) => Promise<ChangePasswordFeedback | null>

const mounted: { unmount: () => void }[] = []

afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount())
})

function mountForm(props: Partial<{ submit: Submit; cancel: () => void; expiresSoon: boolean }> = {}) {
  const wrapper = mount(ChangePasswordForm, {
    props: {
      email: 'funcionario@ristoapp.com.br',
      expiresSoon: false,
      isPending: false,
      submit: vi.fn().mockResolvedValue(null),
      cancel: vi.fn(),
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
async function fill(wrapper: Wrapper, newPassword: string, confirmPassword: string, terms = true) {
  await input(wrapper, 'newPassword').setValue(newPassword)
  await input(wrapper, 'newPassword').trigger('blur')
  await input(wrapper, 'confirmPassword').setValue(confirmPassword)
  await input(wrapper, 'confirmPassword').trigger('blur')
  if (terms) await wrapper.get('input[type="checkbox"]').setValue(true)
}

describe('ChangePasswordForm', () => {
  it('has a hidden username field and two new-password fields, focused on the first', async () => {
    // case 41
    const wrapper = mountForm()
    await flushPromises()

    const username = wrapper.get<HTMLInputElement>('input[autocomplete="username"]')
    expect(username.element.value).toBe('funcionario@ristoapp.com.br')
    expect(username.attributes('aria-hidden')).toBe('true')
    expect(username.attributes('tabindex')).toBe('-1')
    expect(wrapper.findAll('input[autocomplete="new-password"]')).toHaveLength(2)
    expect(document.activeElement).toBe(input(wrapper, 'newPassword').element)
  })

  it('does not submit when the confirmation differs', async () => {
    // case 42
    const submit = vi.fn().mockResolvedValue(null)
    const wrapper = mountForm({ submit })

    await fill(wrapper, 'MinhaSenha123', 'OutraSenha123')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(submit).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('As senhas não conferem.')
  })

  it('clears both passwords when the feedback asks for it', async () => {
    // case 43
    const submit = vi.fn().mockResolvedValue({
      alert: null,
      fields: { newPassword: 'A nova senha precisa ser diferente da senha provisória.' },
      focus: 'newPassword',
      clearPasswords: true,
    })
    const wrapper = mountForm({ submit })

    await fill(wrapper, 'K7QM-9XRT-4HWZ', 'K7QM-9XRT-4HWZ')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(submit).toHaveBeenCalledTimes(1)
    expect(input(wrapper, 'newPassword').element.value).toBe('')
    expect(input(wrapper, 'confirmPassword').element.value).toBe('')
    expect(wrapper.text()).toContain('A nova senha precisa ser diferente da senha provisória.')
  })

  it('announces that the step is about to expire', () => {
    // case 44
    const wrapper = mountForm({ expiresSoon: true })

    const notice = wrapper.get('[data-part="expires-soon"]')
    expect(notice.attributes('role')).toBe('status')
    expect(notice.text()).toContain('expira em menos de 1 minuto')
  })

  it('"Voltar ao login" cancels the step', async () => {
    // case 45
    const cancel = vi.fn()
    const wrapper = mountForm({ cancel })

    const back = wrapper.findAll('button').find((button) => button.text() === 'Voltar ao login')!
    await back.trigger('click')

    expect(cancel).toHaveBeenCalledTimes(1)
  })
})
