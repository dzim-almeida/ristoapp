// Routes of the settings module, children of the MainLayout (NAV-01 §10.1).
// Configurações is a parent route: its pages come from other features and are
// joined by router.ts, so settings imports nothing from them (Team 04 §5.1).
import { Settings } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export function createSettingsRoutes(pages: RouteRecordRaw[]): RouteRecordRaw[] {
  return [
    {
      path: 'configuracoes', // relative: child of the MainLayout
      name: 'configuracoes',
      // While the team is the only page; a page index takes its place later
      redirect: { name: 'equipe' },
      // roles on the parent applies to every page below (Spec 12 §4)
      meta: { title: 'Configurações', nav: { icon: Settings, order: 60 }, roles: ['admin'] },
      children: pages,
    },
  ]
}
