// Routes of the inventory module, children of the MainLayout (NAV-01 §10.1)
import { Box } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const inventoryRoutes: RouteRecordRaw[] = [
  {
    path: 'estoque', // relative: child of the MainLayout
    name: 'estoque',
    component: () => import('./views/InventoryView.vue'),
    meta: { title: 'Estoque', nav: { icon: Box, order: 20 } },
  },
]
