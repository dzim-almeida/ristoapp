import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { ResetFeedback } from '../composables/usePasswordReset'
import type { ResetCodeFormValues } from '../schemas/password-reset.schema'
import PasswordResetCodeForm from './PasswordResetCodeForm.vue'

type Submit = (values: ResetCodeFormValues) => Promise<ResetFeedback<'code'> | null>

const mounted: { unmount: () => void }[] = []

afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount())
})

function mountForm(
  props: Partial<{ submit: Submit; resend: () => Promise<string | null>; resendIn: number; resent: boolean; isPending: boolean }> = {},
) {
  const wrapper = mount(PasswordResetCodeForm, {
    props: {
      resent: false,
      resendIn: 0,
      isPending: false,
      submit: vi.fn().mockResolvedValue(null),
      resend: vi.fn().mockResolvedValue(null),
      ...props,
    },
    attachTo: document.body,
  })
  mounted.push(wrapper)
  return wrapper
}

const code = (wrapper: ReturnType<typeof mountForm>) => wrapper.get<HTMLInputElement>('input[name="code"]')
const button = (wrapper: ReturnType<typeof mountForm>, label: string) =>
  wrapper.findAll('button').find((item) => item.text().startsWith(label))!

describe('PasswordResetCodeForm', () => {
  it('asks the browser for a numeric one-time code of six digits', () => {
    // Auth 21 · case 34
    const wrapper = mountForm()

    expect(code(wrapper).attributes()).toMatchObject({
      inputmode: 'numeric',
      autocomplete: 'one-time-code',
      maxlength: '6',
    })
    expect(wrapper.text()).toContain('Não chegou? Confira a caixa de spam.')
  })

  it('keeps only the digits typed or pasted', async () => {
    // Auth 21 · case 35
    const wrapper = mountForm()

    await code(wrapper).setValue('48 29a13')

    expect(code(wrapper).element.value).toBe('482913')
  })

  it('takes the whole code from a paste with a space, past the maxlength cut', async () => {
    // Auth 21 · case 35 (found in the browser check: maxlength cuts a pasted "482 913" to "482 91")
    const wrapper = mountForm()

    await code(wrapper).trigger('paste', { clipboardData: { getData: () => ' 482 913 ' } })

    expect(code(wrapper).element.value).toBe('482913')
  })

  it('shows the wait and blocks the resend while it lasts', () => {
    // Auth 21 · case 36
    const wrapper = mountForm({ resendIn: 42 })

    const resend = button(wrapper, 'Reenviar código')
    expect(resend.text()).toBe('Reenviar código em 42 s')
    expect(resend.attributes('disabled')).toBeDefined()
  })

  it('resends when released and shows the error it returns', async () => {
    // Auth 21 · case 37
    const resend = vi.fn().mockResolvedValue('Sem conexão.')
    const wrapper = mountForm({ resendIn: 0, resend })

    await button(wrapper, 'Reenviar código').trigger('click')
    await flushPromises()

    expect(resend).toHaveBeenCalledTimes(1)
    expect(wrapper.get('[role="alert"]').text()).toContain('Sem conexão.')
  })

  it('shows the invalid code under the field, erases it, and the error goes when it is edited', async () => {
    // Auth 21 · case 38
    const submit = vi.fn().mockResolvedValue({
      alert: null,
      fields: { code: 'Código inválido ou vencido. Peça um novo código.' },
      focus: 'code',
      clear: ['code'],
    } satisfies ResetFeedback<'code'>)
    const wrapper = mountForm({ submit })

    await code(wrapper).setValue('000000')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper.text()).toContain('Código inválido ou vencido. Peça um novo código.')
    expect(code(wrapper).element.value).toBe('')
    expect(document.activeElement).toBe(code(wrapper).element)

    await code(wrapper).setValue('1')
    expect(wrapper.text()).not.toContain('Código inválido ou vencido.')
  })

  it('does not submit a short code', async () => {
    const submit = vi.fn().mockResolvedValue(null)
    const wrapper = mountForm({ submit })

    await code(wrapper).setValue('48291')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(submit).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('O código tem 6 números.')
  })

  it('announces a resent code and emits use-another-email', async () => {
    const wrapper = mountForm({ resent: true })

    expect(wrapper.get('[role="status"]').text()).toContain('enviamos um novo código')
    await button(wrapper, 'Usar outro e-mail').trigger('click')
    expect(wrapper.emitted('use-another-email')).toHaveLength(1)
  })
})
