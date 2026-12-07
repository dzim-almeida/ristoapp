// Routes of the inventory module, children of the MainLayout (NAV-01 §10.1)
import { Box, ScanLine } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const INVENTORY_OVERVIEW_ROUTE_NAME = 'estoque-visao-geral'
export const CATEGORIES_ROUTE_NAME = 'estoque-categorias'
export const ADD_ITEM_ROUTE_NAME = 'estoque-insumo-novo'
export const ITEM_DETAIL_ROUTE_NAME = 'estoque-insumo'
export const BASE_UNIT_CHANGE_ROUTE_NAME = 'estoque-insumo-unidade-base'

/** "Ler etiqueta" of the device menu (Operational 10 D4): a page that opens the dialog. */
export const DEVICE_LABEL_READING_ROUTE_NAME = 'dispositivo-ler-etiqueta'

/** The label reading on the shared device, child of /dispositivo (Operational 10 §5). */
export const inventoryDeviceRoutes: RouteRecordRaw[] = [
  {
    path: 'ler-etiqueta', // relative: child of /dispositivo
    name: DEVICE_LABEL_READING_ROUTE_NAME,
    component: () => import('./device/DeviceLabelReadingView.vue'),
    // First of the device menu, before Produções (10), as the A01
    meta: { device: true, public: true, title: 'Ler etiqueta', nav: { icon: ScanLine, order: 5 } },
  },
]

export const inventoryRoutes: RouteRecordRaw[] = [
  {
    path: 'estoque', // relative: child of the MainLayout
    // Named parent with the sidebar item: it stays active in every page below it
    // (/estoque/categorias, /estoque/insumos/...), like Configurações (Team 04 §5.1).
    // Links to { name: 'estoque' } keep working through the redirect (Inventory 05 D2)
    name: 'estoque',
    redirect: { name: INVENTORY_OVERVIEW_ROUTE_NAME },
    // The cook sees Estoque with name, unit and category only (Inventory 41, decision 159): the
    // screens switch to query mode by role. Categories and the base unit change keep their own roles
    meta: { title: 'Estoque', nav: { icon: Box, order: 20 }, roles: ['admin', 'stockist', 'cook'] },
    children: [
      // No title: the breadcrumb stays "Início › Estoque"
      { path: '', name: INVENTORY_OVERVIEW_ROUTE_NAME, component: () => import('./views/InventoryView.vue') },
      {
        // Only admins manage categories (decision 16); the guard shows "access denied" to the others
        path: 'categorias',
        name: CATEGORIES_ROUTE_NAME,
        component: () => import('./views/CategoriesView.vue'),
        meta: { title: 'Categorias', roles: ['admin'] },
      },
      {
        // Before insumos/:itemId (Inventory 08)
        path: 'insumos/novo',
        name: ADD_ITEM_ROUTE_NAME,
        component: () => import('./views/AddItemView.vue'),
        meta: { title: 'Novo Insumo', roles: ['admin', 'stockist'] },
      },
      {
        // No dynamic title: the navigation contract reads a static meta.title (D1)
        path: 'insumos/:itemId',
        name: ITEM_DETAIL_ROUTE_NAME,
        component: () => import('./views/ItemDetailView.vue'),
        props: true,
        meta: { title: 'Insumo' },
      },
      {
        path: 'insumos/:itemId/unidade-base',
        name: BASE_UNIT_CHANGE_ROUTE_NAME,
        component: () => import('./views/BaseUnitChangeView.vue'),
        props: true,
        meta: { title: 'Trocar unidade base', roles: ['admin', 'stockist'] },
      },
    ],
  },
]
