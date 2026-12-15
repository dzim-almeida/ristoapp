// Routes of the stock-count module, children of the MainLayout (Stock-Count 07 §5)
import { ClipboardList } from '@lucide/vue'
import type { NavigationGuard, RouteRecordRaw } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'

import {
  AD_HOC_ROUTE_NAME,
  CMV_ROUTE_NAME,
  CYCLE_ROUTE_NAME,
  EXECUTION_ROUTE_NAME,
  GROUP_EDIT_ROUTE_NAME,
  GROUP_NEW_ROUTE_NAME,
  GROUPS_ROUTE_NAME,
  MEASURE_ROUTE_NAME,
  OVERVIEW_ROUTE_NAME,
  REPORT_ROUTE_NAME,
  RESULT_ROUTE_NAME,
  REVIEW_ROUTE_NAME,
  ROUTINE_EDIT_ROUTE_NAME,
  ROUTINE_NEW_ROUTE_NAME,
  ROUTINE_ROUTE_NAME,
  STOCK_COUNT_ROUTE_NAME,
} from './constants'

/**
 * Admin-only screens (groups and routines, Stock-Count 08 and 09). The app guard adds up the roles
 * of every matched record, so a child with roles ['admin'] inside this parent would still let the
 * stockist in (D3): the stockist goes back to the overview instead.
 */
export const requireAdmin: NavigationGuard = () => useAuthStore().hasRole('admin') || { name: OVERVIEW_ROUTE_NAME }

/**
 * Admin and stockist (decision 13): the cook does not see the item and is stopped by URL. Each
 * screen enters as a child of /contagem through its own spec (D1).
 */
export const stockCountRoutes: RouteRecordRaw[] = [
  {
    path: 'contagem', // relative: child of the MainLayout
    name: STOCK_COUNT_ROUTE_NAME,
    redirect: { name: OVERVIEW_ROUTE_NAME },
    meta: { title: 'Contagem', nav: { icon: ClipboardList, order: 40 }, roles: ['admin', 'stockist'] },
    children: [
      { path: '', name: OVERVIEW_ROUTE_NAME, component: () => import('./views/StockCountView.vue') },
      // Static titles: the breadcrumb reads only meta.title (Stock-Count 07 D2)
      { path: 'grupos', name: GROUPS_ROUTE_NAME, component: () => import('./views/GroupsView.vue'), meta: { title: 'Grupos de Insumos' } },
      // The static segment "novo" wins over the parameter
      {
        path: 'grupos/novo',
        name: GROUP_NEW_ROUTE_NAME,
        component: () => import('./views/GroupFormView.vue'),
        meta: { title: 'Criar Grupo' },
        beforeEnter: requireAdmin,
      },
      {
        path: 'grupos/:groupId',
        name: GROUP_EDIT_ROUTE_NAME,
        component: () => import('./views/GroupFormView.vue'),
        meta: { title: 'Editar Grupo' },
        beforeEnter: requireAdmin,
      },
      // Routines and the ad hoc count (Stock-Count 09); "nova" wins over the parameter
      {
        path: 'rotinas/nova',
        name: ROUTINE_NEW_ROUTE_NAME,
        component: () => import('./views/RoutineFormView.vue'),
        meta: { title: 'Nova Rotina' },
        beforeEnter: requireAdmin,
      },
      { path: 'rotinas/:routineId', name: ROUTINE_ROUTE_NAME, component: () => import('./views/RoutineDetailView.vue'), meta: { title: 'Rotina' } },
      {
        path: 'rotinas/:routineId/editar',
        name: ROUTINE_EDIT_ROUTE_NAME,
        component: () => import('./views/RoutineFormView.vue'),
        meta: { title: 'Editar Rotina' },
        beforeEnter: requireAdmin,
      },
      { path: 'avulsa', name: AD_HOC_ROUTE_NAME, component: () => import('./views/AdHocView.vue'), meta: { title: 'Contagem Avulsa' } },
      // Progress and measurement (Stock-Count 10): admin and stockist; who measures is the API's rule
      {
        path: 'execucoes/:executionId',
        name: EXECUTION_ROUTE_NAME,
        component: () => import('./views/ExecutionProgressView.vue'),
        meta: { title: 'Progresso' },
      },
      {
        path: 'execucoes/:executionId/grupos/:groupId',
        name: MEASURE_ROUTE_NAME,
        component: () => import('./views/MeasureView.vue'),
        meta: { title: 'Medição' },
      },
      // The review of the admin (Stock-Count 11): the stockist sees the result after the submission
      {
        path: 'execucoes/:executionId/conferencia',
        name: REVIEW_ROUTE_NAME,
        component: () => import('./views/ReviewView.vue'),
        meta: { title: 'Conferência' },
        beforeEnter: requireAdmin,
      },
      // The result (Stock-Count 12): the admin of a completed count, the stockist from the submission on
      {
        path: 'execucoes/:executionId/resultado',
        name: RESULT_ROUTE_NAME,
        component: () => import('./views/ResultView.vue'),
        meta: { title: 'Resultado' },
      },
      // The report and the cycle CMV (Stock-Count 21 and 32): money, admin only (D4)
      {
        path: 'execucoes/:executionId/relatorio',
        name: REPORT_ROUTE_NAME,
        component: () => import('./views/CountReportView.vue'),
        meta: { title: 'Relatório da contagem' },
        beforeEnter: requireAdmin,
      },
      // The CMV by closed cycle (Stock-Count 24 and 32): money, admin only
      { path: 'cmv', name: CMV_ROUTE_NAME, component: () => import('./views/PeriodCmvView.vue'), meta: { title: 'CMV por período' }, beforeEnter: requireAdmin },
      { path: 'cmv/ciclos/:executionId', name: CYCLE_ROUTE_NAME, component: () => import('./views/CycleDetailView.vue'), meta: { title: 'Ciclo' }, beforeEnter: requireAdmin },
    ],
  },
]
