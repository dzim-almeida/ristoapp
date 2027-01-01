// Routes of the dashboard module, children of the MainLayout (NAV-01 §10.1)
import { LayoutGrid } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

import { ROUTES } from './constants'

/** The Painel and its "Ver todos" pages. The API answers the admin only (NAV-03). */
export const dashboardRoutes: RouteRecordRaw[] = [
  {
    path: 'painel', // relative: child of the MainLayout
    name: 'painel', // the parent: menu item and breadcrumb level
    redirect: { name: ROUTES.overview },
    meta: { title: 'Painel', roles: ['admin'], nav: { icon: LayoutGrid, order: 10 } },
    children: [
      { path: '', name: ROUTES.overview, component: () => import('./views/DashboardView.vue'), meta: { keepScrollOnFilter: true } },
      {
        path: 'insumos',
        name: ROUTES.allItems,
        component: () => import('./views/ItemsListView.vue'),
        meta: { title: 'Grupos e insumos', keepScrollOnFilter: true },
      },
      {
        path: 'pratos',
        name: ROUTES.allDishes,
        component: () => import('./views/DishesListView.vue'),
        meta: { title: 'Pratos', keepScrollOnFilter: true },
      },
      {
        path: 'precos',
        name: ROUTES.allPrices,
        component: () => import('./views/PricesListView.vue'),
        meta: { title: 'Preço dos insumos', keepScrollOnFilter: true },
      },
      {
        path: 'fornecedores',
        name: ROUTES.allSuppliers,
        component: () => import('./views/SuppliersListView.vue'),
        meta: { title: 'Fornecedores', keepScrollOnFilter: true },
      },
    ],
  },
]
