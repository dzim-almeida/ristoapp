// Routes of the settings module, children of the MainLayout (NAV-01 §10.1).
// Configurações is a parent route: its pages come from other features and are
// joined by router.ts, so settings imports nothing from them (Team 04 §5.1).
import { Settings } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

/** A tab of Configurações: the title of the page and the route it opens. */
export interface SettingsTab {
  label: string
  name: string
  /** Full path of the page: the tab stays active in the pages below it. */
  path: string
}

declare module 'vue-router' {
  interface RouteMeta {
    /** Tabs of the settings pages, on the parent route (Operational 06). */
    settingsTabs?: SettingsTab[]
  }
}

/** The route a page opens: its own name, or the name of its empty child (as the team). */
function landingName(page: RouteRecordRaw): string | undefined {
  if (typeof page.name === 'string') return page.name
  const index = page.children?.find((child) => child.path === '')
  return typeof index?.name === 'string' ? index.name : undefined
}

export function createSettingsRoutes(pages: RouteRecordRaw[]): RouteRecordRaw[] {
  const settingsTabs = pages.flatMap((page): SettingsTab[] => {
    const name = landingName(page)
    return name && page.meta?.title ? [{ label: page.meta.title, name, path: `/configuracoes/${page.path}` }] : []
  })
  return [
    {
      path: 'configuracoes', // relative: child of the MainLayout
      name: 'configuracoes',
      // The tabs of the pages around them (Operational 06)
      component: () => import('./views/SettingsView.vue'),
      // The first page; a page index may take its place later
      redirect: { name: settingsTabs[0]?.name ?? 'equipe' },
      // roles on the parent applies to every page below (Spec 12 §4)
      meta: { title: 'Configurações', nav: { icon: Settings, order: 60 }, roles: ['admin'], settingsTabs },
      children: pages,
    },
  ]
}
