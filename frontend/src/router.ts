// Composition point: joins the routes of each feature under the MainLayout and
// creates the router. The auth guard is installed in main.ts, after Pinia (Spec 12 §5.1).
import {
  createRouter,
  isNavigationFailure,
  type LocationQuery,
  type Router,
  type RouterHistory,
  type RouteRecordRaw,
  type RouterScrollBehavior,
} from 'vue-router'

import { ACCOUNT_PASSWORD_ROUTE_NAME } from '@/features/auth/constants'
import { authAccountRoutes, authRoutes } from '@/features/auth/route'
import type { Role } from '@/features/auth/types'
import { dashboardRoutes } from '@/features/dashboard/route'
import { createInventoryRoutes, inventoryDeviceRoutes } from '@/features/inventory/route'
import { movementsRoutes } from '@/features/movements/route'
import {
  operationalAccountRoutes,
  operationalDeviceRoutes,
  operationalSettingsRoutes,
} from '@/features/operational/route'
import { DEVICE_PRODUCTION_HOME_ROUTE_NAME, productionDeviceRoutes, productionRoutes } from '@/features/production/route'
import { purchasingRoutes, supplierRedirectRoutes } from '@/features/purchasing/route'
import { recipesDeviceRoutes, recipesRoutes } from '@/features/recipes/route'
import { salesRoutes } from '@/features/sales/route'
import { createSettingsRoutes } from '@/features/settings/route'
import { stockCountRoutes } from '@/features/stock-count/route'
import { teamRoutes } from '@/features/team/route'
import { DEVICE_HOME_ROUTE_NAME, HOME_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

declare module 'vue-router' {
  interface RouteMeta {
    /** Route open without login. */
    public?: boolean
    /** Route only for who is NOT logged in (login, registration). Implies public. */
    guestOnly?: boolean
    /** Allowed roles. Absent = any logged-in user. Applies to child routes. */
    roles?: Role[]
    /** Page name: tab title, breadcrumb and sidebar label (UI-03 §10.7). */
    title?: string
    /**
     * Route of the shared device (NAV-02): no user session, the device guard of the operational
     * feature decides. Device routes also carry `public`, so the auth guard asks for no login.
     */
    device?: boolean
    /** A filter in the query (anything but `pagina`) keeps the position of this screen (NAV-01, Revisão 8). */
    keepScrollOnFilter?: boolean
  }
}

export const NOT_FOUND_ROUTE_NAME = 'nao-encontrada'

/** "Minha conta", in the user menu: each feature adds its pages (Auth 20 §6.1). */
const accountRoute: RouteRecordRaw = {
  path: 'minha-conta',
  meta: { title: 'Minha conta' },
  // Every role has the password page; "Meu PIN" is only for cooks
  redirect: { name: ACCOUNT_PASSWORD_ROUTE_NAME },
  children: [...authAccountRoutes, ...operationalAccountRoutes],
}

/**
 * Signed-in area (NAV-01 §10.2): the MainLayout with one child route per module.
 * Protected by the auth guard like every route without `public`/`guestOnly` (Spec 12).
 * Each module declares its own routes; this file only joins them (NAV-01 R2).
 */
const appShellRoute: RouteRecordRaw = {
  path: '/',
  component: () => import('@/shared/layout/MainLayout/MainLayout.vue'),
  children: [
    // Never shown: the auth guard sends each role to its home (NAV-03)
    { path: '', name: HOME_ROUTE_NAME, component: { render: () => null } },
    ...dashboardRoutes,
    ...createInventoryRoutes(supplierRedirectRoutes),
    ...recipesRoutes,
    ...productionRoutes,
    ...movementsRoutes,
    ...salesRoutes,
    ...stockCountRoutes,
    ...purchasingRoutes,
    ...createSettingsRoutes([...teamRoutes, ...operationalSettingsRoutes]),
    accountRoute,
    {
      path: ':pathMatch(.*)*',
      name: NOT_FOUND_ROUTE_NAME,
      component: () => import('@/shared/layout/MainLayout/NotFoundView.vue'),
      meta: { title: 'Página não encontrada' },
    },
  ],
}

/**
 * Area of the shared device (NAV-02): the DeviceLayout with the routes each feature declares for
 * the device. Before the signed-in area: its not-found must not catch /dispositivo/*.
 */
const deviceShellRoute: RouteRecordRaw = {
  path: '/dispositivo',
  name: DEVICE_HOME_ROUTE_NAME,
  component: () => import('@/shared/layout/DeviceLayout/DeviceLayout.vue'),
  // The home of the device is its production overview (Production 19); only /dispositivo itself
  redirect: { name: DEVICE_PRODUCTION_HOME_ROUTE_NAME },
  meta: { device: true, public: true },
  // The menu order comes from meta.nav: Ler etiqueta, Produções, Lotes e Validade, Movimentações,
  // Fichas Técnicas (Operational 10 §5)
  children: [
    ...inventoryDeviceRoutes,
    ...productionDeviceRoutes,
    ...recipesDeviceRoutes,
    // An unknown device address stays in the device area
    { path: ':pathMatch(.*)*', redirect: { name: DEVICE_HOME_ROUTE_NAME } },
  ],
}

// Public routes first: the not-found route of the signed-in area must not catch /login nor the device
export const routes: RouteRecordRaw[] = [...authRoutes, ...operationalDeviceRoutes, deviceShellRoute, appShellRoute]

/** Something in the query other than the page changed: a filter, a tab or a search. */
function filterChanged(to: LocationQuery, from: LocationQuery): boolean {
  const keys = new Set([...Object.keys(to), ...Object.keys(from)])
  keys.delete('pagina')
  return [...keys].some((key) => String(to[key]) !== String(from[key]))
}

/**
 * Back/forward keeps the position; an anchor scrolls to it; a filter of a screen that asks for it
 * (`keepScrollOnFilter`) does not scroll; anything else starts at the top.
 */
export const scrollBehavior: RouterScrollBehavior = (to, from, savedPosition) => {
  if (savedPosition) return savedPosition
  if (to.hash) return { el: to.hash }
  if (to.meta.keepScrollOnFilter && to.path === from.path && filterChanged(to.query, from.query)) return false
  return { top: 0 }
}

/** "{title} · RistoApp", or only "RistoApp" (NAV-01 D7). */
export function tabTitle(title: string | undefined): string {
  return title ? `${title} · RistoApp` : 'RistoApp'
}

// --- Page file missing after a deploy (NAV-01 R6) -------------------------------------

export const CHUNK_RELOAD_KEY = 'ristoapp:chunk-reload'

const CHUNK_ERROR_MESSAGES = [
  'Failed to fetch dynamically imported module',
  'Importing a module script failed',
  'error loading dynamically imported module',
]

function isChunkLoadError(error: unknown): boolean {
  if (!(error instanceof Error)) return false
  return error.name === 'ChunkLoadError' || CHUNK_ERROR_MESSAGES.some((text) => error.message.includes(text))
}

/** Marks the reload; false when it was already done (or there is no storage). */
function claimReload(): boolean {
  try {
    if (sessionStorage.getItem(CHUNK_RELOAD_KEY)) return false
    sessionStorage.setItem(CHUNK_RELOAD_KEY, '1')
    return true
  } catch {
    return false
  }
}

function releaseReload(): void {
  try {
    sessionStorage.removeItem(CHUNK_RELOAD_KEY)
  } catch {
    // No storage: nothing was marked
  }
}

export interface AppRouterOptions {
  /** Loads an address from the server; tests replace it (jsdom cannot navigate). */
  reload?: (path: string) => void
}

/**
 * Creates the application router. main.ts passes the browser history; tests and
 * stories pass a memory history and get the same routes and behavior.
 */
export function createAppRouter(
  history: RouterHistory,
  { reload = (path) => window.location.assign(path) }: AppRouterOptions = {},
): Router {
  const router = createRouter({ history, routes, scrollBehavior })

  // The most specific title: to.meta merges the meta of to.matched
  router.afterEach((to, _from, failure) => {
    if (isNavigationFailure(failure)) return
    document.title = tabTitle(to.meta.title)
    // A page loaded: a future deploy may use the one reload again
    releaseReload()
  })

  // Whoever has the app open during a deploy may ask for a file that no longer
  // exists: the click "does nothing". Reload once; the key prevents a loop
  router.onError((error, to) => {
    if (isChunkLoadError(error) && claimReload()) reload(to.fullPath)
  })

  return router
}
