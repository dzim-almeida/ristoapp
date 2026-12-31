// Routes of the stock-count module, children of the MainLayout (Stock-Count 07 §5)
import { ClipboardList } from '@lucide/vue'
import type { NavigationGuard, RouteRecordRaw } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'

import {
  CMV_ROUTE_NAME,
  COOK_CARD_ROUTE_NAME,
  CYCLE_ROUTE_NAME,
  EXECUTION_ROUTE_NAME,
  MEASURE_ROUTE_NAME,
  MY_COUNTS_ROUTE_NAME,
  NEW_COUNT_ROUTE_NAME,
  OVERVIEW_ROUTE_NAME,
  REPORT_ROUTE_NAME,
  RESULT_ROUTE_NAME,
  REVIEW_ROUTE_NAME,
  STOCK_COUNT_ROUTE_NAME,
} from './constants'

const auth = () => useAuthStore()

/** The cook works only in his own cards (remodeling decision 190): any other screen sends him to them. */
export const requireMember: NavigationGuard = () => !auth().hasRole('cook') || { name: MY_COUNTS_ROUTE_NAME }

/**
 * Admin-only screens (review, report and CMV): the stockist goes back to the overview and the cook to his counts. Since
 * Inventory 34 every matched record must allow the role (`hasRequiredRoles`), so this stays a `beforeEnter` that leads
 * to a useful screen instead of the "Sem permissão" page.
 */
export const requireAdmin: NavigationGuard = () =>
  auth().hasRole('admin') || { name: auth().hasRole('cook') ? MY_COUNTS_ROUTE_NAME : OVERVIEW_ROUTE_NAME }

/** The cook's screens: admin and stockist have the overview and the progress instead. */
export const requireCook: NavigationGuard = () => auth().hasRole('cook') || { name: OVERVIEW_ROUTE_NAME }

/**
 * Admin and stockist work the whole module; the cook only his own cards (Stock-Count 57, decisions 190 and 200). Each
 * screen enters as a child of /contagem through its own spec (D1).
 */
export const stockCountRoutes: RouteRecordRaw[] = [
  {
    path: 'contagem', // relative: child of the MainLayout
    name: STOCK_COUNT_ROUTE_NAME,
    redirect: () => ({ name: auth().hasRole('cook') ? MY_COUNTS_ROUTE_NAME : OVERVIEW_ROUTE_NAME }),
    meta: { title: 'Contagem', nav: { icon: ClipboardList, order: 40 }, roles: ['admin', 'stockist', 'cook'] },
    children: [
      { path: '', name: OVERVIEW_ROUTE_NAME, component: () => import('./views/StockCountView.vue'), meta: { keepScrollOnFilter: true }, beforeEnter: requireMember },
      // Static titles: the breadcrumb reads only meta.title (Stock-Count 07 D2)
      { path: 'nova', name: NEW_COUNT_ROUTE_NAME, component: () => import('./views/NewCountView.vue'), meta: { title: 'Nova Contagem' }, beforeEnter: requireMember },
      // Progress and measurement (Stock-Count 10): admin and stockist; who measures is the API's rule
      {
        path: 'execucoes/:executionId',
        name: EXECUTION_ROUTE_NAME,
        component: () => import('./views/ExecutionProgressView.vue'),
        meta: { title: 'Progresso' },
        beforeEnter: requireMember,
      },
      {
        path: 'execucoes/:executionId/grupos/:groupId',
        name: MEASURE_ROUTE_NAME,
        component: () => import('./views/MeasureView.vue'),
        meta: { title: 'Medição', keepScrollOnFilter: true },
        beforeEnter: requireMember,
      },
      // The review of the admin (Stock-Count 11): the stockist sees the result after the submission
      {
        path: 'execucoes/:executionId/conferencia',
        name: REVIEW_ROUTE_NAME,
        component: () => import('./views/ReviewView.vue'),
        meta: { title: 'Conferência', keepScrollOnFilter: true },
        beforeEnter: requireAdmin,
      },
      // The result (Stock-Count 12): the admin of a completed count, the stockist from the submission on
      {
        path: 'execucoes/:executionId/resultado',
        name: RESULT_ROUTE_NAME,
        component: () => import('./views/ResultView.vue'),
        meta: { title: 'Resultado', keepScrollOnFilter: true },
        beforeEnter: requireMember,
      },
      // The report and the cycle CMV (Stock-Count 21 and 32): money, admin only (D4)
      {
        path: 'execucoes/:executionId/relatorio',
        name: REPORT_ROUTE_NAME,
        component: () => import('./views/CountReportView.vue'),
        meta: { title: 'Relatório da contagem', keepScrollOnFilter: true },
        beforeEnter: requireAdmin,
      },
      // The CMV by closed cycle (Stock-Count 24 and 32): money, admin only
      { path: 'cmv', name: CMV_ROUTE_NAME, component: () => import('./views/PeriodCmvView.vue'), meta: { title: 'CMV por período' }, beforeEnter: requireAdmin },
      { path: 'cmv/ciclos/:executionId', name: CYCLE_ROUTE_NAME, component: () => import('./views/CycleDetailView.vue'), meta: { title: 'Ciclo' }, beforeEnter: requireAdmin },
      // The cook's own screens (Stock-Count 57): his counts and one of his cards; the others go to the overview
      {
        path: 'minhas',
        name: MY_COUNTS_ROUTE_NAME,
        component: () => import('./views/CookCountsView.vue'),
        meta: { title: 'Minhas contagens' },
        beforeEnter: requireCook,
      },
      {
        path: 'minhas/:executionId/cartoes/:cardId',
        name: COOK_CARD_ROUTE_NAME,
        component: () => import('./views/CookCardView.vue'),
        meta: { title: 'Grupo da contagem', keepScrollOnFilter: true },
        beforeEnter: requireCook,
      },
    ],
  },
]
