import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { RESET_DONE_NOTICE, RESET_STEP_EXPIRED_MESSAGE } from '../constants'
import { authService } from '../service'
import { usePasswordReset } from './usePasswordReset'

const EMAIL = 'helena@seurestaurante.com'
const NOW = new Date('2026-12-12T12:00:00Z')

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

const networkError = () => new AxiosError('Network Error', 'ERR_NETWORK')

let router: Router
let wrapper: VueWrapper | undefined
let queryClient: QueryClient

async function setup() {
  queryClient = new QueryClient()
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'painel', component: { template: '<div />' } },
      { path: '/login', name: 'login', component: { template: '<div />' } },
      { path: '/recuperar-senha', name: 'recover-password', component: { template: '<div />' } },
    ],
  })
  await router.push('/recuperar-senha')
  let api!: ReturnType<typeof usePasswordReset>
  wrapper = mount(
    defineComponent({
      setup() {
        api = usePasswordReset()
        return () => null
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient }]] } },
  )
  const replace = vi.spyOn(router, 'replace')
  return { api, replace }
}

const requested = () => vi.spyOn(authService, 'requestPasswordReset').mockResolvedValue({ expires_in: 900 })
const verified = (expiresIn = 600) =>
  vi.spyOn(authService, 'verifyPasswordReset').mockResolvedValue({ challenge_token: 'step-token', expires_in: expiresIn })

/** Walks to step 3 with the token valid for `expiresIn` seconds. */
async function toPasswordStep(expiresIn = 600) {
  requested()
  const verify = verified(expiresIn)
  const ctx = await setup()
  await ctx.api.requestCode({ email: EMAIL })
  await ctx.api.verifyCode({ code: '482913' })
  return { ...ctx, verify }
}

const values = { newPassword: 'Nova@2027x', confirmPassword: 'Nova@2027x' }

beforeEach(() => {
  vi.useFakeTimers({ now: NOW, shouldAdvanceTime: true })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('usePasswordReset — step 1', () => {
  it('moves to the code step and starts the resend wait', async () => {
    // Auth 21 · case 14
    const request = requested()
    const { api } = await setup()

    await expect(api.requestCode({ email: EMAIL })).resolves.toBeNull()

    expect(request).toHaveBeenCalledWith(EMAIL)
    expect(api.step.value).toBe('code')
    expect(api.email.value).toBe(EMAIL)
    expect(api.codeMinutes.value).toBe(15)
    expect(api.resendIn.value).toBe(60)
  })

  it('stays on step 1 with an alert on a network error', async () => {
    // Auth 21 · case 15
    vi.spyOn(authService, 'requestPasswordReset').mockRejectedValue(networkError())
    const { api } = await setup()

    const feedback = await api.requestCode({ email: EMAIL })

    expect(feedback?.alert).toBeTruthy()
    expect(feedback).toMatchObject({ fields: {}, focus: null, clear: [] })
    expect(api.step.value).toBe('email')
  })

  it('puts a validation error under the e-mail', async () => {
    vi.spyOn(authService, 'requestPasswordReset').mockRejectedValue(apiError(422, 'VALIDATION_ERROR', 'email'))
    const { api } = await setup()

    await expect(api.requestCode({ email: EMAIL })).resolves.toEqual({
      alert: null,
      fields: { email: 'Mensagem de VALIDATION_ERROR.' },
      focus: 'email',
      clear: [],
    })
  })
})

describe('usePasswordReset — step 2', () => {
  it('keeps the resend blocked for 60 seconds, counting by the clock', async () => {
    // Auth 21 · case 16
    const request = requested()
    const { api } = await setup()
    await api.requestCode({ email: EMAIL })

    await vi.advanceTimersByTimeAsync(30_000)

    expect(api.resendIn.value).toBe(30)
    await api.resendCode()
    expect(request).toHaveBeenCalledTimes(1)
  })

  it('resends to the same e-mail after the wait and starts a new one', async () => {
    // Auth 21 · case 17
    const request = requested()
    const { api } = await setup()
    await api.requestCode({ email: EMAIL })
    await vi.advanceTimersByTimeAsync(60_000)
    expect(api.resendIn.value).toBe(0)

    await expect(api.resendCode()).resolves.toBeNull()

    expect(request).toHaveBeenCalledTimes(2)
    expect(request).toHaveBeenLastCalledWith(EMAIL)
    expect(api.resent.value).toBe(true)
    expect(api.resendIn.value).toBe(60)
  })

  it('returns the message when the resend fails and does not restart the wait', async () => {
    // Auth 21 · case 18
    const request = requested()
    const { api } = await setup()
    await api.requestCode({ email: EMAIL })
    await vi.advanceTimersByTimeAsync(60_000)
    request.mockRejectedValueOnce(networkError())

    const message = await api.resendCode()

    expect(message).toBeTruthy()
    expect(api.resendIn.value).toBe(0)
    expect(api.resent.value).toBe(false)
  })

  it('goes back to the e-mail step keeping the e-mail', async () => {
    // Auth 21 · case 19
    requested()
    const { api } = await setup()
    await api.requestCode({ email: EMAIL })

    api.useAnotherEmail()

    expect(api.step.value).toBe('email')
    expect(api.email.value).toBe(EMAIL)
    expect(api.resent.value).toBe(false)
  })

  it('verifies the code and moves to the password step', async () => {
    // Auth 21 · case 20
    requested()
    const verify = verified()
    const { api } = await setup()
    await api.requestCode({ email: EMAIL })

    await expect(api.verifyCode({ code: '482913' })).resolves.toBeNull()

    expect(verify).toHaveBeenCalledWith({ email: EMAIL, code: '482913' })
    expect(api.step.value).toBe('password')
  })

  it('puts RESET_CODE_INVALID under the code, erases it and focuses it', async () => {
    // Auth 21 · case 21
    requested()
    vi.spyOn(authService, 'verifyPasswordReset').mockRejectedValue(apiError(422, 'RESET_CODE_INVALID', 'code'))
    const { api } = await setup()
    await api.requestCode({ email: EMAIL })

    await expect(api.verifyCode({ code: '000000' })).resolves.toEqual({
      alert: null,
      fields: { code: 'Mensagem de RESET_CODE_INVALID.' },
      focus: 'code',
      clear: ['code'],
    })
    expect(api.step.value).toBe('code')
  })
})

describe('usePasswordReset — step 3', () => {
  it('confirms, drops the token and goes to the login with the e-mail and the success notice', async () => {
    // Auth 21 · case 22
    const { api, replace } = await toPasswordStep()
    const confirm = vi.spyOn(authService, 'confirmPasswordReset').mockResolvedValue({ email: EMAIL })

    await expect(api.confirm(values)).resolves.toBeNull()

    expect(confirm).toHaveBeenCalledWith({ challenge_token: 'step-token', new_password: 'Nova@2027x' })
    expect(replace).toHaveBeenCalledWith({
      name: 'login',
      state: { email: EMAIL, notice: RESET_DONE_NOTICE, noticeTone: 'success' },
    })
  })

  it('goes back to step 1 with the API message when the step is no longer valid', async () => {
    // Auth 21 · case 23
    const { api } = await toPasswordStep()
    vi.spyOn(authService, 'confirmPasswordReset').mockRejectedValue(apiError(401, 'STEP_TOKEN_INVALID'))

    await expect(api.confirm(values)).resolves.toBeNull()

    expect(api.step.value).toBe('email')
    expect(api.notice.value).toBe('Mensagem de STEP_TOKEN_INVALID.')
    expect(api.email.value).toBe(EMAIL)
  })

  it('puts PASSWORD_REUSED under the new password and erases both fields', async () => {
    // Auth 21 · case 24
    const { api } = await toPasswordStep()
    vi.spyOn(authService, 'confirmPasswordReset').mockRejectedValue(apiError(422, 'PASSWORD_REUSED', 'new_password'))

    await expect(api.confirm(values)).resolves.toEqual({
      alert: null,
      fields: { newPassword: 'Mensagem de PASSWORD_REUSED.' },
      focus: 'newPassword',
      clear: ['newPassword', 'confirmPassword'],
    })
    expect(api.step.value).toBe('password')
  })

  it('keeps the step and the token on a network error', async () => {
    // Auth 21 · case 25
    const { api } = await toPasswordStep()
    const confirm = vi.spyOn(authService, 'confirmPasswordReset').mockRejectedValueOnce(networkError())

    const feedback = await api.confirm(values)

    expect(feedback?.alert).toBeTruthy()
    expect(api.step.value).toBe('password')
    confirm.mockResolvedValueOnce({ email: EMAIL })
    await api.confirm(values) // the same token still works
    expect(confirm).toHaveBeenLastCalledWith({ challenge_token: 'step-token', new_password: 'Nova@2027x' })
  })

  it('refuses to send when the step is about to end and goes back to step 1', async () => {
    // Auth 21 · case 26
    const { api } = await toPasswordStep(600)
    const confirm = vi.spyOn(authService, 'confirmPasswordReset')
    // A background tab may delay the timer: jump 4 s before the end without firing it
    vi.setSystemTime(new Date(NOW.getTime() + 596_000))

    await expect(api.confirm(values)).resolves.toBeNull()

    expect(confirm).not.toHaveBeenCalled()
    expect(api.step.value).toBe('email')
    expect(api.notice.value).toBe(RESET_STEP_EXPIRED_MESSAGE)
  })

  it('warns 60 seconds before the end of the step', async () => {
    // Auth 21 · case 27
    const { api } = await toPasswordStep(600)
    expect(api.expiresSoon.value).toBe(false)

    await vi.advanceTimersByTimeAsync(541_000)

    expect(api.expiresSoon.value).toBe(true)
    expect(api.step.value).toBe('password')
  })

  it('ends the step at the deadline, back to step 1 with the notice', async () => {
    // Auth 21 · case 28
    const { api } = await toPasswordStep(600)

    await vi.advanceTimersByTimeAsync(596_000)

    expect(api.step.value).toBe('email')
    expect(api.notice.value).toBe(RESET_STEP_EXPIRED_MESSAGE)
    expect(api.expiresSoon.value).toBe(false)
  })

  it('does not interrupt a submit in progress at the deadline', async () => {
    // Auth 21 · case 29
    const { api } = await toPasswordStep(600)
    let finish!: (value: { email: string }) => void
    vi.spyOn(authService, 'confirmPasswordReset').mockImplementation(() => new Promise((resolve) => (finish = resolve)))

    const pending = api.confirm(values)
    await flushPromises()
    await vi.advanceTimersByTimeAsync(596_000)

    expect(api.step.value).toBe('password')
    finish({ email: EMAIL })
    await pending
  })

  it('goes back to step 1 on restart and cancels the timers', async () => {
    // Auth 21 · case 30
    const { api } = await toPasswordStep(600)

    api.restart()
    await vi.advanceTimersByTimeAsync(700_000)

    expect(api.step.value).toBe('email')
    expect(api.notice.value).toBeNull()
    expect(api.email.value).toBe(EMAIL)
    expect(api.expiresSoon.value).toBe(false)
  })
})

describe('usePasswordReset — cleanup', () => {
  it('cancels the deadline timers when the component unmounts', async () => {
    // Auth 21 · case 31
    const { api } = await toPasswordStep(600)

    wrapper!.unmount()
    wrapper = undefined
    await vi.advanceTimersByTimeAsync(700_000)

    // Neither the warning nor the end of the step fired after the unmount
    expect(api.step.value).toBe('password')
    expect(api.expiresSoon.value).toBe(false)
  })

  it('leaves no mutation in the vue-query cache after any request', async () => {
    // Auth 21 · case 32
    const { api } = await toPasswordStep()
    vi.spyOn(authService, 'confirmPasswordReset').mockRejectedValueOnce(apiError(422, 'PASSWORD_REUSED', 'new_password'))
    await api.confirm(values)

    await vi.waitFor(() => expect(queryClient.getMutationCache().getAll()).toHaveLength(0))
  })
})
