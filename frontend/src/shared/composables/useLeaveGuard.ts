import { useEventListener } from '@vueuse/core'
import { ref } from 'vue'
import { onBeforeRouteLeave, useRouter } from 'vue-router'

/** The session ended: there is nobody to answer. */
const LOGIN_ROUTE_NAME = 'login'

/**
 * Asks before leaving a screen with work not saved: any way out opens the confirmation, and closing
 * the tab shows the browser's own warning (Stock-Count 66).
 */
export function useLeaveGuard(isDirty: () => boolean) {
  const router = useRouter()
  const confirmOpen = ref(false)
  let target: string | null = null
  let allowed = false

  onBeforeRouteLeave((to) => {
    if (allowed || to.name === LOGIN_ROUTE_NAME || !isDirty()) return true
    target = to.fullPath
    confirmOpen.value = true
    return false
  })

  useEventListener(window, 'beforeunload', (event: BeforeUnloadEvent) => {
    if (!allowed && isDirty()) event.preventDefault()
  })

  /** Leaves anyway, to the page the person had asked for. */
  function leave(): void {
    confirmOpen.value = false
    if (target === null) return
    allowed = true
    void router.push(target)
  }

  /** Before the redirect of a finished action: nothing is left to lose. */
  function allowNextLeave(): void {
    allowed = true
  }

  return { confirmOpen, leave, allowNextLeave }
}
