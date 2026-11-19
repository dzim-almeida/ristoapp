// Routes of the sales module, children of the MainLayout (Sales 10 §5)
import { Receipt } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

import { SALES_ROUTE_NAME } from './constants'

/**
 * Only the admin posts sales (decision 33): the stockist and the cook do not see the item and are
 * stopped by URL. The next screens enter as children of /vendas through their own specs (D1).
 */
export const salesRoutes: RouteRecordRaw[] = [
  {
    path: 'vendas', // relative: child of the MainLayout
    name: SALES_ROUTE_NAME,
    component: () => import('./views/SalesView.vue'),
    // Between Movimentações (30) and Contagem (40)
    meta: { title: 'Vendas', nav: { icon: Receipt, order: 35 }, roles: ['admin'] },
  },
]
