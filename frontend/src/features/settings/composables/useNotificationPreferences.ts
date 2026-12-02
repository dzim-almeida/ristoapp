import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { NOTIFICATION_PREFERENCE_ORDER, PREFERENCE_SAVE_ERROR, settingsKeys } from '../constants'
import { settingsService } from '../service'
import type { NotificationKind, NotificationPreferencesPatch } from '../types'

export interface PreferenceRow {
  kind: NotificationKind
  enabled: boolean
  mandatory: boolean
  /** Its PATCH is on the way: the switch waits. */
  saving: boolean
}

/**
 * The personal notification preferences (Settings 06 §4.1). A switch saves at once: it moves
 * while the PATCH runs and goes back to where it was when the PATCH fails, with the error.
 * The mandatory kinds stay on and never send anything.
 */
export function useNotificationPreferences() {
  const queryClient = useQueryClient()
  const preferences = useQuery({
    queryKey: settingsKeys.notificationPreferences(),
    queryFn: () => settingsService.getNotificationPreferences(),
  })
  const mutation = useMutation({
    mutationFn: (patch: NotificationPreferencesPatch) => settingsService.updateNotificationPreferences(patch),
  })

  /** The position each switch shows while its PATCH runs. */
  const moving = ref<Partial<Record<NotificationKind, boolean>>>({})
  const error = ref<string | null>(null)

  const rows = computed<PreferenceRow[]>(() => {
    const byKind = new Map((preferences.data.value ?? []).map((item) => [item.kind, item]))
    return NOTIFICATION_PREFERENCE_ORDER.flatMap((kind) => {
      const item = byKind.get(kind)
      if (!item) return []
      const saving = moving.value[kind] !== undefined
      return [{ kind, mandatory: item.mandatory, saving, enabled: item.mandatory || (moving.value[kind] ?? item.enabled) }]
    })
  })

  async function toggle(kind: NotificationKind, enabled: boolean): Promise<void> {
    const row = rows.value.find((item) => item.kind === kind)
    if (!row || row.mandatory || row.saving) return
    error.value = null
    moving.value = { ...moving.value, [kind]: enabled }
    try {
      const saved = await mutation.mutateAsync({ [kind]: enabled })
      queryClient.setQueryData(settingsKeys.notificationPreferences(), saved)
    } catch {
      error.value = PREFERENCE_SAVE_ERROR
    } finally {
      const { [kind]: _done, ...rest } = moving.value
      moving.value = rest
    }
  }

  return { preferences, rows, toggle, error }
}
