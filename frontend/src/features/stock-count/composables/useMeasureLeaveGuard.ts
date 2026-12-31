import { useEventListener } from '@vueuse/core'
import { ref, type Ref } from 'vue'
import { onBeforeRouteLeave, onBeforeRouteUpdate, useRoute, useRouter, type RouteLocationNormalized } from 'vue-router'

import { MEASURE_MODE } from '../constants'
import { settle } from './useMeasureMode'
import type { SaveTracker } from './useSaveTracker'

export interface LeaveGuardOptions {
  /** The route param of the group: another one is another screen. */
  param: 'groupId' | 'cardId'
  /** The measure mode is open. */
  mode: Ref<boolean>
  /** Sends what is typed in the mode. */
  commit: () => void
  /** Nothing can be saved here any more, and the mode already said it. */
  lost: () => boolean
}

/**
 * Leaving with a measurement not saved asks first: the list as always (Stock-Count 10 and 41), and the measure mode
 * after sending what was typed and waiting a little for it (Stock-Count 70 §6.3).
 */
export function useMeasureLeaveGuard(tracker: SaveTracker, { param, mode, commit, lost }: LeaveGuardOptions) {
  const route = useRoute()
  const router = useRouter()
  const confirmLeave = ref(false)
  const target = ref<RouteLocationNormalized | null>(null)
  let leaving = false

  async function guard(to: RouteLocationNormalized): Promise<boolean> {
    if (leaving || (mode.value && lost())) return true
    if (mode.value) commit()
    if (mode.value || to.query.modo === MEASURE_MODE) await settle(tracker)
    if (!tracker.blocking.value) return true
    target.value = to
    confirmLeave.value = true
    return false
  }
  onBeforeRouteLeave(guard)
  // Another group, or in or out of the mode. A new tab or page of the same list (the query) does not ask
  onBeforeRouteUpdate((to, from) => to.params[param] !== from.params[param] || mode.value !== (to.query.modo === MEASURE_MODE) ? guard(to) : true)

  async function leave(): Promise<void> {
    const to = target.value
    confirmLeave.value = false
    if (!to) return
    leaving = true
    try {
      // The list under the mode takes its place; anywhere else is a new step
      await (to.path === route.path && mode.value ? router.replace(to.fullPath) : router.push(to.fullPath))
    } finally {
      leaving = false
    }
  }

  // Closing the tab or reloading: the browser asks with its own text
  useEventListener(window, 'beforeunload', (event: BeforeUnloadEvent) => {
    if (!tracker.blocking.value) return
    event.preventDefault()
    event.returnValue = ''
  })

  return { confirmLeave, leave }
}
