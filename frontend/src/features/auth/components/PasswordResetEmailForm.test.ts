import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { ResetFeedback } from '../composables/usePasswordReset'
import type { ResetEmailFormValues } from '../schemas/password-reset.schema'
import PasswordResetEmailForm from './PasswordResetEmailForm.vue'

type Submit = (values: ResetEmailFormValues) => Promise<ResetFeedback<'email'> | null>

const mounted: { unmount: () => void }[] = []

afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount())
})

function mountForm(props: Partial<{ submit: Submit; initialEmail: string; notice: string | null; isPending: boolean }> = {}) {
  const wrapper = mount(PasswordResetEmailForm, {
    props: { initialEmail: '', notice: null, isPending: false, submit: vi.fn().mockResolvedValue(null), ...props },
    attachTo: document.body,
  })
  mounted.push(wrapper)
  return wrapper
}

describe('PasswordResetEmailForm', () => {
  it('focuses the e-mail, warns members and fills the e-mail typed before', async () => {
    // Auth 21 · case 33
    const wrapper = mountForm({ initialEmail: 'helena@seurestaurante.com', notice: 'O prazo para criar a nova senha terminou. Peça um novo código.' })
    await flushPromises()

    const input = wrapper.get<HTMLInputElement>('input[name="email"]')
    expect(input.element.value).toBe('helena@seurestaurante.com')
    expect(document.activeElement).toBe(input.element)
    expect(wrapper.text()).toContain('Funcionário? Peça ao administrador uma nova senha provisória.')
    const notice = wrapper.get('[data-part="notice"]')
    expect(notice.attributes('role')).toBe('status')
    expect(notice.text()).toContain('O prazo para criar a nova senha terminou.')
  })

  it('does not submit an invalid e-mail', async () => {
    const submit = vi.fn().mockResolvedValue(null)
    const wrapper = mountForm({ submit })

    await wrapper.get('input[name="email"]').setValue('sem-arroba')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(submit).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('Informe um e-mail válido.')
  })

  it('submits the e-mail and shows a server alert', async () => {
    const submit = vi.fn().mockResolvedValue({ alert: 'Sem conexão.', fields: {}, focus: null, clear: [] })
    const wrapper = mountForm({ submit })

    await wrapper.get('input[name="email"]').setValue('helena@seurestaurante.com')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(submit).toHaveBeenCalledWith({ email: 'helena@seurestaurante.com' })
    expect(wrapper.get('[role="alert"]').text()).toContain('Sem conexão.')
  })

  it('emits back from "Voltar ao login"', async () => {
    const wrapper = mountForm()

    await wrapper.findAll('button').find((button) => button.text() === 'Voltar ao login')!.trigger('click')

    expect(wrapper.emitted('back')).toHaveLength(1)
  })
})
