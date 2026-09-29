import { inject, onScopeDispose, ref, watch, type InjectionKey, type Ref } from 'vue'
import { useRoute } from 'vue-router'

export interface SidebarContext {
  /** 1024 px or more: fixed sidebar. Below it: drawer. */
  isDesktop: Ref<boolean>
  /** Desktop sidebar collapsed to 72 px; kept in this browser. */
  collapsed: Ref<boolean>
  drawerOpen: Ref<boolean>
  /** Desktop: collapse or expand. Below 1024 px: open the drawer. */
  toggle: () => void
}

export const SIDEBAR_CONTEXT: InjectionKey<SidebarContext> = Symbol('Sidebar')
export const SIDEBAR_STORAGE_KEY = 'ristoapp:sidebar-collapsed'

const DESKTOP_QUERY = '(min-width: 64rem)'

// A device preference, not an account one (R6). Private browsing may forbid the
// storage: then the sidebar just starts expanded
function readCollapsed(): boolean {
  try {
    return localStorage.getItem(SIDEBAR_STORAGE_KEY) === 'true'
  } catch {
    return false
  }
}

function writeCollapsed(value: boolean): void {
  try {
    localStorage.setItem(SIDEBAR_STORAGE_KEY, String(value))
  } catch {
    // Not persisted; the preference still works until the page reloads
  }
}

/**
 * Layout state (UI-03 §10.13). Created once by the MainLayout and shared with
 * provide(SIDEBAR_CONTEXT); the parts read it with useSidebar().
 */
export function createSidebar(): SidebarContext {
  const route = useRoute()

  // No extra library to watch the screen size (R8)
  const media = typeof window.matchMedia === 'function' ? window.matchMedia(DESKTOP_QUERY) : null
  const isDesktop = ref(media?.matches ?? true)
  const collapsed = ref(readCollapsed())
  const drawerOpen = ref(false)

  const onChange = (event: { matches: boolean }) => (isDesktop.value = event.matches)
  media?.addEventListener('change', onChange)
  onScopeDispose(() => media?.removeEventListener('change', onChange))

  watch(collapsed, writeCollapsed)
  watch(isDesktop, (desktop) => {
    if (desktop) drawerOpen.value = false
  })
  // An item chosen in the drawer changes the route: the drawer closes
  watch(
    () => route.fullPath,
    () => (drawerOpen.value = false),
  )

  function toggle(): void {
    if (isDesktop.value) collapsed.value = !collapsed.value
    else drawerOpen.value = true
  }

  return { isDesktop, collapsed, drawerOpen, toggle }
}

export function useSidebar(): SidebarContext {
  const context = inject(SIDEBAR_CONTEXT, null)
  if (!context) throw new Error('useSidebar() needs the MainLayout (SIDEBAR_CONTEXT not provided)')
  return context
}
