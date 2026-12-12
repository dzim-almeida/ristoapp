import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { authService } from '../service'
import { useOwnPasswordChange } from './useOwnPasswordChange'

const values = { currentPassword: 'Senha@2026', newPassword: 'Nova@2027x', confirmPassword: 'Nova@2027x' }

function apiError(status: number, code: string, field?: string): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const message = `Mensagem de ${code}.`
  const data = {
    success: false,
    error: { code, message, field: field ?? null, details: field ? [{ field, message }] : [] },
  }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_RESPONSE', config, {}, response)
}

let wrapper: VueWrapper | undefined
let queryClient: QueryClient

function setup() {
  queryClient = new QueryClient()
  let api!: ReturnType<typeof useOwnPasswordChange>
  wrapper = mount(
    defineComponent({
      setup() {
        api = useOwnPasswordChange()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return api
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.restoreAllMocks()
})

describe('useOwnPasswordChange', () => {
  it('sends snake_case, returns null and marks the password as saved', async () => {
    // Auth 20 · case 10
    const change = vi.spyOn(authService, 'changeOwnPassword').mockResolvedValue(undefined)
    const api = setup()

    await expect(api.submit(values)).resolves.toBeNull()

    expect(change).toHaveBeenCalledWith({ current_password: 'Senha@2026', new_password: 'Nova@2027x' })
    expect(api.saved.value).toBe(true)
  })

  it('puts INVALID_PASSWORD under the current password and erases only it', async () => {
    // Auth 20 · case 11
    vi.spyOn(authService, 'changeOwnPassword').mockRejectedValue(apiError(422, 'INVALID_PASSWORD', 'current_password'))
    const api = setup()

    await expect(api.submit(values)).resolves.toEqual({
      alert: null,
      fields: { currentPassword: 'Mensagem de INVALID_PASSWORD.' },
      focus: 'currentPassword',
      clear: ['currentPassword'],
    })
    expect(api.saved.value).toBe(false)
  })

  it('puts PASSWORD_REUSED under the new password and erases it and its confirmation', async () => {
    // Auth 20 · case 12
    vi.spyOn(authService, 'changeOwnPassword').mockRejectedValue(apiError(422, 'PASSWORD_REUSED', 'new_password'))
    const api = setup()

    await expect(api.submit(values)).resolves.toEqual({
      alert: null,
      fields: { newPassword: 'Mensagem de PASSWORD_REUSED.' },
      focus: 'newPassword',
      clear: ['newPassword', 'confirmPassword'],
    })
  })

  it('maps the field of a validation error', async () => {
    // Auth 20 · case 13
    vi.spyOn(authService, 'changeOwnPassword').mockRejectedValue(apiError(422, 'VALIDATION_ERROR', 'new_password'))
    const api = setup()

    await expect(api.submit(values)).resolves.toEqual({
      alert: null,
      fields: { newPassword: 'Mensagem de VALIDATION_ERROR.' },
      focus: 'newPassword',
      clear: [],
    })
  })

  it('shows a network failure as an alert and erases nothing', async () => {
    // Auth 20 · case 14
    vi.spyOn(authService, 'changeOwnPassword').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))
    const api = setup()

    const feedback = await api.submit(values)

    expect(feedback?.alert).toBeTruthy()
    expect(feedback).toMatchObject({ fields: {}, focus: null, clear: [] })
  })

  it('goes back to not saved on the next submit', async () => {
    // Auth 20 · case 15
    let finish!: () => void
    const change = vi.spyOn(authService, 'changeOwnPassword').mockResolvedValueOnce(undefined)
    const api = setup()
    await api.submit(values)
    expect(api.saved.value).toBe(true)
    change.mockImplementationOnce(() => new Promise<void>((resolve) => (finish = resolve)))

    const second = api.submit(values)
    expect(api.saved.value).toBe(false)
    await flushPromises() // the mutation function runs a microtask after submit
    finish()
    await second
  })

  it('leaves no password in the vue-query cache after a success or an error', async () => {
    // Auth 20 · case 16
    const change = vi.spyOn(authService, 'changeOwnPassword').mockResolvedValueOnce(undefined)
    const api = setup()

    await api.submit(values)
    change.mockRejectedValueOnce(apiError(422, 'INVALID_PASSWORD', 'current_password'))
    await api.submit(values)

    // gcTime 0: the cache drops each mutation on the next tick
    await vi.waitFor(() => expect(queryClient.getMutationCache().getAll()).toHaveLength(0))
  })
})
