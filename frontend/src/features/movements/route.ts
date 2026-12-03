// Routes of the movements module, children of the MainLayout (NAV-01 §10.1)
import { ArrowLeftRight } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const MY_MOVEMENTS_ROUTE_NAME = 'minhas-movimentacoes'

export const movementsRoutes: RouteRecordRaw[] = [
  {
    path: 'movimentacoes', // relative: child of the MainLayout
    name: 'movimentacoes',
    component: () => import('./views/MovementsView.vue'),
    // The cook does not see movements (decision 32): out of the menu, forbidden by URL
    meta: { title: 'Movimentações', nav: { icon: ArrowLeftRight, order: 30 }, roles: ['admin', 'stockist'] },
  },
  {
    path: 'minhas-movimentacoes',
    name: MY_MOVEMENTS_ROUTE_NAME,
    component: () => import('./views/MyMovementsView.vue'),
    // The cook's place of Movimentações (count decision 126); the others get "Acesso negado" (D3)
    meta: { title: 'Minhas movimentações', nav: { icon: ArrowLeftRight, order: 30 }, roles: ['cook'] },
  },
]
