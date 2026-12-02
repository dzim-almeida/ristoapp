import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { NOTIFICATION_SUMMARY_KEY } from '@/shared/layout/MainLayout/useUnreadNotifications'

import { settingsKeys } from '../constants'
import { settingsService } from '../service'

/**
 * "Marcar como lida" and "Marcar todas como lidas" (Settings 06 §4.2). No optimistic update,
 * as in the team: the list and the summary (filters and bell) are read again after each one.
 */
export function useNotificationActions() {
  const queryClient = useQueryClient()
  const mutation = useMutation({ mutationFn: (run: () => Promise<unknown>) => run() })
  const error = ref<string | null>(null)
  /** The notification being marked, to busy only its button. */
  const markingId = ref<string | null>(null)

  async function run(work: () => Promise<unknown>): Promise<void> {
    error.value = null
    try {
      await mutation.mutateAsync(work)
    } catch (cause) {
      error.value = toApiError(cause).message
    } finally {
      // Also after an error: the notification may have been read elsewhere
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: settingsKeys.notifications() }),
        queryClient.invalidateQueries({ queryKey: NOTIFICATION_SUMMARY_KEY }),
      ])
    }
  }

  async function markRead(id: string): Promise<void> {
    markingId.value = id
    try {
      await run(() => settingsService.markNotificationRead(id))
    } finally {
      markingId.value = null
    }
  }

  return {
    markRead,
    markAll: () => run(() => settingsService.markAllNotificationsRead()),
    busy: computed(() => mutation.isPending.value),
    markingId,
    error,
  }
}
