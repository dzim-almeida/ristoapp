// Routes of the settings module, children of the MainLayout (NAV-01 §10.1).
// Configurações is a parent route: its pages come from other features and are
// joined by router.ts, so settings imports nothing from them (Team 04 §5.1).
// Each page belongs to a group and declares its own roles (NAV-03 §3, D3).
import { Settings } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

import { SETTINGS_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'
import { NOTIFICATIONS_ROUTE_NAME } from '@/shared/layout/MainLayout/useUnreadNotifications'

import { SETTINGS_GROUPS, type SettingsGroup } from './constants'

declare module 'vue-router' {
  interface RouteMeta {
    /** Group of a settings page (NAV-03 §3): its tabs are the pages of the same group. */
    settingsGroup?: SettingsGroup
    /** Position of the page among the tabs of its group, ascending. */
    settingsOrder?: number
    /** false: the page shows no tabs (the team, decision 3). */
    settingsTabs?: false
    /** Line below the page title. */
    description?: string
  }
}

/** The group label goes into the meta of the page, where the shared breadcrumb reads it (NAV-03 §5). */
function withBreadcrumbGroup(page: RouteRecordRaw): RouteRecordRaw {
  const group = page.meta?.settingsGroup
  if (!group) return page
  return { ...page, meta: { ...page.meta, breadcrumbGroup: SETTINGS_GROUPS[group].label } } as RouteRecordRaw
}

/** The pages of the settings feature itself (Settings 05 §3); the others come from router.ts. */
const ownPages: RouteRecordRaw[] = [
  {
    path: 'aparencia',
    name: 'aparencia',
    component: () => import('./views/AppearanceView.vue'),
    meta: {
      title: 'Aparência',
      description: 'Escolha o tema que acompanha sua conta em outros dispositivos.',
      settingsGroup: 'preferences',
      settingsOrder: 1,
    },
  },
  {
    path: 'notificacoes',
    name: 'preferencias-notificacao',
    component: () => import('./views/NotificationPreferencesView.vue'),
    meta: {
      title: 'Notificações',
      description:
        'Escolha quais alertas você quer receber. Os alertas chegam pela Central de Notificações, no sino do cabeçalho.',
      // The cook gets no notifications (decision 38)
      roles: ['admin', 'stockist'],
      settingsGroup: 'preferences',
      settingsOrder: 2,
    },
  },
  {
    path: 'estacao',
    name: 'impressora-dispositivo',
    component: () => import('./views/StationView.vue'),
    meta: {
      title: 'Impressora e dispositivo',
      description: 'Configure a impressora e as preferências deste dispositivo.',
      settingsGroup: 'station',
      settingsOrder: 1,
    },
  },
  {
    path: 'empresa',
    name: 'dados-empresa',
    component: () => import('./views/CompanyView.vue'),
    meta: {
      title: 'Dados da Empresa',
      description: 'Mantenha os dados cadastrais do restaurante atualizados.',
      roles: ['admin'],
      settingsGroup: 'restaurant',
      settingsOrder: 1,
    },
  },
  {
    path: 'parametros',
    name: 'parametros-operacionais',
    component: () => import('./views/ParametersView.vue'),
    meta: {
      title: 'Parâmetros Operacionais',
      description: 'Defina metas de custo, markup e alertas de validade.',
      roles: ['admin'],
      settingsGroup: 'restaurant',
      settingsOrder: 2,
    },
  },
]

export function createSettingsRoutes(pages: RouteRecordRaw[]): RouteRecordRaw[] {
  return [
    {
      // No name: "configuracoes" is the index route, so a link to it renders the home page.
      // No roles: open to every signed-in user; each page declares its own (NAV-03 D3)
      path: 'configuracoes', // relative: child of the MainLayout
      component: () => import('./views/SettingsLayout.vue'),
      meta: { title: 'Configurações', nav: { icon: Settings, order: 60 } },
      children: [
        // The home page: the account summary and the cards of each group (Settings 04)
        { path: '', name: SETTINGS_ROUTE_NAME, component: () => import('./views/SettingsHomeView.vue') },
        ...[...ownPages, ...pages].map(withBreadcrumbGroup),
      ],
    },
  ]
}

/** The notification center, opened by the bell (Settings 06 §3): outside Configurações, not in the menu. */
export const notificationRoutes: RouteRecordRaw[] = [
  {
    path: 'notificacoes', // relative: child of the MainLayout
    name: NOTIFICATIONS_ROUTE_NAME,
    component: () => import('./views/NotificationCenterView.vue'),
    meta: { title: 'Notificações', roles: ['admin', 'stockist'] },
  },
]
