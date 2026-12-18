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

/** Dashboard route. "Início" in the breadcrumb leads to it (confirmed by NAV-01). */
export const HOME_ROUTE_NAME = 'painel'

/**
 * Logout route, defined by the auth feature (UI-03 revision 3). The name lives here
 * because shared/ must not import from features/.
 */
export const LOGOUT_ROUTE_NAME = 'logout'

/**
 * List of suppliers (Purchasing 01, revision 1). The name lives here because the Estoque overview links
 * to it and the inventory feature does not import the purchasing one (frontend rule §3.3).
 */
export const SUPPLIERS_ROUTE_NAME = 'estoque-fornecedores'

/** Home of the shared device: "Início" in its breadcrumb leads to it (UI 13, NAV-02). */
export const DEVICE_HOME_ROUTE_NAME = 'dispositivo'
