import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { normalizePhone } from '@/shared/utils/phone'

import { accountKeys } from '../constants'
import type { ProfileFormValues } from '../schemas/profile.schema'
import { authService } from '../service'
import { useAuthStore } from '../store'
import type { UpdateMyProfilePayload } from '../types'
import { useAccountNotice } from './useAccountNotice'

/** What the profile form shows after a failed save. */
export interface ProfileFeedback {
  alert: string | null
  fields: Partial<Record<keyof ProfileFormValues, string>>
}

/** Saves the profile (Auth 23 §4.1): the whole form, and the new name in the session. */
export function useUpdateMyProfile() {
  const queryClient = useQueryClient()
  const auth = useAuthStore()
  const { notice, say } = useAccountNotice()
  const mutation = useMutation({ mutationFn: (payload: UpdateMyProfilePayload) => authService.updateMe(payload), gcTime: 0 })

  async function save(values: ProfileFormValues): Promise<ProfileFeedback | null> {
    const phone = normalizePhone(values.phone)
    try {
      const account = await mutation.mutateAsync({ name: values.name.trim(), phone: phone || null })
      queryClient.setQueryData(accountKeys.me(), account)
      // The sidebar and the user menu change without a reload (RN-CFG-13)
      auth.setUserName(account.name)
      say('Dados atualizados com sucesso.')
      return null
    } catch (error) {
      const apiError = toApiError(error)
      const fields: ProfileFeedback['fields'] = {}
      if (apiError.fields.name) fields.name = apiError.fields.name
      if (apiError.fields.phone) fields.phone = apiError.fields.phone
      return { alert: Object.keys(fields).length > 0 ? null : apiError.message, fields }
    } finally {
      mutation.reset()
    }
  }

  return { save, notice, pending: computed(() => mutation.isPending.value) }
}
