// Navigation contract (UI-03 §10.7): the sidebar and the breadcrumb have no list of
// their own; they read the meta of the routes. NAV-01 creates the routes.
import type { Component } from 'vue'

declare module 'vue-router' {
  interface RouteMeta {
    /** Page name: breadcrumb, title on phones and label of the sidebar item. */
    title?: string
    /** Present = the route shows in the sidebar. */
    /** Present = the route shows in the user menu ("Minha conta", Operational 07). */
    accountMenu?: {
      icon: Component
      order: number
    }
    /** Route of the shared device (NAV-02): it shows only in the DeviceLayout menu. */
    device?: boolean
    nav?: {
      icon: Component
      /** Position in the sidebar, ascending. */
      order: number
      /** Shorter text for the sidebar when the title does not fit it (the title stays in the breadcrumb). */
      label?: string
    }
  }
}

/**
 * Dashboard route: the admin's home. "Início" in the breadcrumb leads to it (NAV-01), and the
 * auth guard sends the other roles on to their own home (NAV-03).
 */
export const HOME_ROUTE_NAME = 'painel'

/** The stockist's home (NAV-03): the parent route redirects to the stock overview. */
export const STOCK_HOME_ROUTE_NAME = 'estoque'

/** The cook's home (NAV-03): the parent route redirects to the production overview. */
export const PRODUCTION_HOME_ROUTE_NAME = 'producao'

/** Home of each role (NAV-03). Unknown or no role falls back to the dashboard, which decides. */
export function homeRouteNameFor(role: string | null): string {
  if (role === 'stockist') return STOCK_HOME_ROUTE_NAME
  if (role === 'cook') return PRODUCTION_HOME_ROUTE_NAME
  return HOME_ROUTE_NAME
}

/**
 * Logout route, defined by the auth feature (UI-03 revision 3). The name lives here
 * because shared/ must not import from features/.
 */
export const LOGOUT_ROUTE_NAME = 'logout'

/** Home of the shared device: "Início" in its breadcrumb leads to it (UI 13, NAV-02). */
export const DEVICE_HOME_ROUTE_NAME = 'dispositivo'
