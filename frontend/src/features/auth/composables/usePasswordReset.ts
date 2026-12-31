import { useMutation } from '@tanstack/vue-query'
import { useEventListener, useIntervalFn } from '@vueuse/core'
import { computed, onScopeDispose, ref } from 'vue'
import { useRouter } from 'vue-router'

import { toApiError, type ApiError } from '@/shared/api/errors'

import {
  CHALLENGE_SAFETY_MARGIN_MS,
  CHALLENGE_WARNING_MS,
  RESET_DONE_NOTICE,
  RESET_RESEND_COOLDOWN_MS,
  RESET_STEP_EXPIRED_MESSAGE,
} from '../constants'
import type { ResetCodeFormValues, ResetEmailFormValues, ResetPasswordFormValues } from '../schemas/password-reset.schema'
import { authService } from '../service'

export type ResetStepName = 'email' | 'code' | 'password'

/** What a step form shows after a failed submit; the form only displays it. */
export interface ResetFeedback<F extends string> {
  alert: string | null
  fields: Partial<Record<F, string>>
  focus: F | null
  /** Fields to erase. */
  clear: F[]
}

type EmailField = keyof ResetEmailFormValues
type CodeField = keyof ResetCodeFormValues
type PasswordField = keyof ResetPasswordFormValues

interface ResetChallenge {
  token: string
  /** Date.now() + expires_in, like the first-access step (Spec 15 D2). */
  expiresAt: number
}

const PASSWORD_API_FIELDS: Record<string, PasswordField> = { new_password: 'newPassword' }

/** Error of a step: the field the API names gets the message; anything else is an alert. */
function toFeedback<F extends string>(error: ApiError, apiField: string, field: F, clear: F[] = []): ResetFeedback<F> {
  const message = error.fields[apiField]
  if (message) return { alert: null, fields: { [field]: message } as Partial<Record<F, string>>, focus: field, clear }
  return { alert: error.message, fields: {}, focus: null, clear: [] }
}

export function usePasswordReset() {
  const router = useRouter()

  // One mutation for every request, gcTime 0 + reset(): the code and the passwords never stay
  // in the vue-query cache (as useMyPin, Operational 07)
  const mutation = useMutation({ mutationFn: (run: () => Promise<void>) => run(), gcTime: 0 })
  /** Runs a request through the mutation, then clears it from the cache. */
  async function run(request: () => Promise<void>): Promise<void> {
    try {
      await mutation.mutateAsync(request)
    } finally {
      mutation.reset()
    }
  }

  const step = ref<ResetStepName>('email')
  const email = ref('')
  const codeMinutes = ref(15)
  const notice = ref<string | null>(null)
  const resent = ref(false)
  const resendIn = ref(0)
  const expiresSoon = ref(false)
  // Only here, in memory: never in a store, storage, the URL or the history state (D1)
  let challenge: ResetChallenge | null = null

  // --- Resend wait: counted by the clock, not by ticks (D3) -------------------------------
  let resendAvailableAt = 0
  const ticker = useIntervalFn(
    () => {
      resendIn.value = Math.max(0, Math.ceil((resendAvailableAt - Date.now()) / 1000))
      if (resendIn.value === 0) ticker.pause()
    },
    1000,
    { immediate: false },
  )

  function startResendWait(): void {
    resendAvailableAt = Date.now() + RESET_RESEND_COOLDOWN_MS
    resendIn.value = Math.ceil(RESET_RESEND_COOLDOWN_MS / 1000)
    ticker.resume()
  }

  function stopResendWait(): void {
    ticker.pause()
    resendIn.value = 0
  }

  // --- Deadline of step 3 (Spec 15 §8.4) ---------------------------------------------------
  let warningTimer: ReturnType<typeof setTimeout> | undefined
  let endTimer: ReturnType<typeof setTimeout> | undefined

  function clearTimers(): void {
    clearTimeout(warningTimer)
    clearTimeout(endTimer)
  }

  function schedule(): void {
    clearTimers()
    if (!challenge) return
    const now = Date.now()
    const end = challenge.expiresAt - CHALLENGE_SAFETY_MARGIN_MS
    const warning = challenge.expiresAt - CHALLENGE_WARNING_MS
    if (now >= warning) expiresSoon.value = true
    else warningTimer = setTimeout(() => (expiresSoon.value = true), warning - now)
    endTimer = setTimeout(onDeadline, Math.max(0, end - now))
  }

  function onDeadline(): void {
    // A submit in progress is not interrupted: the backend decides
    if (mutation.isPending.value) return
    endStep(RESET_STEP_EXPIRED_MESSAGE)
  }

  /** Back to step 1 (e-mail kept), maybe with the reason. */
  function endStep(reason: string | null): void {
    clearTimers()
    challenge = null
    expiresSoon.value = false
    notice.value = reason
    step.value = 'email'
  }

  // --- Step 1 ------------------------------------------------------------------------------
  async function requestCode(values: ResetEmailFormValues): Promise<ResetFeedback<EmailField> | null> {
    try {
      await run(async () => {
        const data = await authService.requestPasswordReset(values.email)
        email.value = values.email
        codeMinutes.value = Math.round(data.expires_in / 60)
        notice.value = null
        resent.value = false
      })
    } catch (error) {
      return toFeedback<EmailField>(toApiError(error), 'email', 'email')
    }
    startResendWait()
    step.value = 'code'
    return null
  }

  // --- Step 2 ------------------------------------------------------------------------------
  /** The error message when the resend failed, or null. */
  async function resendCode(): Promise<string | null> {
    if (resendIn.value > 0 || mutation.isPending.value) return null
    try {
      await run(async () => {
        const data = await authService.requestPasswordReset(email.value)
        codeMinutes.value = Math.round(data.expires_in / 60)
      })
    } catch (error) {
      return toApiError(error).message
    }
    resent.value = true
    startResendWait()
    return null
  }

  function useAnotherEmail(): void {
    stopResendWait()
    resent.value = false
    step.value = 'email'
  }

  async function verifyCode(values: ResetCodeFormValues): Promise<ResetFeedback<CodeField> | null> {
    resent.value = false
    try {
      await run(async () => {
        const data = await authService.verifyPasswordReset({ email: email.value, code: values.code })
        challenge = { token: data.challenge_token, expiresAt: Date.now() + data.expires_in * 1000 }
      })
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'RESET_CODE_INVALID') {
        return { alert: null, fields: { code: apiError.message }, focus: 'code', clear: ['code'] }
      }
      return toFeedback<CodeField>(apiError, 'code', 'code')
    }
    stopResendWait()
    schedule()
    step.value = 'password'
    return null
  }

  // --- Step 3 ------------------------------------------------------------------------------
  async function confirm(values: ResetPasswordFormValues): Promise<ResetFeedback<PasswordField> | null> {
    // A timer in a background tab may run late: check again before sending
    if (!challenge || Date.now() >= challenge.expiresAt - CHALLENGE_SAFETY_MARGIN_MS) {
      endStep(RESET_STEP_EXPIRED_MESSAGE)
      return null
    }
    const token = challenge.token
    let confirmedEmail = email.value
    try {
      await run(async () => {
        const data = await authService.confirmPasswordReset({ challenge_token: token, new_password: values.newPassword })
        confirmedEmail = data.email
      })
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'STEP_TOKEN_INVALID') {
        endStep(apiError.message)
        return null
      }
      if (apiError.code === 'PASSWORD_REUSED') {
        return { alert: null, fields: { newPassword: apiError.message }, focus: 'newPassword', clear: ['newPassword', 'confirmPassword'] }
      }
      const field = Object.keys(apiError.fields).map((name) => PASSWORD_API_FIELDS[name]).find(Boolean)
      return field ? toFeedback<PasswordField>(apiError, 'new_password', field) : toFeedback<PasswordField>(apiError, '', 'newPassword')
    }
    clearTimers()
    challenge = null
    // No session is opened: the login opens with the e-mail filled in and the success notice
    await router.replace({ name: 'login', state: { email: confirmedEmail, notice: RESET_DONE_NOTICE, noticeTone: 'success' } })
    return null
  }

  /** "Voltar" of step 3: the code was already used by the verify, so it goes to step 1 (D4). */
  function restart(): void {
    endStep(null)
  }

  // Background tabs delay timers: re-evaluate when the tab comes back
  useEventListener(document, 'visibilitychange', () => {
    if (document.visibilityState === 'visible' && challenge) schedule()
  })
  onScopeDispose(() => {
    clearTimers()
    ticker.pause()
  })

  return {
    step,
    email,
    codeMinutes,
    notice,
    resent,
    resendIn,
    expiresSoon,
    isPending: computed(() => mutation.isPending.value),
    requestCode,
    resendCode,
    verifyCode,
    confirm,
    useAnotherEmail,
    restart,
  }
}
