// Navigation contract (UI-03 §10.7): the sidebar and the breadcrumb have no list of
// their own; they read the meta of the routes. NAV-01 creates the routes.
import type { Component } from 'vue'

declare module 'vue-router' {
  interface RouteMeta {
    /** Page name: breadcrumb, title on phones and label of the sidebar item. */
    title?: string
    /** Present = the route shows in the sidebar. */
    nav?: {
      icon: Component
      /** Position in the sidebar, ascending. */
      order: number
    }
  }
}

/** Dashboard route. "Início" in the breadcrumb leads to it (confirmed by NAV-01). */
export const HOME_ROUTE_NAME = 'painel'

/**
 * Logout route, defined by the auth feature (UI-03 revision 3). The name lives here
 * because shared/ must not import from features/.
 */
export const LOGOUT_ROUTE_NAME = 'logout'
