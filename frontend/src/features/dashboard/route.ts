// Routes of the dashboard module, children of the MainLayout (NAV-01 §10.1)
import { LayoutGrid } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

import { HOME_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

export const dashboardRoutes: RouteRecordRaw[] = [
  {
    path: 'painel', // relative: child of the MainLayout
    name: HOME_ROUTE_NAME, // 'painel'
    component: () => import('./views/DashboardView.vue'),
    meta: { title: 'Painel', nav: { icon: LayoutGrid, order: 10 }, roles: ['admin'] }, // admin only (NAV-03)
  },
]
