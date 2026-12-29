import { useMutation } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import type { OwnPasswordFormValues } from '../schemas/own-password.schema'
import { authService } from '../service'
import type { ChangeOwnPasswordPayload } from '../types'

type FormField = keyof OwnPasswordFormValues

/** What the form shows after a failed change; the form only displays it. */
export interface OwnPasswordFeedback {
  alert: string | null
  fields: Partial<Record<FormField, string>>
  focus: FormField | null
  /** Fields to erase. */
  clear: FormField[]
}

const API_TO_FORM: Record<string, FormField> = {
  current_password: 'currentPassword',
  new_password: 'newPassword',
}

/** Same order as the form: the first field with an error gets the focus. */
const FIELD_ORDER: FormField[] = ['currentPassword', 'newPassword', 'confirmPassword']

function toFeedback(error: ApiError): OwnPasswordFeedback {
  if (error.code === 'INVALID_PASSWORD') {
    return { alert: null, fields: { currentPassword: error.message }, focus: 'currentPassword', clear: ['currentPassword'] }
  }
  if (error.code === 'PASSWORD_REUSED') {
    return { alert: null, fields: { newPassword: error.message }, focus: 'newPassword', clear: ['newPassword', 'confirmPassword'] }
  }
  const fields: OwnPasswordFeedback['fields'] = {}
  for (const [apiField, message] of Object.entries(error.fields)) {
    const formField = API_TO_FORM[apiField]
    if (formField) fields[formField] = message
  }
  const hasFields = Object.keys(fields).length > 0
  return {
    // Network, server or origin failure: the user only has to try again, nothing is erased
    alert: hasFields ? null : error.message,
    fields,
    focus: FIELD_ORDER.find((name) => fields[name]) ?? null,
    clear: [],
  }
}

export function useOwnPasswordChange() {
  // gcTime 0 + reset(): the passwords never stay in the vue-query cache (Spec 15, Operational 07)
  const mutation = useMutation({
    mutationFn: (payload: ChangeOwnPasswordPayload) => authService.changeOwnPassword(payload),
    gcTime: 0,
  })
  /** true after a saved password, until the next submit. */
  const saved = ref(false)

  /** null when the password was changed: the form clears itself. */
  async function submit(values: OwnPasswordFormValues): Promise<OwnPasswordFeedback | null> {
    saved.value = false
    try {
      await mutation.mutateAsync({ current_password: values.currentPassword, new_password: values.newPassword })
      saved.value = true
      return null
    } catch (error) {
      return toFeedback(toApiError(error))
    } finally {
      mutation.reset()
    }
  }

  return { submit, saved, isPending: computed(() => mutation.isPending.value) }
}
