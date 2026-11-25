// Routes of the stock-count module, children of the MainLayout (Stock-Count 07 §5)
import { ClipboardList } from '@lucide/vue'
import type { NavigationGuard, RouteRecordRaw } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'

import { OVERVIEW_ROUTE_NAME, STOCK_COUNT_ROUTE_NAME } from './constants'

/**
 * Admin-only screens (groups and routines, Stock-Count 08 and 09). The app guard adds up the roles
 * of every matched record, so a child with roles ['admin'] inside this parent would still let the
 * stockist in (D3): the stockist goes back to the overview instead.
 */
export const requireAdmin: NavigationGuard = () => useAuthStore().hasRole('admin') || { name: OVERVIEW_ROUTE_NAME }

/**
 * Admin and stockist (decision 13): the cook does not see the item and is stopped by URL. Each
 * screen enters as a child of /contagem through its own spec (D1).
 */
export const stockCountRoutes: RouteRecordRaw[] = [
  {
    path: 'contagem', // relative: child of the MainLayout
    name: STOCK_COUNT_ROUTE_NAME,
    redirect: { name: OVERVIEW_ROUTE_NAME },
    meta: { title: 'Contagem', nav: { icon: ClipboardList, order: 40 }, roles: ['admin', 'stockist'] },
    children: [{ path: '', name: OVERVIEW_ROUTE_NAME, component: () => import('./views/StockCountView.vue') }],
  },
]
