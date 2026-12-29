// Routes of the purchasing module, children of the MainLayout (NAV-01 §10.1)
import { ShoppingCart } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const SUPPLIERS_ROUTE_NAME = 'compras-fornecedores' // moved from shared/layout (Purchasing 14 D3)
export const SUPPLIER_NEW_ROUTE_NAME = 'compras-fornecedor-novo'
export const SUPPLIER_EDIT_ROUTE_NAME = 'compras-fornecedor'

// Purchase lists: the routes are added by Purchasing 15 (list, detail) and 16 (new, edit)
export const PURCHASE_LISTS_ROUTE_NAME = 'compras-listas'
export const PURCHASE_LIST_NEW_ROUTE_NAME = 'compras-listas-nova'
export const PURCHASE_LIST_ROUTE_NAME = 'compras-listas-lista' // the detail
export const PURCHASE_LIST_EDIT_ROUTE_NAME = 'compras-listas-editar'

/** Suppliers (Wave 1 screens), children of 'compras' since Wave 3 (design decision 8). */
const supplierChildren: RouteRecordRaw = {
  // Unnamed parent: the breadcrumb links its path ("Início › Compras › Fornecedores › Cadastrar fornecedor").
  // No `roles` here: the parent 'compras' already restricts to admin and stockist (the guard sums the matched roles)
  path: 'fornecedores',
  meta: { title: 'Fornecedores' },
  children: [
    { path: '', name: SUPPLIERS_ROUTE_NAME, component: () => import('./views/SuppliersView.vue') },
    // Before ':supplierId' (Purchasing 03)
    {
      path: 'novo',
      name: SUPPLIER_NEW_ROUTE_NAME,
      component: () => import('./views/SupplierCreateView.vue'),
      meta: { title: 'Cadastrar fornecedor' },
    },
    {
      path: ':supplierId',
      name: SUPPLIER_EDIT_ROUTE_NAME,
      component: () => import('./views/SupplierEditView.vue'),
      props: true,
      // Static title: the navigation contract reads no dynamic title (Inventory 48 D5)
      meta: { title: 'Fornecedor' },
    },
  ],
}

export const PURCHASES_ROUTE_NAME = 'compras' // the parent: menu item and breadcrumb level
export const PURCHASES_LIST_ROUTE_NAME = 'compras-lista'
export const PURCHASE_NEW_ROUTE_NAME = 'compras-nova'
export const PURCHASE_ROUTE_NAME = 'compras-compra' // draft (Purchasing 06) and the other situations (08)

/** Compras (Wave 2): admin and stockist only (decision 3); the cook has no menu item and is stopped by URL. */
export const purchasingRoutes: RouteRecordRaw[] = [
  {
    path: 'compras', // relative: child of the MainLayout
    name: PURCHASES_ROUTE_NAME,
    redirect: { name: PURCHASES_LIST_ROUTE_NAME },
    meta: { title: 'Compras', nav: { icon: ShoppingCart, order: 50 }, roles: ['admin', 'stockist'] },
    children: [
      { path: '', name: PURCHASES_LIST_ROUTE_NAME, component: () => import('./views/PurchasesView.vue') },
      supplierChildren, // static segments before ':purchaseId'
      {
        // Unnamed parent: "Início › Compras › Listas de compra" (a parent with children, so each level has a breadcrumb)
        path: 'listas',
        meta: { title: 'Listas de compra' },
        children: [
          { path: '', name: PURCHASE_LISTS_ROUTE_NAME, component: () => import('./views/PurchaseListsView.vue') },
          // before ':listId' (the static segment wins)
          {
            path: 'nova',
            name: PURCHASE_LIST_NEW_ROUTE_NAME,
            component: () => import('./views/PurchaseListFormView.vue'),
            meta: { title: 'Nova lista' },
          },
          {
            // Unnamed parent: the edit route is its child ("… › Lista de compra › Editar")
            path: ':listId',
            meta: { title: 'Lista de compra' }, // static (Inventory 48 D5)
            children: [
              { path: '', name: PURCHASE_LIST_ROUTE_NAME, component: () => import('./views/PurchaseListView.vue'), props: true },
              {
                path: 'editar',
                name: PURCHASE_LIST_EDIT_ROUTE_NAME,
                component: () => import('./views/PurchaseListFormView.vue'),
                props: true, // listId comes from the param of the parent
                meta: { title: 'Editar' },
              },
            ],
          },
        ],
      },
      // 'nova' before ':purchaseId' (the static segment wins). One view for both: it picks the screen by the situation (Purchasing 06 D4)
      {
        path: 'nova',
        name: PURCHASE_NEW_ROUTE_NAME,
        component: () => import('./views/PurchaseView.vue'),
        meta: { title: 'Nova compra' },
      },
      {
        path: ':purchaseId',
        name: PURCHASE_ROUTE_NAME,
        component: () => import('./views/PurchaseView.vue'),
        props: true,
        // Static title: the navigation contract reads no dynamic title (Inventory 48 D5)
        meta: { title: 'Compra' },
      },
    ],
  },
]

/** The old addresses (Wave 1 bookmarks), children of 'estoque' (router.ts hands them to createInventoryRoutes): they keep the query. */
export const supplierRedirectRoutes: RouteRecordRaw[] = [
  { path: 'fornecedores', redirect: (to) => ({ name: SUPPLIERS_ROUTE_NAME, query: to.query }) },
  { path: 'fornecedores/novo', redirect: (to) => ({ name: SUPPLIER_NEW_ROUTE_NAME, query: to.query }) },
  {
    path: 'fornecedores/:supplierId',
    redirect: (to) => ({ name: SUPPLIER_EDIT_ROUTE_NAME, params: { supplierId: to.params.supplierId }, query: to.query }),
  },
]
