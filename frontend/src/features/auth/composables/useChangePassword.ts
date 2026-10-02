import { useMutation } from '@tanstack/vue-query'
import { useEventListener } from '@vueuse/core'
import { computed, onScopeDispose, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { toApiError, type ApiError } from '@/shared/api/errors'
import { HOME_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

import { CHALLENGE_SAFETY_MARGIN_MS, CHALLENGE_WARNING_MS, STEP_EXPIRED_MESSAGE } from '../constants'
import type { ChangePasswordFormValues } from '../schemas/change-password.schema'
import { parseRedirect } from '../schemas/redirect.schema'
import { authService } from '../service'
import { useAuthStore } from '../store'
import type { ChangePasswordPayload } from '../types'

/** What the form shows after a failed change; the form only displays it. */
export interface ChangePasswordFeedback {
  alert: string | null
  fields: Partial<Record<keyof ChangePasswordFormValues, string>>
  focus: keyof ChangePasswordFormValues | null
  /** Erase the new password and its confirmation. */
  clearPasswords: boolean
}

/** Errors that end the step: the token is no good anymore, only a new login helps. */
const STEP_ENDING_CODES = new Set(['STEP_TOKEN_INVALID', 'TEMPORARY_PASSWORD_EXPIRED', 'ACCOUNT_DISABLED', 'NO_ACTIVE_COMPANY'])

const API_TO_FORM: Record<string, keyof ChangePasswordFormValues> = {
  new_password: 'newPassword',
  accept_terms: 'acceptTerms',
}

function toFeedback(error: ApiError): ChangePasswordFeedback {
  if (error.code === 'PASSWORD_REUSED') {
    return { alert: null, fields: { newPassword: error.message }, focus: 'newPassword', clearPasswords: true }
  }
  const fields: ChangePasswordFeedback['fields'] = {}
  for (const [apiField, message] of Object.entries(error.fields)) {
    const formField = API_TO_FORM[apiField]
    if (formField) fields[formField] = message
  }
  const hasFields = Object.keys(fields).length > 0
  return {
    alert: hasFields ? null : error.message,
    fields,
    focus: fields.newPassword ? 'newPassword' : fields.acceptTerms ? 'acceptTerms' : null,
    // Network or server failure: the user only has to try again
    clearPasswords: false,
  }
}

export function useChangePassword() {
  const auth = useAuthStore()
  const router = useRouter()
  const route = useRoute()

  // gcTime 0 + reset(): the passwords never stay in the vue-query cache (as in the login)
  const mutation = useMutation({
    mutationFn: (payload: ChangePasswordPayload) => authService.changePassword(payload),
    gcTime: 0,
  })

  const email = auth.passwordChallenge?.email ?? ''
  const expiresSoon = ref(false)

  /** Back to the login with the e-mail filled in and, maybe, the reason, by history.state. */
  async function endStep(notice: string | null): Promise<void> {
    clearTimers()
    auth.clearPasswordChallenge()
    const redirect = parseRedirect(route.query.redirect)
    await router.replace({
      name: 'login',
      query: redirect ? { redirect } : {},
      state: notice ? { email, notice } : { email },
    })
  }

  async function submit(values: ChangePasswordFormValues): Promise<ChangePasswordFeedback | null> {
    const challenge = auth.passwordChallenge
    // A timer in a background tab may run late: check again before sending
    if (!challenge || !auth.hasValidPasswordChallenge()) {
      await endStep(STEP_EXPIRED_MESSAGE)
      return null
    }
    try {
      const session = await mutation.mutateAsync({
        challenge_token: challenge.token,
        new_password: values.newPassword,
        accept_terms: true,
      })
      clearTimers()
      auth.setSession(session)
      await router.replace(parseRedirect(route.query.redirect) ?? { name: HOME_ROUTE_NAME })
      return null
    } catch (error) {
      const apiError = toApiError(error)
      if (STEP_ENDING_CODES.has(apiError.code)) {
        await endStep(apiError.message)
        return null
      }
      return toFeedback(apiError)
    } finally {
      mutation.reset()
    }
  }

  // --- Step expiring with the screen open (Spec 15 §8.4) ---------------------------------
  let warningTimer: ReturnType<typeof setTimeout> | undefined
  let endTimer: ReturnType<typeof setTimeout> | undefined

  function clearTimers(): void {
    clearTimeout(warningTimer)
    clearTimeout(endTimer)
  }

  function onStepEnd(): void {
    // A submit in progress is not interrupted: the backend decides
    if (mutation.isPending.value) return
    void endStep(STEP_EXPIRED_MESSAGE)
  }

  function schedule(): void {
    clearTimers()
    const challenge = auth.passwordChallenge
    if (!challenge) return
    const now = Date.now()
    const end = challenge.expiresAt - CHALLENGE_SAFETY_MARGIN_MS
    const warning = challenge.expiresAt - CHALLENGE_WARNING_MS
    if (now >= warning) expiresSoon.value = true
    else warningTimer = setTimeout(() => (expiresSoon.value = true), warning - now)
    endTimer = setTimeout(onStepEnd, Math.max(0, end - now))
  }

  schedule()
  // Background tabs delay timers: re-evaluate when the tab comes back
  useEventListener(document, 'visibilitychange', () => {
    if (document.visibilityState === 'visible' && auth.passwordChallenge) schedule()
  })
  onScopeDispose(clearTimers)

  return {
    email,
    expiresSoon,
    submit,
    cancel: () => endStep(null),
    isPending: computed(() => mutation.isPending.value),
  }
}
