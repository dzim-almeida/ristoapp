import { flushPromises } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { authService } from '../service'
import type { Role } from '../types'
import { mountAccountPage, sessionOf, unmountAccountPage } from './account-test-utils'
import PasswordSecurityView from './PasswordSecurityView.vue'

function apiError(status: number, code: string, message: string) {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code, message, field: null, details: [] } }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, {}, response)
}

const input = (name: string) => document.querySelector<HTMLInputElement>(`input[name="${name}"]`)!
const errors = () => [...document.querySelectorAll('[data-part="error"]')].map((e) => e.textContent?.trim())

async function type(name: string, value: string) {
  input(name).value = value
  input(name).dispatchEvent(new Event('input'))
  await flushPromises()
}

async function fill(current: string, next: string, confirm: string) {
  await type('currentPassword', current)
  await type('newPassword', next)
  await type('confirmPassword', confirm)
}

async function save() {
  input('newPassword').closest('form')!.dispatchEvent(new Event('submit'))
  await flushPromises()
}

afterEach(() => {
  unmountAccountPage()
  vi.restoreAllMocks()
})

describe('PasswordSecurityView', () => {
  it('does not send when the confirmation differs', async () => {
    // Auth 23 case 6
    const change = vi.spyOn(authService, 'changeMyPassword')
    await mountAccountPage(PasswordSecurityView)

    await fill('senha-atual-1', 'nova-senha-longa', 'outra-senha-longa')
    await save()

    expect(change).not.toHaveBeenCalled()
    expect(errors()).toEqual(['As senhas não conferem.'])
  })

  it('shows a wrong current password on its field', async () => {
    // Auth 23 case 6
    vi.spyOn(authService, 'changeMyPassword').mockRejectedValue(apiError(400, 'CURRENT_PASSWORD_INVALID', 'A senha atual está incorreta.'))
    await mountAccountPage(PasswordSecurityView)

    await fill('errada-1234', 'nova-senha-longa', 'nova-senha-longa')
    await save()

    expect(errors()).toEqual(['A senha atual está incorreta.'])
    expect(document.activeElement).toBe(input('currentPassword'))
  })

  it('shows a reused password on the new password', async () => {
    vi.spyOn(authService, 'changeMyPassword').mockRejectedValue(apiError(422, 'PASSWORD_REUSED', 'Escolha uma senha diferente da atual.'))
    await mountAccountPage(PasswordSecurityView)

    await fill('senha-atual-1', 'senha-atual-1', 'senha-atual-1')
    await save()

    expect(errors()).toEqual(['Escolha uma senha diferente da atual.'])
  })

  it('applies the new session, clears the form and says the others ended', async () => {
    // Auth 23 case 6
    const change = vi.spyOn(authService, 'changeMyPassword').mockResolvedValue({ ...sessionOf('admin'), access_token: 'access-2' })
    const { auth } = await mountAccountPage(PasswordSecurityView)

    await fill('senha-atual-1', 'nova-senha-longa', 'nova-senha-longa')
    await save()

    expect(change).toHaveBeenCalledWith({ current_password: 'senha-atual-1', new_password: 'nova-senha-longa' })
    expect(auth.accessToken).toBe('access-2')
    expect([input('currentPassword').value, input('newPassword').value, input('confirmPassword').value]).toEqual(['', '', ''])
    expect(errors()).toEqual([])
    expect(document.querySelector('[role="status"]')?.textContent).toContain('Sua senha foi alterada; as outras sessões foram encerradas.')
  })

  it.each<[Role, string]>([
    ['admin', 'Como administrador, entre em contato com o suporte do RistoApp.'],
    ['stockist', 'Se você é funcionário, solicite uma credencial provisória ao administrador.'],
    ['cook', 'Se você é funcionário, solicite uma credencial provisória ao administrador.'],
  ])('tells a %s how to recover the access', async (role, text) => {
    // Auth 23 case 7
    await mountAccountPage(PasswordSecurityView, role)

    expect(document.querySelector('[data-part="forgot-text"]')?.textContent?.trim()).toBe(text)
  })
})
