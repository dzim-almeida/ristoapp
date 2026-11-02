// Routes of the production module, children of the MainLayout (Production 04 §5)
import { CookingPot } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const PRODUCTION_ROUTE_NAME = 'producao'
export const PRODUCTION_OVERVIEW_ROUTE_NAME = 'producao-visao-geral'
export const NEW_PRODUCTION_ROUTE_NAME = 'producao-nova'
// The stock and the movements link to an order by this name, written as text (D1)
export const ORDER_ROUTE_NAME = 'producao-ordem'

export const productionRoutes: RouteRecordRaw[] = [
  {
    path: 'producao', // relative: child of the MainLayout
    // Named parent with the sidebar item: it stays active in every page below it
    name: PRODUCTION_ROUTE_NAME,
    redirect: { name: PRODUCTION_OVERVIEW_ROUTE_NAME },
    // Between Fichas Técnicas (25) and Movimentações (30), as the Figma sidebar (decision 29). No
    // roles: every role opens, completes and cancels orders (decision 17)
    meta: { title: 'Produções', nav: { icon: CookingPot, order: 27 } },
    children: [
      // No title: the breadcrumb stays "Início › Produções"
      { path: '', name: PRODUCTION_OVERVIEW_ROUTE_NAME, component: () => import('./views/ProductionView.vue') },
      {
        // Before ':orderId'
        path: 'nova',
        name: NEW_PRODUCTION_ROUTE_NAME,
        component: () => import('./views/NewProductionView.vue'),
        meta: { title: 'Nova Produção' },
      },
      {
        // Static title: the navigation reads meta.title
        path: ':orderId',
        name: ORDER_ROUTE_NAME,
        component: () => import('./views/OrderDetailView.vue'),
        props: true,
        meta: { title: 'Ordem de Produção' },
      },
    ],
  },
]
