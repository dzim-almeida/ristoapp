// Routes of the production module, children of the MainLayout (Production 04 §5)
import { CookingPot, Tag } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const PRODUCTION_ROUTE_NAME = 'producao'
export const PRODUCTION_OVERVIEW_ROUTE_NAME = 'producao-visao-geral'
export const NEW_PRODUCTION_ROUTE_NAME = 'producao-nova'
// The stock and the movements link to an order by this name, written as text (D1)
export const ORDER_ROUTE_NAME = 'producao-ordem'
// Lots (Production 08 §5); the stock opens a lot by this name, written as text
export const LOTS_ROUTE_NAME = 'producao-lotes'
export const LOT_ROUTE_NAME = 'producao-lote'
/** The link printed in the QR of a label (decision 79). */
export const LOT_QR_ROUTE_NAME = 'lote-qr'

// --- shared device (Production 19) ---------------------------------------------------------------

/** The device name of each app route: the same name with the "dispositivo-" prefix. */
export const deviceRouteName = (name: string) => `dispositivo-${name}`
/** The home of the device (router.ts redirects /dispositivo here). */
export const DEVICE_PRODUCTION_HOME_ROUTE_NAME = deviceRouteName(PRODUCTION_OVERVIEW_ROUTE_NAME)

/** The menu item "Lotes e Validade" of the device (Operational 10 D5). */
export const DEVICE_LOTS_NAV_ROUTE_NAME = 'dispositivo-lotes-e-validade'

const device = { device: true, public: true }

/**
 * Production on the shared device, children of /dispositivo (NAV-02, Production 19): the views of
 * the app, read and written through the device client. No QR route: the label opens the app.
 */
export const productionDeviceRoutes: RouteRecordRaw[] = [
  {
    path: 'producao', // relative: child of /dispositivo
    name: deviceRouteName(PRODUCTION_ROUTE_NAME),
    redirect: { name: deviceRouteName(PRODUCTION_OVERVIEW_ROUTE_NAME) },
    // First of the device sidebar, before Fichas Técnicas (30)
    meta: { ...device, title: 'Produções', nav: { icon: CookingPot, order: 10 } },
    children: [
      { path: '', name: deviceRouteName(PRODUCTION_OVERVIEW_ROUTE_NAME), component: () => import('./views/ProductionView.vue'), meta: device },
      {
        path: 'nova',
        name: deviceRouteName(NEW_PRODUCTION_ROUTE_NAME),
        component: () => import('./views/NewProductionView.vue'),
        meta: { ...device, title: 'Nova Produção' },
      },
      {
        path: ':orderId',
        name: deviceRouteName(ORDER_ROUTE_NAME),
        component: () => import('./views/OrderDetailView.vue'),
        props: true,
        meta: { ...device, title: 'Ordem de Produção' },
      },
    ],
  },
  {
    // Its own item of the device menu since Operational 10 (D5): /dispositivo/lotes, same names
    path: 'lotes',
    // Named parent with the menu item, as Produções: it stays active in the lot page
    name: DEVICE_LOTS_NAV_ROUTE_NAME,
    redirect: { name: deviceRouteName(LOTS_ROUTE_NAME) },
    meta: { ...device, title: 'Lotes e Validade', nav: { icon: Tag, order: 15 } },
    children: [
      { path: '', name: deviceRouteName(LOTS_ROUTE_NAME), component: () => import('./views/LotsView.vue'), meta: device },
      {
        path: ':lotId',
        name: deviceRouteName(LOT_ROUTE_NAME),
        component: () => import('./views/LotDetailView.vue'),
        props: true,
        meta: { ...device, title: 'Lote' },
      },
    ],
  },
]

export const productionRoutes: RouteRecordRaw[] = [
  {
    path: 'producao', // relative: child of the MainLayout
    // Named parent with the sidebar item: it stays active in every page below it
    name: PRODUCTION_ROUTE_NAME,
    redirect: { name: PRODUCTION_OVERVIEW_ROUTE_NAME },
    // Between Fichas Técnicas (25) and Movimentações (30), as the Figma sidebar (decision 29). No
    // roles here: every role reads the orders and the lots; the cook has no write action (decision 159)
    meta: { title: 'Produções', nav: { icon: CookingPot, order: 27 } },
    children: [
      // No title: the breadcrumb stays "Início › Produções"
      { path: '', name: PRODUCTION_OVERVIEW_ROUTE_NAME, component: () => import('./views/ProductionView.vue') },
      {
        // Before ':orderId'
        path: 'nova',
        name: NEW_PRODUCTION_ROUTE_NAME,
        component: () => import('./views/NewProductionView.vue'),
        // Opening an order is a write: the cook only consults (decision 159, Production 23 §6)
        meta: { title: 'Nova Produção', roles: ['admin', 'stockist'] },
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
