// Routes of the inventory module, children of the MainLayout (NAV-01 §10.1)
import { Box } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const INVENTORY_OVERVIEW_ROUTE_NAME = 'estoque-visao-geral'
export const CATEGORIES_ROUTE_NAME = 'estoque-categorias'
export const ADD_ITEM_ROUTE_NAME = 'estoque-insumo-novo'
export const IMPORT_ITEMS_ROUTE_NAME = 'estoque-importar-insumos'
export const ITEM_DETAIL_ROUTE_NAME = 'estoque-insumo'
export const BASE_UNIT_CHANGE_ROUTE_NAME = 'estoque-insumo-unidade-base'

export const inventoryRoutes: RouteRecordRaw[] = [
  {
    path: 'estoque', // relative: child of the MainLayout
    // Named parent with the sidebar item: it stays active in every page below it
    // (/estoque/categorias, /estoque/insumos/...), like Configurações (Team 04 §5.1).
    // Links to { name: 'estoque' } keep working through the redirect (Inventory 05 D2)
    name: 'estoque',
    redirect: { name: INVENTORY_OVERVIEW_ROUTE_NAME },
    meta: { title: 'Estoque', nav: { icon: Box, order: 20 } },
    children: [
      // No title: the breadcrumb stays "Início › Estoque"; no roles: every role opens it
      { path: '', name: INVENTORY_OVERVIEW_ROUTE_NAME, component: () => import('./views/InventoryView.vue') },
      {
        // Only admins manage categories (decision 16); the guard shows "access denied" to the others
        path: 'categorias',
        name: CATEGORIES_ROUTE_NAME,
        component: () => import('./views/CategoriesView.vue'),
        meta: { title: 'Categorias', roles: ['admin'] },
      },
      {
        // Before insumos/:itemId (Inventory 08); cooks only read (decision 16)
        path: 'insumos/novo',
        name: ADD_ITEM_ROUTE_NAME,
        component: () => import('./views/AddItemView.vue'),
        meta: { title: 'Novo Insumo', roles: ['admin', 'stockist'] },
      },
      {
        path: 'insumos/importar',
        name: IMPORT_ITEMS_ROUTE_NAME,
        component: () => import('./views/ImportItemsView.vue'),
        meta: { title: 'Importar insumos', roles: ['admin', 'stockist'] },
      },
      {
        // Every role opens it; the cook reads only (Inventory 08 §5). No dynamic title: the
        // navigation contract reads a static meta.title (D1)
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
