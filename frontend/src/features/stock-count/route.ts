// Routes of the stock-count module, children of the MainLayout (NAV-01 §10.1)
import { ClipboardList } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const stockCountRoutes: RouteRecordRaw[] = [
  {
    path: 'contagem', // relative: child of the MainLayout
    name: 'contagem',
    component: () => import('./views/StockCountView.vue'),
    meta: { title: 'Contagem', nav: { icon: ClipboardList, order: 40 } },
  },
]
