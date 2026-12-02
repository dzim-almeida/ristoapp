import { computed, inject, type Component, type InjectionKey } from 'vue'
import { useRoute, useRouter, type RouteLocationRaw, type RouteRecordNormalized } from 'vue-router'

import type { BreadcrumbItem } from '@/shared/components'

import { HOME_ROUTE_NAME } from './navigation'
import { useCurrentUser } from './useCurrentUser'

export interface NavItem {
  name: string
  label: string
  icon: Component
  to: RouteLocationRaw
}

const HOME_LABEL = 'Início'

/**
 * Which routes a layout navigates (UI 13): the signed-in app (default) or the shared device.
 * The DeviceLayout provides the device scope; its parts are the MainLayout's own.
 */
export interface NavigationScope {
  /** true: only routes with meta.device; false: only routes without it. */
  device: boolean
  /** Route of "Início" in the breadcrumb. */
  homeName: string
}

export const NAVIGATION_SCOPE: InjectionKey<NavigationScope> = Symbol('NavigationScope')

const APP_SCOPE: NavigationScope = { device: false, homeName: HOME_ROUTE_NAME }

export function useNavigationScope(): NavigationScope {
  return inject(NAVIGATION_SCOPE, APP_SCOPE)
}

/**
 * Name a route opens: its own, or the one of its empty-path child. A parent without a name
 * renders its index route when linked by the child name (Configurações, NAV-03 §3).
 */
function landingName(record: RouteRecordNormalized): string | undefined {
  if (typeof record.name === 'string') return record.name
  const index = record.children.find((child) => child.path === '')
  return typeof index?.name === 'string' ? index.name : undefined
}

/** Sidebar items, active item, breadcrumb and page title, all from the route meta (UI-03 §10.8). */
export function useNavigation(scope: NavigationScope = useNavigationScope()) {
  const router = useRouter()
  const route = useRoute()
  const { accessRole } = useCurrentUser()
  const homeName = scope.homeName

  const items = computed<NavItem[]>(() =>
    router
      .getRoutes()
      .flatMap((record) => {
        const name = landingName(record)
        return record.meta.nav && name ? [{ record, nav: record.meta.nav, name }] : []
      })
      // The app and the device never share a menu (UI 13)
      .filter(({ record }) => Boolean(record.meta.device) === scope.device)
      // A route that declares roles shows only to them (Team 04 §5.3); without a
      // session, none. The backend still decides the permission
      .filter(({ record }) => !record.meta.roles || (accessRole.value !== null && (record.meta.roles as string[]).includes(accessRole.value)))
      .sort((a, b) => a.nav.order - b.nav.order)
      .map(({ record, nav, name }) => ({
        name,
        label: record.meta.title ?? name,
        icon: nav.icon,
        to: { name },
      })),
  )

  // From the most specific record to the most general: /estoque/itens/42 keeps "Estoque" active
  const activeName = computed(() => {
    const record = [...route.matched].reverse().find((item) => item.meta.nav)
    return record ? landingName(record) : undefined
  })

  const breadcrumb = computed<BreadcrumbItem[]>(() => {
    if (route.name === homeName) return [{ label: HOME_LABEL }]

    const titled = route.matched.filter((record) => record.meta.title)
    if (titled.length === 0) {
      if (import.meta.env.DEV) console.warn(`[navigation] route "${route.fullPath}" has no meta.title`)
      return [{ label: HOME_LABEL }]
    }

    return [
      { label: HOME_LABEL, to: { name: homeName } },
      ...titled.flatMap((record, index): BreadcrumbItem[] => {
        const label = record.meta.title!
        // The group of a settings page: a level without a page of its own, so no link (NAV-03 §5)
        const group: BreadcrumbItem[] = record.meta.breadcrumbGroup ? [{ label: record.meta.breadcrumbGroup }] : []
        if (index === titled.length - 1) return [...group, { label }]
        return [...group, { label, to: record.name ? { name: record.name } : record.path }]
      }),
    ]
  })

  const pageTitle = computed(() => breadcrumb.value[breadcrumb.value.length - 1]!.label)

  return { items, activeName, breadcrumb, pageTitle }
}
