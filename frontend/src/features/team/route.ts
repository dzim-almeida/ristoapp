// Routes of the team feature, pages of Configurações (Team 04 §5.1). The roles come
// from the parent route (admin only).
import type { RouteRecordRaw } from 'vue-router'

export const teamRoutes: RouteRecordRaw[] = [
  {
    path: 'equipe',
    name: 'equipe',
    component: () => import('./views/TeamView.vue'),
    meta: { title: 'Equipe' },
  },
]
