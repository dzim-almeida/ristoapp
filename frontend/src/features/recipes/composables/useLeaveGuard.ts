import { useEventListener } from '@vueuse/core'
import { ref, type Ref } from 'vue'
import { onBeforeRouteLeave, useRouter } from 'vue-router'

/** The session ended: there is nobody to answer (the name belongs to auth; features do not import each other). */
const LOGIN_ROUTE_NAME = 'login'

/**
 * Asks before leaving a form with changes (Tech-spec 37 §6.5): any way out of the page opens the
 * confirmation, and closing the tab shows the browser's own warning.
 */
export function useLeaveGuard(dirty: Ref<boolean>) {
  const router = useRouter()
  const confirmOpen = ref(false)
  let target: string | null = null
  let allowed = false

  onBeforeRouteLeave((to) => {
    if (allowed || !dirty.value || to.name === LOGIN_ROUTE_NAME) return true
    target = to.fullPath
    confirmOpen.value = true
    return false
  })

  useEventListener(window, 'beforeunload', (event: BeforeUnloadEvent) => {
    if (dirty.value) event.preventDefault()
  })

  /** "Descartar": on to the page the person had asked for. */
  function discard(): void {
    confirmOpen.value = false
    if (target === null) return
    allowed = true
    void router.push(target)
  }

  return { confirmOpen, discard }
}
