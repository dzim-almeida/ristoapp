// Helpers of the stock-count tests: a session of a role and a router with the routes of the screens
// (the later specs register theirs; until then a test can register them to check the links).
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'

import {
  AD_HOC_ROUTE_NAME,
  EXECUTION_ROUTE_NAME,
  GROUP_EDIT_ROUTE_NAME,
  GROUP_NEW_ROUTE_NAME,
  GROUPS_ROUTE_NAME,
  MEASURE_ROUTE_NAME,
  OVERVIEW_ROUTE_NAME,
  RESULT_ROUTE_NAME,
  REVIEW_ROUTE_NAME,
  ROUTINE_EDIT_ROUTE_NAME,
  ROUTINE_NEW_ROUTE_NAME,
  ROUTINE_ROUTE_NAME,
} from '@/features/stock-count/constants'

export function signIn(role: Role): void {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
}

const empty = { render: () => null }

/** The routes of Stock-Count 08 to 12, as stubs. */
export const LATER_ROUTES: RouteRecordRaw[] = [
  { path: '/contagem/grupos', name: GROUPS_ROUTE_NAME, component: empty },
  { path: '/contagem/grupos/novo', name: GROUP_NEW_ROUTE_NAME, component: empty },
  { path: '/contagem/grupos/:groupId', name: GROUP_EDIT_ROUTE_NAME, component: empty },
  { path: '/contagem/avulsa', name: AD_HOC_ROUTE_NAME, component: empty },
  { path: '/contagem/rotinas/nova', name: ROUTINE_NEW_ROUTE_NAME, component: empty },
  { path: '/contagem/rotinas/:routineId', name: ROUTINE_ROUTE_NAME, component: empty },
  { path: '/contagem/rotinas/:routineId/editar', name: ROUTINE_EDIT_ROUTE_NAME, component: empty },
  { path: '/contagem/execucoes/:executionId', name: EXECUTION_ROUTE_NAME, component: empty },
  { path: '/contagem/execucoes/:executionId/grupos/:groupId', name: MEASURE_ROUTE_NAME, component: empty },
  { path: '/contagem/execucoes/:executionId/conferencia', name: REVIEW_ROUTE_NAME, component: empty },
  { path: '/contagem/execucoes/:executionId/resultado', name: RESULT_ROUTE_NAME, component: empty },
]

/** A router with the overview and, when asked, the screens of the later specs. */
export function testRouter(withLater = true) {
  return createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: empty }, ...(withLater ? LATER_ROUTES : [])],
  })
}

/** The widths of the responsive checks, for the Storybook viewport (Stock-Count 13). */
export const STORY_VIEWPORTS = {
  phone: { name: 'Celular 390 × 844', styles: { width: '390px', height: '844px' }, type: 'mobile' },
  tablet: { name: 'Tablet 768 × 1024', styles: { width: '768px', height: '1024px' }, type: 'tablet' },
}

/** The same story on a phone or a tablet. */
export function onViewport<Story extends object>(story: Story, value: keyof typeof STORY_VIEWPORTS): Story {
  return { ...story, globals: { viewport: { value, isRotated: false } } }
}
