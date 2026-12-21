import { ref } from 'vue'
import { onBeforeRouteLeave, useRouter, type RouteLocationRaw } from 'vue-router'
import { onBeforeUnmount, onMounted } from 'vue'

/**
 * Asks before leaving a form with changes (Purchasing 02 §8.4): the route guard opens a confirmation, and
 * `beforeunload` covers closing the tab (the browser's own text). The edit form reuses it.
 */
export function useLeaveGuard(isDirty: () => boolean) {
  const router = useRouter()
  const confirmOpen = ref(false)
  const pendingRoute = ref<RouteLocationRaw | null>(null)
  let allowed = false

  onBeforeRouteLeave((to) => {
    if (allowed || !isDirty()) return true
    pendingRoute.value = to.fullPath
    confirmOpen.value = true
    return false
  })

  function beforeUnload(event: BeforeUnloadEvent): void {
    if (!allowed && isDirty()) event.preventDefault()
  }
  onMounted(() => window.addEventListener('beforeunload', beforeUnload))
  onBeforeUnmount(() => window.removeEventListener('beforeunload', beforeUnload))

  /** Closes the confirmation and stays on the form. */
  function stay(): void {
    confirmOpen.value = false
    pendingRoute.value = null
  }

  /** Leaves anyway, to the page the user was going to. */
  function leave(): void {
    allowed = true
    confirmOpen.value = false
    const target = pendingRoute.value
    pendingRoute.value = null
    if (target) void router.push(target)
  }

  /** Before the push of a successful save: the form is no longer "dirty". */
  function allowNextLeave(): void {
    allowed = true
  }

  return { confirmOpen, stay, leave, allowNextLeave }
}
