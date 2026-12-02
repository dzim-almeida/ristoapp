import { flushPromises } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { authService } from '../service'
import type { Role } from '../types'
import { ACCOUNT, mountAccountPage, unmountAccountPage } from './account-test-utils'
import MyProfileView from './MyProfileView.vue'

function validationError(field: string, message: string) {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code: 'VALIDATION_ERROR', message: 'Verifique os campos destacados.', field: null, details: [{ field, message }] } }
  const response = { status: 422, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, {}, response)
}

const input = (name: string) => document.querySelector<HTMLInputElement>(`input[name="${name}"]`)!
const saveButton = () => [...document.querySelectorAll('button')].find((b) => b.textContent?.includes('Salvar alterações'))!

async function type(name: string, value: string) {
  const element = input(name)
  element.value = value
  element.dispatchEvent(new Event('input'))
  await flushPromises()
}

async function save() {
  input('name').closest('form')!.dispatchEvent(new Event('submit'))
  await flushPromises()
}

afterEach(() => {
  unmountAccountPage()
  vi.restoreAllMocks()
})

describe('MyProfileView', () => {
  it('shows the profile, the read-only e-mail and a disabled save without changes', async () => {
    // Auth 23 case 1
    vi.spyOn(authService, 'getMe').mockResolvedValue(ACCOUNT)
    await mountAccountPage(MyProfileView)

    expect(input('name').value).toBe('Carlos André Silveira')
    expect(input('phone').value).toBe('(11) 98765-4321')
    expect(input('email').readOnly).toBe(true)
    expect(document.body.textContent).toContain('Para alterar o e-mail, fale com o suporte.')
    expect(saveButton().disabled).toBe(true)
  })

  it('saves the whole form, says so and renames the session', async () => {
    // Auth 23 case 2
    vi.spyOn(authService, 'getMe').mockResolvedValue(ACCOUNT)
    const update = vi.spyOn(authService, 'updateMe').mockResolvedValue({ ...ACCOUNT, name: 'Carlos A. Silveira', phone: '8534125678' })
    const { auth } = await mountAccountPage(MyProfileView)
    const rename = vi.spyOn(auth, 'setUserName')

    await type('name', 'Carlos A. Silveira')
    await type('phone', '8534125678')
    expect(saveButton().disabled).toBe(false)
    await save()

    expect(update).toHaveBeenCalledWith({ name: 'Carlos A. Silveira', phone: '8534125678' })
    expect(document.querySelector('[role="status"]')?.textContent).toContain('Dados atualizados com sucesso.')
    expect(rename).toHaveBeenCalledWith('Carlos A. Silveira')
    expect(auth.user?.name).toBe('Carlos A. Silveira')
  })

  it('sends phone null when the phone is emptied', async () => {
    // Auth 23 case 3
    vi.spyOn(authService, 'getMe').mockResolvedValue(ACCOUNT)
    const update = vi.spyOn(authService, 'updateMe').mockResolvedValue({ ...ACCOUNT, phone: null })
    await mountAccountPage(MyProfileView)

    await type('phone', '')
    await save()

    expect(update).toHaveBeenCalledWith({ name: 'Carlos André Silveira', phone: null })
  })

  it('shows a 422 on the name in the field', async () => {
    // Auth 23 case 4
    vi.spyOn(authService, 'getMe').mockResolvedValue(ACCOUNT)
    vi.spyOn(authService, 'updateMe').mockRejectedValue(validationError('name', 'Nome inválido.'))
    await mountAccountPage(MyProfileView)

    await type('name', 'Carlos Silveira')
    await save()

    expect([...document.querySelectorAll('[data-part="error"]')].map((e) => e.textContent?.trim())).toEqual(['Nome inválido.'])
  })

  it.each<[Role, string]>([
    ['admin', 'Administrador'],
    ['stockist', 'Estoquista'],
    ['cook', 'Cozinheiro'],
  ])('shows the link of a %s: role, restaurant and entry date', async (role, label) => {
    // Auth 23 case 5
    vi.spyOn(authService, 'getMe').mockResolvedValue({ ...ACCOUNT, role })
    await mountAccountPage(MyProfileView, role)

    expect(document.querySelector('[data-part="role"]')?.textContent).toBe(label)
    expect(document.querySelector('[data-part="company"]')?.textContent).toBe('La Piazza')
    expect(document.querySelector('[data-part="joined"]')?.textContent).toBe('10/01/2023')
  })
})
