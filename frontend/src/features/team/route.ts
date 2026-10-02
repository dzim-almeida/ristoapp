// Routes of the team feature, pages of Configurações (Team 04 §5.1). The roles come
// from the parent route (admin only).
import type { RouteRecordRaw } from 'vue-router'

export const teamRoutes: RouteRecordRaw[] = [
  {
    // Nested, so the breadcrumb reads "Equipe › Novo Membro" from the routes (Team 05 §5).
    // The parent has no name: 'equipe' is the empty child, so no Team 04 link changes
    path: 'equipe',
    meta: { title: 'Equipe' },
    children: [
      { path: '', name: 'equipe', component: () => import('./views/TeamView.vue') },
      {
        path: 'novo',
        name: 'equipe-novo',
        component: () => import('./views/AddMemberView.vue'),
        meta: { title: 'Novo Membro' },
      },
    ],
  },
]
