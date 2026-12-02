import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useUnreadNotifications } from '@/shared/layout/MainLayout/useUnreadNotifications'

import { settingsKeys } from '../constants'
import { readNotificationQuery, toNotificationQuery } from '../schemas/notifications.schema'
import { settingsService } from '../service'
import type { NotificationFilter } from '../types'

/**
 * The notification center (Settings 06 §4.2): the filter and the page live in the URL, the
 * counts of the filters come from the same summary as the bell (one query, one cache).
 */
export function useNotifications() {
  const route = useRoute()
  const router = useRouter()
  const state = computed(() => readNotificationQuery(route.query))

  const list = useQuery({
    queryKey: computed(() => settingsKeys.notificationList(state.value.filter, state.value.page)),
    queryFn: () => settingsService.listNotifications(state.value.filter, state.value.page),
    // Changing the filter or the page keeps the old list until the new one arrives
    placeholderData: keepPreviousData,
  })
  const { summary } = useUnreadNotifications()

  // replace: a filter is not a new page of the history (as the team filters)
  return {
    filter: computed(() => state.value.filter),
    page: computed(() => state.value.page),
    list,
    summary,
    setFilter: (filter: NotificationFilter) => router.replace({ query: toNotificationQuery(filter, 1) }),
    setPage: (page: number) => router.replace({ query: toNotificationQuery(state.value.filter, page) }),
  }
}
