// Routes of the auth feature and the authentication guard: both answer the same
// question (who may enter which route). Protected by default (Spec 12 §4).
import { watch } from 'vue'
import type { RouteLocationNormalized, RouteRecordRaw, Router } from 'vue-router'

import { LOGOUT_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

import { parseRedirect } from './schemas/redirect.schema'
import { useAuthStore } from './store'

export const authRoutes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('./views/LoginView.vue'),
    meta: { guestOnly: true, title: 'Entrar' },
  },
  {
    path: '/cadastro',
    name: 'register',
    component: () => import('./views/RegisterView.vue'),
    meta: { guestOnly: true, title: 'Cadastro' },
  },
  {
    path: '/acesso-negado',
    name: 'forbidden',
    component: () => import('./views/ForbiddenView.vue'),
    meta: { title: 'Acesso negado' },
  },
  {
    // "Sair" of the user menu (UI-03 revision 3). No screen: it ends the session and
    // goes to the login. Public, or opening it without a session would send the user
    // to the login with a redirect back here, and signing in would sign out again
    path: '/sair',
    name: LOGOUT_ROUTE_NAME,
    component: { render: () => null },
    meta: { public: true },
    beforeEnter: async () => {
      await useAuthStore().logout()
      return { name: 'login', replace: true }
    },
  },
]

// Guards read the meta of every route in the path: a parent's meta applies to its children
function isPublic(to: RouteLocationNormalized): boolean {
  return to.matched.some((record) => record.meta.public || record.meta.guestOnly)
}

function isGuestOnly(to: RouteLocationNormalized): boolean {
  return to.matched.some((record) => record.meta.guestOnly)
}

function requiredRoles(to: RouteLocationNormalized) {
  return to.matched.flatMap((record) => record.meta.roles ?? [])
}

/** Login that brings the user back to `to`. Home needs no redirect: "/" is already the default. */
function loginFor(to: RouteLocationNormalized) {
  return to.name === 'home' ? { name: 'login' } : { name: 'login', query: { redirect: to.fullPath } }
}

/**
 * Installs the guard. Needs an active Pinia and must run before the first
 * navigation (`app.use(router)`), see Spec 12 §9.1.
 *
 * The role check is a convenience: the backend enforces permissions (Spec 08).
 */
export function installAuthGuard(router: Router): void {
  // Navigation in progress, if any: the session watch below must not fight it
  let pending: RouteLocationNormalized | null = null

  router.beforeEach(async (to) => {
    pending = to
    const auth = useAuthStore()
    await auth.bootstrap()

    // No connection: App.vue shows the notice; the navigation goes on without deciding
    if (auth.bootstrapError === 'offline') return true

    if (isGuestOnly(to) && auth.isAuthenticated) {
      return parseRedirect(to.query.redirect) ?? { name: 'home' }
    }

    if (!isPublic(to) && !auth.isAuthenticated) return loginFor(to)

    const roles = requiredRoles(to)
    if (roles.length > 0 && !auth.hasRole(...roles)) {
      return { name: 'forbidden', replace: true }
    }

    return true
  })

  router.afterEach((to) => {
    pending = null
    const title = [...to.matched].reverse().find((record) => record.meta.title)?.meta.title
    document.title = title ? `${title} | RistoApp` : 'RistoApp'
  })

  // Session that drops after the navigation (refresh failed, logout in another tab).
  // Only authenticated → anonymous: the first check (unknown → anonymous) runs
  // before any route is resolved and is already decided by the guard above.
  // A navigation already heading to a public route (e.g. /sair, which ends the
  // session itself) is left alone: redirecting here would race with it and could
  // land on /login?redirect=<page the user just left>.
  const auth = useAuthStore()
  watch(
    () => auth.status,
    (status, previous) => {
      const current = router.currentRoute.value
      if (pending && isPublic(pending)) return
      if (previous === 'authenticated' && status === 'anonymous' && !isPublic(current)) {
        router.replace(loginFor(current))
      }
    },
  )
}
