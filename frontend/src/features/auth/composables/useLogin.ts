import { useMutation } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { toApiError, type ApiError } from '@/shared/api/errors'
import { HOME_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

import type { LoginFormValues } from '../schemas/login.schema'
import { parseRedirect } from '../schemas/redirect.schema'
import { authService } from '../service'
import { useAuthStore } from '../store'
import type { LoginPayload } from '../types'

/** What the form shows after a failed login; the form only displays it. */
export interface LoginFeedback {
  /** General message, shown in the BaseAlert above the fields. */
  alert: string | null
  /** Messages per field, shown by each BaseField. */
  fields: Partial<Record<keyof LoginFormValues, string>>
  /** Field that receives the focus after the error. */
  focus: keyof LoginFormValues | null
  /** The password must be erased from the field. */
  clearPassword: boolean
}

function toPayload(values: LoginFormValues): LoginPayload {
  // The backend lowercases the e-mail (Spec 05); trimming is enough here
  return { email: values.email.trim(), password: values.password, remember_me: values.rememberMe }
}

function toFeedback(error: ApiError): LoginFeedback {
  switch (error.code) {
    case 'INVALID_CREDENTIALS':
      return { alert: error.message, fields: {}, focus: 'password', clearPassword: true }
    case 'ACCOUNT_DISABLED':
    case 'NO_ACTIVE_COMPANY':
    case 'TEMPORARY_PASSWORD_EXPIRED':
      // Do not leave a rejected password in the field (shared computers)
      return { alert: error.message, fields: {}, focus: null, clearPassword: true }
    case 'VALIDATION_ERROR':
      return {
        alert: null,
        fields: { email: error.fields.email, password: error.fields.password },
        focus: error.fields.email ? 'email' : 'password',
        clearPassword: false,
      }
    default:
      // Network, 5xx, response outside the contract: not the user's fault, keep the password
      return { alert: error.message, fields: {}, focus: null, clearPassword: false }
  }
}

export function useLogin() {
  const auth = useAuthStore()
  const router = useRouter()
  const route = useRoute()

  // gcTime 0 + reset(): vue-query keeps the mutation variables (the password)
  // in its cache and devtools otherwise.
  const mutation = useMutation({
    mutationFn: (payload: LoginPayload) => authService.login(payload),
    gcTime: 0,
  })

  async function submit(values: LoginFormValues): Promise<LoginFeedback | null> {
    try {
      const payload = toPayload(values)
      const response = await mutation.mutateAsync(payload)

      // Temporary password pending (Spec 14): no session yet, only the step
      if (response.next_step === 'change_password') {
        auth.startPasswordChallenge(response, payload.email)
        // The validated redirect goes along and is used at the end of the step
        const redirect = parseRedirect(route.query.redirect)
        await router.replace({ name: 'change-password', query: redirect ? { redirect } : {} })
        return null
      }

      auth.setSession(response)
      // replace: "Back" must not return to the login screen after signing in
      // Without a way back, the dashboard (NAV-01 §10.6)
      await router.replace(parseRedirect(route.query.redirect) ?? { name: HOME_ROUTE_NAME })
      return null
    } catch (error) {
      return toFeedback(toApiError(error))
    } finally {
      mutation.reset()
    }
  }

  return { submit, isPending: computed(() => mutation.isPending.value) }
}
