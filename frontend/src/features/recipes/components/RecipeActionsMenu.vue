<script setup lang="ts">
import { EllipsisVertical, Eye, PackageCheck, PackageX } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import { RECIPE_ROUTE_NAME } from '../route'
import type { RecipeAction, RecipeListItem } from '../types'

const { recipe, canEdit, disabled = false, detailRouteName = RECIPE_ROUTE_NAME } = defineProps<{
  recipe: RecipeListItem
  /** The detail of the app, or of the device (Tech-spec 16). */
  detailRouteName?: string
  /** Admin and stockist edit and change the status; the cook only reads (decision 31). */
  canEdit: boolean
  /** Another action is running. */
  disabled?: boolean
}>()

// The menu only asks: the page confirms and calls the API (frontend rule §2)
const emit = defineEmits<{ request: [action: RecipeAction, recipe: RecipeListItem] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${recipe.name}`" :disabled="disabled" />
    </template>

    <!-- "Ver detalhes" for every role, as the stock table (manual test 2026-10-26); the page
         itself tells who may edit -->
    <BaseDropdownMenuItem :icon="Eye" :to="{ name: detailRouteName, params: { recipeId: recipe.id } }">Ver detalhes</BaseDropdownMenuItem>
    <template v-if="canEdit">
      <BaseDropdownMenuItem v-if="recipe.is_active" :icon="PackageX" @select="emit('request', { kind: 'deactivate' }, recipe)">
        Inativar
      </BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-else :icon="PackageCheck" @select="emit('request', { kind: 'reactivate' }, recipe)">
        Reativar
      </BaseDropdownMenuItem>
    </template>
  </BaseDropdownMenu>
</template>
