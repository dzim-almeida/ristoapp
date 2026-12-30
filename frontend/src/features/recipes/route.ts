// Routes of the recipes module, children of the MainLayout (NAV-01 §10.1, Tech-spec 05 §5)
import { FileText } from '@lucide/vue'
import type { RouteRecordRaw } from 'vue-router'

export const RECIPES_ROUTE_NAME = 'fichas-tecnicas'
export const RECIPES_OVERVIEW_ROUTE_NAME = 'fichas-tecnicas-visao-geral'
export const RECIPE_CATEGORIES_ROUTE_NAME = 'fichas-tecnicas-categorias'
export const CONSERVATION_MODES_ROUTE_NAME = 'fichas-tecnicas-modos-conservacao'
// The recipe form (Tech-spec 07 §5)
export const RECIPE_NEW_ROUTE_NAME = 'ficha-tecnica-nova'
export const RECIPE_IMPORT_ROUTE_NAME = 'fichas-tecnicas-importar'
// The detail; Estoque and Produções link to it by this name (Tech-spec 38 D1)
export const RECIPE_ROUTE_NAME = 'ficha-tecnica'
export const RECIPE_EDIT_ROUTE_NAME = 'ficha-tecnica-editar'
// The recipes on the shared device, read only (Tech-spec 16)
export const DEVICE_RECIPES_ROUTE_NAME = 'dispositivo-fichas'
export const DEVICE_RECIPE_ROUTE_NAME = 'dispositivo-ficha'

const device = { device: true, public: true }

/** Recipes on the shared device, read only, children of /dispositivo (NAV-02, Tech-spec 16). */
export const recipesDeviceRoutes: RouteRecordRaw[] = [
  {
    path: 'fichas', // relative: child of /dispositivo
    name: 'dispositivo-fichas-raiz',
    redirect: { name: DEVICE_RECIPES_ROUTE_NAME },
    // After Produções (10) of the device
    meta: { ...device, title: 'Fichas Técnicas', nav: { icon: FileText, order: 30 } },
    children: [
      { path: '', name: DEVICE_RECIPES_ROUTE_NAME, component: () => import('./views/RecipesView.vue'), meta: device },
      {
        path: ':recipeId',
        name: DEVICE_RECIPE_ROUTE_NAME,
        component: () => import('./views/RecipeDetailView.vue'),
        props: true,
        meta: { ...device, title: 'Ficha Técnica' },
      },
    ],
  },
]

export const recipesRoutes: RouteRecordRaw[] = [
  {
    path: 'fichas-tecnicas', // relative: child of the MainLayout
    // Named parent with the sidebar item: it stays active in every page below it
    name: RECIPES_ROUTE_NAME,
    redirect: { name: RECIPES_OVERVIEW_ROUTE_NAME },
    // Between Estoque (20) and Movimentações (30), as in the Figma sidebar (decision 30). FileText
    // is the lucide match of the Figma paper-fold-text icon. No roles: every role sees it
    meta: { title: 'Fichas Técnicas', nav: { icon: FileText, order: 25 } },
    children: [
      // No title: the breadcrumb stays "Início › Fichas Técnicas"
      { path: '', name: RECIPES_OVERVIEW_ROUTE_NAME, component: () => import('./views/RecipesView.vue') },
      {
        // Only admins manage categories (decision 31); the guard shows "access denied" to the others
        path: 'categorias',
        name: RECIPE_CATEGORIES_ROUTE_NAME,
        component: () => import('./views/RecipeCategoriesView.vue'),
        meta: { title: 'Categorias', roles: ['admin'] },
      },
      {
        // Only admins manage the conservation modes (production decision 83)
        path: 'modos-conservacao',
        name: CONSERVATION_MODES_ROUTE_NAME,
        component: () => import('./views/ConservationModesView.vue'),
        meta: { title: 'Modos de conservação', roles: ['admin'] },
      },
      {
        path: 'importar',
        name: RECIPE_IMPORT_ROUTE_NAME,
        component: () => import('./views/ImportRecipesView.vue'),
        meta: { title: 'Importar fichas técnicas', roles: ['admin', 'stockist'] },
      },
      {
        // Before ':recipeId'; the cook only reads (decision 31)
        path: 'nova',
        name: RECIPE_NEW_ROUTE_NAME,
        component: () => import('./views/RecipeFormView.vue'),
        meta: { title: 'Nova ficha técnica', roles: ['admin', 'stockist'] },
      },
      {
        // Every role reads it. Static title: the navigation reads meta.title
        path: ':recipeId',
        name: RECIPE_ROUTE_NAME,
        component: () => import('./views/RecipeDetailView.vue'),
        props: true,
        meta: { title: 'Ficha Técnica' },
      },
      {
        // A sibling of the detail: "Fichas Técnicas › Editar ficha" (Tech-spec 38 §5)
        path: ':recipeId/editar',
        name: RECIPE_EDIT_ROUTE_NAME,
        component: () => import('./views/RecipeFormView.vue'),
        props: true,
        meta: { title: 'Editar ficha', roles: ['admin', 'stockist'] },
      },
    ],
  },
]
