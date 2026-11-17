import { useMutation } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { operationalService } from '../service'

/**
 * Set or replace the PIN with the account password (Operational 07). The password never stays
 * in the vue-query cache: gcTime 0, reset() after the call, and nothing returned to the mutation.
 */
export function useMyPin() {
  const passwordError = ref<string | null>(null)
  const error = ref<string | null>(null)
  const done = ref<{ unlocked: boolean } | null>(null)

  const mutation = useMutation({ mutationFn: (run: () => Promise<void>) => run(), gcTime: 0 })
  const pending = computed(() => mutation.isPending.value)

  /** true when the PIN was saved: the form clears its fields. */
  async function save(password: string, pin: string): Promise<boolean> {
    passwordError.value = null
    error.value = null
    done.value = null
    try {
      await mutation.mutateAsync(async () => {
        done.value = await operationalService.setMyPin(password, pin)
      })
      return true
    } catch (caught) {
      const apiError = toApiError(caught)
      if (apiError.code === 'INVALID_PASSWORD' || apiError.fields.password) passwordError.value = apiError.fields.password ?? apiError.message
      else error.value = apiError.message
      return false
    } finally {
      mutation.reset()
    }
  }

  return { save, pending, passwordError, error, done }
}
