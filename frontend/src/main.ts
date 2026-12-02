import { VueQueryPlugin } from '@tanstack/vue-query'
import { createPinia } from 'pinia'
import { computed, createApp } from 'vue'
import { createWebHistory } from 'vue-router'

import App from './App.vue'
import { installAuthGuard } from './features/auth/route'
import { useAuthStore } from './features/auth/store'
import { installDeviceGuard } from './features/operational/route'
import { createAppRouter } from './router'
import { queryClient } from './shared/api/query-client'
import { configureSession } from './shared/api/session'
import { CURRENT_USER, toCurrentUser } from './shared/layout/MainLayout/useCurrentUser'
// Self-hosted fonts (no request to Google Fonts)
import '@fontsource-variable/inter'
import '@fontsource-variable/plus-jakarta-sans'
import '@fontsource-variable/playfair-display'
import './shared/assets/style.css'

const app = createApp(App)
const router = createAppRouter(createWebHistory(import.meta.env.BASE_URL))
const pinia = createPinia()

app.use(pinia)
app.use(VueQueryPlugin, { queryClient })

// The only place that connects shared/api to features/auth (session bridge).
// Configured before the router: the first navigation already calls the API.
const auth = useAuthStore(pinia)

configureSession({
  getAccessToken: () => auth.accessToken,
  refreshSession: () => auth.refresh(),
  // Only clears: the guard's watch sends the user to the login (Spec 12 §9.1)
  onSessionExpired: () => auth.clearSession(),
})

// The layout shows the signed-in user without reading the auth store (UI-03 revision 3)
app.provide(
  CURRENT_USER,
  computed(() => (auth.user ? toCurrentUser(auth.user, auth.role, auth.company?.trade_name ?? null) : null)),
)

// Needs the active Pinia, and must exist before app.use(router) starts the first navigation
installAuthGuard(router)
// The shared device: checks /dispositivo/* and handles the 401 of its client (Operational 08)
installDeviceGuard(router)
app.use(router)
app.mount('#app')
