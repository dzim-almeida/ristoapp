<script setup lang="ts">
import { EllipsisVertical, Eye, EyeOff, Pencil } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import { RECIPE_ROUTE_NAME } from '../route'
import type { RecipeAction, RecipeListItem } from '../types'

const { recipe, canEdit, disabled = false } = defineProps<{
  recipe: RecipeListItem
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

    <BaseDropdownMenuItem :icon="canEdit ? Pencil : Eye" :to="{ name: RECIPE_ROUTE_NAME, params: { recipeId: recipe.id } }">
      {{ canEdit ? 'Ver/Editar' : 'Ver ficha' }}
    </BaseDropdownMenuItem>
    <template v-if="canEdit">
      <BaseDropdownMenuItem v-if="recipe.is_active" :icon="EyeOff" @select="emit('request', { kind: 'deactivate' }, recipe)">
        Inativar
      </BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-else :icon="Eye" @select="emit('request', { kind: 'reactivate' }, recipe)">
        Reativar
      </BaseDropdownMenuItem>
    </template>
  </BaseDropdownMenu>
</template>
