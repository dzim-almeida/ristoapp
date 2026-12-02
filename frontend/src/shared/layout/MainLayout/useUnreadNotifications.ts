// Count of unread notifications for the bell of the header (Settings 06 §4.3). shared/ cannot
// import the settings feature, so the summary has its own schema here; the settings pages
// reuse this query (one cache) and invalidate NOTIFICATION_SUMMARY_KEY after a read.
import { useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'
import { z } from 'zod'

import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'

import { useCurrentUser } from './useCurrentUser'
import { useNavigationScope } from './useNavigation'

/** Route of the notification center (/notificacoes), declared by the settings feature. */
export const NOTIFICATIONS_ROUTE_NAME = 'notificacoes'

/** Only these roles get notifications (decision 38 of the settings agreement). */
export const NOTIFIED_ROLES: readonly string[] = ['admin', 'stockist']

export const NOTIFICATION_SUMMARY_KEY = ['notifications', 'summary'] as const

/** The bell asks again every minute, besides on entry and when the window gets the focus back. */
export const UNREAD_REFRESH_MS = 60_000

export const notificationSummarySchema = z.object({
  total: z.number().int(),
  unread: z.number().int(),
  read: z.number().int(),
})
export type NotificationSummary = z.infer<typeof notificationSummarySchema>

const summaryEnvelope = successEnvelope(notificationSummarySchema)

export async function fetchNotificationSummary(): Promise<NotificationSummary> {
  const { data } = await http.get<unknown>('/settings/notifications/summary')
  return summaryEnvelope.parse(data).data
}

/** The summary of the signed-in user; no request for the cook nor on the shared device. */
export function useUnreadNotifications() {
  const { accessRole } = useCurrentUser()
  const { device } = useNavigationScope()
  const notified = computed(() => !device && accessRole.value !== null && NOTIFIED_ROLES.includes(accessRole.value))

  const summary = useQuery({
    queryKey: NOTIFICATION_SUMMARY_KEY,
    queryFn: fetchNotificationSummary,
    enabled: notified,
    refetchInterval: UNREAD_REFRESH_MS,
    refetchOnWindowFocus: true,
  })

  return {
    notified,
    summary,
    /** 0 while it loads or when the read fails: the bell then shows no dot (§4.3). */
    unread: computed(() => (notified.value && !summary.isError.value ? (summary.data.value?.unread ?? 0) : 0)),
  }
}
