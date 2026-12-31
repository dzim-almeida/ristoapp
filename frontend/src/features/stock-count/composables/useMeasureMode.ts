import { until } from '@vueuse/core'
import { computed, ref, watch, type Ref } from 'vue'
import { useRoute, useRouter, type RouteLocationRaw } from 'vue-router'

import { MEASURE_MODE, SAVE_SETTLE_MS } from '../constants'
import type { SaveTracker } from './useSaveTracker'
import { useHandheld } from './useScreen'

/** Waits, for a little while, for the saves on their way. */
export async function settle(tracker: SaveTracker): Promise<void> {
  if (tracker.pending.value) await until(tracker.pending).toBe(false, { timeout: SAVE_SETTLE_MS })
}

/**
 * The measure mode in the address (Stock-Count 70 §5): `?modo=medicao` over the list of the group, so the back button
 * of the phone returns to the list and a reload stays in the mode. `available`: the person can measure this group.
 */
export function useMeasureMode(available: Ref<boolean>) {
  const route = useRoute()
  const router = useRouter()
  const handheld = useHandheld()

  const switching = ref(false)
  const wanted = computed(() => route.query.modo === MEASURE_MODE || switching.value)
  const active = ref(false)
  // Once open it stays: turning the phone may leave the limits, and a group sent by someone else needs its own words
  watch(
    [wanted, handheld, available],
    () => {
      active.value = wanted.value && (active.value || (handheld.value && available.value))
    },
    { immediate: true, flush: 'sync' },
  )
  /** The way in, only on a phone and in a group to measure. */
  const offered = computed(() => handheld.value && available.value)
  /** The person came back from the mode: the focus returns to the way in. */
  const returned = ref(false)
  watch(active, (isActive) => (returned.value = !isActive))

  const withoutMode = () => {
    const query = { ...route.query }
    delete query.modo
    return { path: route.path, query }
  }
  const enter = () => router.push({ path: route.path, query: { ...route.query, modo: MEASURE_MODE } })
  /** Back to the list: the one right before in the history, or in the place of the mode after a reload elsewhere. */
  async function exit(): Promise<void> {
    const list = router.resolve(withoutMode())
    if (router.options.history.state.back === list.fullPath) router.back()
    else await router.replace(list)
  }
  /** Another group in the mode, with its own list under it: the back button never lands on the group before. */
  async function openGroup(list: RouteLocationRaw): Promise<void> {
    switching.value = true
    try {
      if (await router.replace(list)) return
      await router.push({ path: route.path, query: { modo: MEASURE_MODE } })
    } finally {
      switching.value = false
    }
  }

  return { active, offered, returned, enter, exit, openGroup }
}
