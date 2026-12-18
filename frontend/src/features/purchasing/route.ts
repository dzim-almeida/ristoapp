// Routes of the purchasing module, children of the MainLayout (NAV-01 §10.1)
import { ShoppingCart } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

import { SUPPLIERS_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

export const SUPPLIER_NEW_ROUTE_NAME = 'estoque-fornecedor-novo'
export const SUPPLIER_EDIT_ROUTE_NAME = 'estoque-fornecedor'
// SUPPLIERS_ROUTE_NAME ('estoque-fornecedores') lives in shared/layout/MainLayout/navigation.ts

/** Children of 'estoque' (router.ts hands them to createInventoryRoutes). Until Wave 3 they live under Estoque. */
export const supplierRoutes: RouteRecordRaw[] = [
  {
    // Unnamed parent: the breadcrumb links its path ("Início › Estoque › Fornecedores › Cadastrar fornecedor").
    // Narrower than 'estoque' (which the cook also sees): admin and stockist only (decision 3)
    path: 'fornecedores',
    meta: { title: 'Fornecedores', roles: ['admin', 'stockist'] },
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
  },
]

export const purchasingRoutes: RouteRecordRaw[] = [
  {
    path: 'compras', // relative: child of the MainLayout
    name: 'compras',
    component: () => import('./views/PurchasingView.vue'),
    meta: { title: 'Compras', nav: { icon: ShoppingCart, order: 50 } },
  },
]
