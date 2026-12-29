// Routes of the sales module, children of the MainLayout (Sales 10 §5)
import { Receipt } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

import {
  NEW_POSTING_ROUTE_NAME,
  NOTICE_QUERY,
  PAIRING_ROUTE_NAME,
  POSTING_ROUTE_NAME,
  REVIEW_ROUTE_NAME,
  SALES_HISTORY_ROUTE_NAME,
  SALES_ROUTE_NAME,
  SHORTFALLS_NOTICE,
  SHORTFALLS_ROUTE_NAME,
} from './constants'

/**
 * Only the admin posts sales (decision 33): the stockist and the cook do not see the item and are
 * stopped by URL; the roles of the parent apply to the children. Each screen enters as a child of
 * /vendas through its own spec (Sales 10 D1).
 */
export const salesRoutes: RouteRecordRaw[] = [
  {
    path: 'vendas', // relative: child of the MainLayout
    name: SALES_ROUTE_NAME,
    redirect: { name: SALES_HISTORY_ROUTE_NAME },
    // Between Movimentações (30) and Contagem (40)
    meta: { title: 'Vendas', nav: { icon: Receipt, order: 35 }, roles: ['admin'] },
    children: [
      { path: '', name: SALES_HISTORY_ROUTE_NAME, component: () => import('./views/SalesView.vue') },
      {
        path: 'novo',
        name: NEW_POSTING_ROUTE_NAME,
        component: () => import('./views/NewPostingView.vue'),
        meta: { title: 'Novo Lançamento' },
      },
      {
        path: 'novo/pareamento',
        name: PAIRING_ROUTE_NAME,
        component: () => import('./views/PairingView.vue'),
        meta: { title: 'Pareamento' },
      },
      {
        path: 'novo/conferencia',
        name: REVIEW_ROUTE_NAME,
        component: () => import('./views/ReviewView.vue'),
        meta: { title: 'Conferência' },
      },
      // The shortfalls are gone (Sales 21 D3): old links land on the history with a notice
      {
        path: 'divergencias',
        name: SHORTFALLS_ROUTE_NAME,
        redirect: { name: SALES_HISTORY_ROUTE_NAME, query: { [NOTICE_QUERY]: SHORTFALLS_NOTICE } },
      },
      // Static segments (novo, divergencias) win over the parameter
      {
        path: ':postingId',
        name: POSTING_ROUTE_NAME,
        component: () => import('./views/PostingDetailView.vue'),
        meta: { title: 'Lançamento' },
      },
    ],
  },
]
