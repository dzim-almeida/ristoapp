// Composition point: creates the router and joins the routes of each feature.
// The auth guard is installed in main.ts, after Pinia (Spec 12 §5.1).
import { createRouter, createWebHistory } from 'vue-router'

import { authRoutes } from '@/features/auth/route'
import type { Role } from '@/features/auth/types'

declare module 'vue-router' {
  interface RouteMeta {
    /** Route open without login. */
    public?: boolean
    /** Route only for who is NOT logged in (login, registration). Implies public. */
    guestOnly?: boolean
    /** Allowed roles. Absent = any logged-in user. Applies to child routes. */
    roles?: Role[]
    /** Browser tab title. */
    title?: string
  }
}

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    ...authRoutes,
    {
      path: '/',
      name: 'home',
      // PROVISÓRIO: swap for the inventory home screen once it exists (Spec 12 §8.5)
      component: () => import('@/features/auth/views/SessionPreviewView.vue'),
      meta: { title: 'Início' },
    },
    // Unknown routes go home; the guard decides the rest
    { path: '/:pathMatch(.*)*', redirect: { name: 'home' } },
  ],
  scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 },
})

export default router
