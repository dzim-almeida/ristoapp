// Routes of the settings module, children of the MainLayout (NAV-01 §10.1)
import { Settings } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const settingsRoutes: RouteRecordRaw[] = [
  {
    path: 'configuracoes', // relative: child of the MainLayout
    name: 'configuracoes',
    component: () => import('./views/SettingsView.vue'),
    meta: { title: 'Configurações', nav: { icon: Settings, order: 60 } },
  },
]
