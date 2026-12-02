// Routes of the auth feature and the authentication guard: both answer the same
// question (who may enter which route). Protected by default (Spec 12 §4).
import { ShieldCheck, UserRound } from '@lucide/vue'
import { watch } from 'vue'
import type { RouteLocationNormalized, RouteRecordRaw, Router } from 'vue-router'

import { HOME_ROUTE_NAME, LOGOUT_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

import { MY_PROFILE_ROUTE_NAME, PASSWORD_SECURITY_ROUTE_NAME } from './constants'
import { parseRedirect } from './schemas/redirect.schema'
import { useAuthStore } from './store'

/**
 * Pages of Configurações › Minha Conta, for every role (Auth 23 §3). router.ts joins them
 * in createSettingsRoutes, as the team's; Meu Perfil and Senha are also in the user menu
 * (decision 43), before "Configurações".
 */
export const accountSettingsRoutes: RouteRecordRaw[] = [
  {
    path: 'perfil',
    name: MY_PROFILE_ROUTE_NAME,
    component: () => import('./views/MyProfileView.vue'),
    meta: {
      title: 'Meu Perfil',
      description: 'Dados pessoais e informações do seu vínculo com o restaurante.',
      settingsGroup: 'account',
      settingsOrder: 1,
      accountMenu: { icon: UserRound, order: 10 },
    },
  },
  {
    path: 'senha',
    name: PASSWORD_SECURITY_ROUTE_NAME,
    component: () => import('./views/PasswordSecurityView.vue'),
    meta: {
      title: 'Senha e Segurança',
      description: 'Gerencie sua senha e consulte as opções de recuperação de acesso.',
      settingsGroup: 'account',
      settingsOrder: 2,
      accountMenu: { icon: ShieldCheck, order: 20 },
    },
  },
  {
    path: 'sessoes',
    name: 'sessoes-ativas',
    component: () => import('./views/ActiveSessionsView.vue'),
    meta: { title: 'Sessões Ativas', description: 'Confira os dispositivos conectados à sua conta.', settingsGroup: 'account', settingsOrder: 3 },
  },
  {
    path: 'termos',
    name: 'termos-privacidade',
    component: () => import('./views/TermsPrivacyView.vue'),
    meta: {
      title: 'Termos e Privacidade',
      description: 'Consulte os documentos e as versões aceitas na sua conta.',
      settingsGroup: 'account',
      settingsOrder: 4,
    },
  },
]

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
    // First access, or a new temporary password issued by the admin: same screen,
    // hence not "/primeiro-acesso" (Spec 15 §8.1)
    path: '/nova-senha',
    name: 'change-password',
    component: () => import('./views/ChangePasswordView.vue'),
    // guestOnly: a signed-in user goes to the dashboard before beforeEnter runs
    meta: { guestOnly: true, title: 'Crie sua senha' },
    beforeEnter: (to) => {
      const auth = useAuthStore()
      if (auth.hasValidPasswordChallenge()) return true
      // F5, a pasted link or an expired step: back to the login, the redirect untouched
      // (the login validates it)
      auth.clearPasswordChallenge()
      return { name: 'login', query: to.query.redirect ? { redirect: to.query.redirect } : {} }
    },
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

/** Login that brings the user back to `to`. The dashboard needs no redirect: it is already the default. */
function loginFor(to: RouteLocationNormalized) {
  return to.name === HOME_ROUTE_NAME ? { name: 'login' } : { name: 'login', query: { redirect: to.fullPath } }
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
    // The shared device never opens nor reads a user session (operational decision 34): no
    // refresh there, even when the browser still holds the cookie of a signed-in user
    if (to.matched.some((record) => record.meta.device)) return true
    const auth = useAuthStore()
    await auth.bootstrap()

    // No connection: App.vue shows the notice; the navigation goes on without deciding
    if (auth.bootstrapError === 'offline') return true

    if (isGuestOnly(to) && auth.isAuthenticated) {
      return parseRedirect(to.query.redirect) ?? { name: HOME_ROUTE_NAME }
    }

    if (!isPublic(to) && !auth.isAuthenticated) return loginFor(to)

    const roles = requiredRoles(to)
    if (roles.length > 0 && !auth.hasRole(...roles)) {
      return { name: 'forbidden', replace: true }
    }

    return true
  })

  // The tab title is set by the router (NAV-01 §10.7)
  router.afterEach(() => {
    pending = null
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
