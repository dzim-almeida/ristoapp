// Routes of the movements module, children of the MainLayout (NAV-01 §10.1)
import { ArrowLeftRight } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const DEVICE_MOVEMENTS_ROUTE_NAME = 'dispositivo-movimentacoes'

/** The movements of the kitchen on the shared device, child of /dispositivo (Operational 10 §5). */
export const movementsDeviceRoutes: RouteRecordRaw[] = [
  {
    path: 'movimentacoes', // relative: child of /dispositivo
    name: DEVICE_MOVEMENTS_ROUTE_NAME,
    component: () => import('./device/DeviceMovementsView.vue'),
    // After Lotes e Validade (15), before Fichas Técnicas (30), as the A01
    meta: { device: true, public: true, title: 'Movimentações', nav: { icon: ArrowLeftRight, order: 20 } },
  },
]

export const movementsRoutes: RouteRecordRaw[] = [
  {
    path: 'movimentacoes', // relative: child of the MainLayout
    name: 'movimentacoes',
    component: () => import('./views/MovementsView.vue'),
    // The cook does not see movements (decision 32, Transactions 21 §6): out of the menu, forbidden by URL
    meta: { title: 'Movimentações', nav: { icon: ArrowLeftRight, order: 30 }, roles: ['admin', 'stockist'] },
  },
]
