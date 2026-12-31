// Routes of the dashboard module, children of the MainLayout (NAV-01 §10.1)
import { LayoutGrid } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const dashboardRoutes: RouteRecordRaw[] = [
  {
    path: 'painel', // relative: child of the MainLayout
    name: 'painel',
    component: () => import('./views/DashboardView.vue'),
    // The API answers the admin only (NAV-03)
    meta: { title: 'Painel', roles: ['admin'], nav: { icon: LayoutGrid, order: 10 } },
  },
]
