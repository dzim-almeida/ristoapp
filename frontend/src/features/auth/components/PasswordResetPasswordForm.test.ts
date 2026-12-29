import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { ResetFeedback } from '../composables/usePasswordReset'
import type { ResetPasswordFormValues } from '../schemas/password-reset.schema'
import PasswordResetPasswordForm from './PasswordResetPasswordForm.vue'

type Submit = (values: ResetPasswordFormValues) => Promise<ResetFeedback<keyof ResetPasswordFormValues> | null>

const mounted: { unmount: () => void }[] = []

afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount())
})

function mountForm(props: Partial<{ submit: Submit; expiresSoon: boolean }> = {}) {
  const wrapper = mount(PasswordResetPasswordForm, {
    props: { email: 'helena@seurestaurante.com', expiresSoon: false, isPending: false, submit: vi.fn().mockResolvedValue(null), ...props },
    attachTo: document.body,
  })
  mounted.push(wrapper)
  return wrapper
}

const input = (wrapper: ReturnType<typeof mountForm>, name: string) => wrapper.get<HTMLInputElement>(`input[name="${name}"]`)

describe('PasswordResetPasswordForm', () => {
  it('has a hidden username field, two new-password fields, a meter, and warns when the step is ending', async () => {
    // Auth 21 · case 39
    const wrapper = mountForm({ expiresSoon: true })
    await flushPromises()

    expect(wrapper.get<HTMLInputElement>('input[autocomplete="username"]').element.value).toBe('helena@seurestaurante.com')
    expect(wrapper.findAll('input[autocomplete="new-password"]')).toHaveLength(2)
    expect(wrapper.find('[data-part="bars"]').exists()).toBe(true)
    expect(wrapper.get('[data-part="expires-soon"]').text()).toContain('termina em menos de 1 minuto')
    expect(document.activeElement).toBe(input(wrapper, 'newPassword').element)
  })

  it('does not submit when the confirmation differs', async () => {
    const submit = vi.fn().mockResolvedValue(null)
    const wrapper = mountForm({ submit })

    await input(wrapper, 'newPassword').setValue('Nova@2027x')
    await input(wrapper, 'confirmPassword').setValue('Outra@2027x')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(submit).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('As senhas não conferem.')
  })

  it('erases both passwords and shows the server error when the feedback asks for it', async () => {
    const submit = vi.fn().mockResolvedValue({
      alert: null,
      fields: { newPassword: 'A nova senha precisa ser diferente da senha atual.' },
      focus: 'newPassword',
      clear: ['newPassword', 'confirmPassword'],
    } satisfies ResetFeedback<keyof ResetPasswordFormValues>)
    const wrapper = mountForm({ submit })

    await input(wrapper, 'newPassword').setValue('Nova@2027x')
    await input(wrapper, 'confirmPassword').setValue('Nova@2027x')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(submit).toHaveBeenCalledWith({ newPassword: 'Nova@2027x', confirmPassword: 'Nova@2027x' })
    expect(input(wrapper, 'newPassword').element.value).toBe('')
    expect(input(wrapper, 'confirmPassword').element.value).toBe('')
    expect(wrapper.text()).toContain('A nova senha precisa ser diferente da senha atual.')
  })

  it('emits back from "Voltar"', async () => {
    const wrapper = mountForm()

    await wrapper.findAll('button').find((button) => button.text() === 'Voltar')!.trigger('click')

    expect(wrapper.emitted('back')).toHaveLength(1)
  })
})
