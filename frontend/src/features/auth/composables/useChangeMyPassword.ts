import { useMutation } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'

import type { ChangeMyPasswordFormValues } from '../schemas/profile.schema'
import { authService } from '../service'
import { useAuthStore } from '../store'
import type { ChangeMyPasswordPayload } from '../types'
import { useAccountNotice } from './useAccountNotice'

export interface ChangeMyPasswordFeedback {
  alert: string | null
  fields: Partial<Record<keyof ChangeMyPasswordFormValues, string>>
}

/** Changes the own password (Auth 21): this session stays, with a new token; the others end. */
export function useChangeMyPassword() {
  const auth = useAuthStore()
  const { notice, say } = useAccountNotice()
  // gcTime 0 and reset: the passwords never stay in the mutation cache
  const mutation = useMutation({ mutationFn: (payload: ChangeMyPasswordPayload) => authService.changeMyPassword(payload), gcTime: 0 })

  async function save(values: ChangeMyPasswordFormValues): Promise<ChangeMyPasswordFeedback | null> {
    try {
      auth.setSession(await mutation.mutateAsync({ current_password: values.currentPassword, new_password: values.newPassword }))
      say('Sua senha foi alterada; as outras sessões foram encerradas.')
      return null
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'CURRENT_PASSWORD_INVALID') return { alert: null, fields: { currentPassword: apiError.message } }
      if (apiError.code === 'PASSWORD_REUSED') return { alert: null, fields: { newPassword: apiError.message } }
      const fields: ChangeMyPasswordFeedback['fields'] = {}
      if (apiError.fields.current_password) fields.currentPassword = apiError.fields.current_password
      if (apiError.fields.new_password) fields.newPassword = apiError.fields.new_password
      return { alert: Object.keys(fields).length > 0 ? null : apiError.message, fields }
    } finally {
      mutation.reset()
    }
  }

  return { save, notice, pending: computed(() => mutation.isPending.value) }
}
