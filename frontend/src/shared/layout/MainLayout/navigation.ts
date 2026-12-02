// Navigation contract (UI-03 §10.7): the sidebar and the breadcrumb have no list of
// their own; they read the meta of the routes. NAV-01 creates the routes.
import type { Component, InjectionKey, Ref } from 'vue'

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
    /**
     * A level of the breadcrumb before this route, as text only (NAV-03 §5): the group of a
     * settings page ("Início › Configurações › Restaurante › Equipe").
     */
    breadcrumbGroup?: string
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

/**
 * Home of Configurações, defined by the settings feature (NAV-03). The name lives here
 * because shared/ must not import from features/; the user menu links to it.
 */
export const SETTINGS_ROUTE_NAME = 'configuracoes'

/** Home of the shared device: "Início" in its breadcrumb leads to it (UI 13, NAV-02). */
export const DEVICE_HOME_ROUTE_NAME = 'dispositivo'

/**
 * Where a page puts its actions when a layout draws the page header (NAV-03 revision 2):
 * the selector of the place next to the title, or null when there is none. `PageActions` reads it.
 */
export const PAGE_ACTIONS_TARGET: InjectionKey<Readonly<Ref<string | null>>> = Symbol('PageActionsTarget')
