<script setup lang="ts">
import { Copy, EllipsisVertical, Eye, PackageCheck, PackageX, Pencil, Trash2 } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import { RECIPE_EDIT_ROUTE_NAME, RECIPE_NEW_ROUTE_NAME, RECIPE_ROUTE_NAME } from '../route'
import type { RecipeAction, RecipeRef } from '../types'

const { recipe, canEdit, canDelete = false, disabled = false, inDetail = false, detailRouteName = RECIPE_ROUTE_NAME } = defineProps<{
  recipe: RecipeRef
  /** The detail of the app, or of the device (Tech-spec 16). */
  detailRouteName?: string
  /** Admin and stockist edit and change the status; the cook only reads (decision 31). */
  canEdit: boolean
  /** Admin only (review R11). It always shows: only the API knows if the recipe was used (D3). */
  canDelete?: boolean
  /** On the page of the recipe: no "Ver detalhes", and "Editar" is a button beside the menu. */
  inDetail?: boolean
  /** Another action is running. */
  disabled?: boolean
}>()

// The menu only asks: the page confirms and calls the API (frontend rule §2)
const emit = defineEmits<{ request: [action: RecipeAction, recipe: RecipeRef] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${recipe.name}`" :disabled="disabled" />
    </template>

    <!-- "Ver detalhes" for every role, as the stock table (manual test 2026-10-26) -->
    <BaseDropdownMenuItem v-if="!inDetail" :icon="Eye" :to="{ name: detailRouteName, params: { recipeId: recipe.id } }">Ver detalhes</BaseDropdownMenuItem>
    <template v-if="canEdit">
      <BaseDropdownMenuItem v-if="!inDetail" :icon="Pencil" :to="{ name: RECIPE_EDIT_ROUTE_NAME, params: { recipeId: recipe.id } }">Editar</BaseDropdownMenuItem>
      <BaseDropdownMenuItem :icon="Copy" :to="{ name: RECIPE_NEW_ROUTE_NAME, query: { copiar: recipe.id } }">Duplicar</BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-if="recipe.is_active" :icon="PackageX" @select="emit('request', { kind: 'deactivate' }, recipe)">
        Inativar
      </BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-else :icon="PackageCheck" @select="emit('request', { kind: 'reactivate' }, recipe)">
        Reativar
      </BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-if="canDelete" :icon="Trash2" @select="emit('request', { kind: 'delete' }, recipe)">Excluir</BaseDropdownMenuItem>
    </template>
  </BaseDropdownMenu>
</template>
