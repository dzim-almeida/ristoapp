// Routes of the inventory module, children of the MainLayout (NAV-01 §10.1)
import { Box, Package, ScanLine } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const INVENTORY_OVERVIEW_ROUTE_NAME = 'estoque-visao-geral'
export const GROUPS_ROUTE_NAME = 'estoque-grupos'
export const GROUP_DETAIL_ROUTE_NAME = 'estoque-grupo'
export const ADD_ITEM_ROUTE_NAME = 'estoque-insumo-novo'
export const IMPORT_ITEMS_ROUTE_NAME = 'estoque-importar-insumos'
export const ITEM_DETAIL_ROUTE_NAME = 'estoque-insumo'
export const BASE_UNIT_CHANGE_ROUTE_NAME = 'estoque-insumo-unidade-base'

/** "Ler etiqueta" of the device menu (Operational 10 D4): a page that opens the dialog. */
export const DEVICE_LABEL_READING_ROUTE_NAME = 'dispositivo-ler-etiqueta'
/** "Insumos" of the device menu (Operational 13 §6): the items without stock, with the loss of a raw item. */
export const DEVICE_ITEMS_ROUTE_NAME = 'dispositivo-insumos'

/** The inventory on the shared device, children of /dispositivo (Operational 10 §5, Operational 13 §6). */
export const inventoryDeviceRoutes: RouteRecordRaw[] = [
  {
    path: 'ler-etiqueta', // relative: child of /dispositivo
    name: DEVICE_LABEL_READING_ROUTE_NAME,
    component: () => import('./device/DeviceLabelReadingView.vue'),
    // First of the device menu, before Produções (10), as the A01
    meta: { device: true, public: true, title: 'Ler etiqueta', nav: { icon: ScanLine, order: 5 } },
  },
  {
    path: 'insumos', // relative: child of /dispositivo
    name: DEVICE_ITEMS_ROUTE_NAME,
    component: () => import('./device/DeviceItemsView.vue'),
    // After Lotes e Validade (15), before Fichas Técnicas (30), with no Movimentações (decision 159)
    meta: { device: true, public: true, title: 'Insumos', nav: { icon: Package, order: 17 } },
  },
]

const estoqueRoute: RouteRecordRaw = {
    path: 'estoque', // relative: child of the MainLayout
    // Named parent with the sidebar item: it stays active in every page below it
    // (/estoque/grupos, /estoque/insumos/...), like Configurações (Team 04 §5.1).
    // Links to { name: 'estoque' } keep working through the redirect (Inventory 05 D2)
    name: 'estoque',
    redirect: { name: INVENTORY_OVERVIEW_ROUTE_NAME },
    // The cook sees Estoque with name, unit and category only (Inventory 41, decision 159): the
    // screens switch to query mode by role. The base unit change keeps its own roles
    meta: { title: 'Estoque', nav: { icon: Box, order: 20 }, roles: ['admin', 'stockist', 'cook'] },
    children: [
      // No title: the breadcrumb stays "Início › Estoque"
      { path: '', name: INVENTORY_OVERVIEW_ROUTE_NAME, component: () => import('./views/InventoryView.vue') },
      {
        // Unnamed parent: the breadcrumb links its path, and the detail reads "Início › Estoque › Grupos › Grupo".
        // Everyone who sees Estoque reads the groups; only the admin writes (Inventory 48, decision 15)
        path: 'grupos',
        meta: { title: 'Grupos', roles: ['admin', 'stockist', 'cook'] },
        children: [
          { path: '', name: GROUPS_ROUTE_NAME, component: () => import('./views/GroupsView.vue') },
          {
            path: ':groupId',
            name: GROUP_DETAIL_ROUTE_NAME,
            component: () => import('./views/GroupDetailView.vue'),
            props: true,
            // Static title: the navigation contract reads no dynamic title (Inventory 48 D5)
            meta: { title: 'Grupo' },
          },
        ],
      },
      {
        // Before insumos/:itemId (Inventory 08)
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
}

/**
 * The routes of Estoque. `extraChildren` hang under 'estoque' (router.ts hands over the supplier routes of the
 * purchasing feature, Purchasing 01 revision 1), as createSettingsRoutes does for the settings pages.
 */
export function createInventoryRoutes(extraChildren: RouteRecordRaw[] = []): RouteRecordRaw[] {
  return [
    {
      ...estoqueRoute,
      children: [...(estoqueRoute.children ?? []), ...extraChildren],
    },
  ]
}

export const inventoryRoutes: RouteRecordRaw[] = createInventoryRoutes()
