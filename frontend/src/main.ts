import { VueQueryPlugin } from '@tanstack/vue-query'
import { createPinia } from 'pinia'
import { createApp } from 'vue'

import App from './App.vue'
import { useAuthStore } from './features/auth/store'
import { router } from './router'
import { queryClient } from './shared/api/query-client'
import { configureSession } from './shared/api/session'
// Self-hosted fonts (no request to Google Fonts)
import '@fontsource-variable/inter'
import '@fontsource-variable/plus-jakarta-sans'
import '@fontsource-variable/playfair-display'
import './shared/assets/style.css'

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(VueQueryPlugin, { queryClient })

// The only place that connects shared/api to features/auth (session bridge).
// Configured before the router: the first navigation may already call the API.
const auth = useAuthStore(pinia)

configureSession({
  getAccessToken: () => auth.accessToken,
  refreshSession: () => auth.refresh(),
  onSessionExpired: () => auth.clearSession(),
})

app.use(router)
app.mount('#app')
