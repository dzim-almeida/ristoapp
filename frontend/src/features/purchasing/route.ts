// Routes of the purchasing module, children of the MainLayout (NAV-01 §10.1)
import { ShoppingCart } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const purchasingRoutes: RouteRecordRaw[] = [
  {
    path: 'compras', // relative: child of the MainLayout
    name: 'compras',
    component: () => import('./views/PurchasingView.vue'),
    meta: { title: 'Compras', nav: { icon: ShoppingCart, order: 50 } },
  },
]
