import { useQuery } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, type Ref } from 'vue'

import { EMAIL_CHECK_DEBOUNCE_MS, EMAIL_CHECK_ERRORS, EMAIL_CHECK_STALE_MS, teamKeys } from '../constants'
import { memberEmailSchema } from '../schemas/add-member.schema'
import { teamService } from '../service'
import type { EmailAvailability } from '../types'

export type EmailCheckState = 'idle' | 'checking' | EmailAvailability | 'unknown'

/**
 * Checks, while the admin types, whether the e-mail can join the team (Team 05 §8).
 * Only informs: the backend checks again on the submit (team agreement §3.1).
 */
export function useEmailCheck(email: Ref<string>) {
  const normalized = computed(() => email.value.trim().toLowerCase())
  const debounced = refDebounced(normalized, EMAIL_CHECK_DEBOUNCE_MS)
  const checkable = computed(() => memberEmailSchema.safeParse(debounced.value).success)

  // A new key moves the query to a new e-mail: the observer leaves the old query,
  // and TanStack aborts it because its signal was used (no answer out of order)
  const query = useQuery({
    queryKey: computed(() => teamKeys.emailCheck(debounced.value)),
    queryFn: ({ signal }) => teamService.checkEmail(debounced.value, { signal }),
    enabled: checkable,
    staleTime: EMAIL_CHECK_STALE_MS,
    retry: false,
  })

  const state = computed<EmailCheckState>(() => {
    // The answer on screen is about the e-mail in the field, never an older one
    if (!checkable.value || normalized.value !== debounced.value) return 'idle'
    if (query.isError.value) return 'unknown'
    return query.data.value ?? 'checking'
  })

  const error = computed<string | null>(() => {
    const current = state.value
    return current === 'already_member' || current === 'email_in_use' ? EMAIL_CHECK_ERRORS[current] : null
  })

  return {
    state,
    /** Message of the field when the e-mail cannot be used; null otherwise. */
    error,
    /** The submit waits for another e-mail (a failed check does not block, Team 05 D5). */
    blocked: computed(() => error.value !== null),
  }
}
