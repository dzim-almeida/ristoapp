// Routes of the movements module, children of the MainLayout (NAV-01 §10.1). The shared device has
// no Movimentações: the cook does not see movements (Operational 13, decision 159).
import { ArrowLeftRight } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const movementsRoutes: RouteRecordRaw[] = [
  {
    path: 'movimentacoes', // relative: child of the MainLayout
    name: 'movimentacoes',
    component: () => import('./views/MovementsView.vue'),
    // The cook does not see movements (decision 32, Transactions 21 §6): out of the menu, forbidden by URL
    meta: { title: 'Movimentações', nav: { icon: ArrowLeftRight, order: 30 }, roles: ['admin', 'stockist'] },
  },
  {
    path: 'movimentacoes/importar',
    name: 'movimentacoes-importar',
    component: () => import('./views/ImportMovementsView.vue'),
    meta: { title: 'Importar movimentações', roles: ['admin', 'stockist'] },
  },
]
