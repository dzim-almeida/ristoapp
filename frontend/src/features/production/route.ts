// Routes of the production module, children of the MainLayout (Production 04 §5)
import { CookingPot } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const PRODUCTION_ROUTE_NAME = 'producao'
export const PRODUCTION_OVERVIEW_ROUTE_NAME = 'producao-visao-geral'
export const NEW_PRODUCTION_ROUTE_NAME = 'producao-nova'
// The stock and the movements link to an order by this name, written as text (D1)
export const ORDER_ROUTE_NAME = 'producao-ordem'
// Lots (Production 08 §5); the stock opens a lot by this name, written as text
export const LOTS_ROUTE_NAME = 'producao-lotes'
export const LOT_ROUTE_NAME = 'producao-lote'
export const SEPARATION_ROUTE_NAME = 'producao-separacao'
/** The link printed in the QR of a label (decision 79). */
export const LOT_QR_ROUTE_NAME = 'lote-qr'

/** Production on the shared device, children of /dispositivo (NAV-02; filled by Production 19). */
export const productionDeviceRoutes: RouteRecordRaw[] = []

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
        // Before ':orderId'; every role separates (Production 09 §5)
        path: 'separacao',
        name: SEPARATION_ROUTE_NAME,
        component: () => import('./views/SeparationView.vue'),
        meta: { title: 'Separação' },
      },
      {
        // Before ':orderId'. Unnamed parent: the breadcrumb links its path
        path: 'lotes',
        meta: { title: 'Lotes e Validade' },
        children: [
          { path: '', name: LOTS_ROUTE_NAME, component: () => import('./views/LotsView.vue') },
          {
            path: ':lotId',
            name: LOT_ROUTE_NAME,
            component: () => import('./views/LotDetailView.vue'),
            props: true,
            meta: { title: 'Lote' },
          },
        ],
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
  {
    // The QR link: short for the label, the lot inside Produções. The portion and quantity stay in
    // the query; without a session the auth guard sends to the login and back here (decision 79)
    path: 'l/:lotId',
    name: LOT_QR_ROUTE_NAME,
    redirect: (to) => ({ name: LOT_ROUTE_NAME, params: { lotId: to.params.lotId }, query: to.query }),
  },
]
