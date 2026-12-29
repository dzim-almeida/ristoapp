<script setup lang="ts">
import { EllipsisVertical, Eye, EyeOff, Pencil, Trash2, Unlink } from '@lucide/vue'

import {
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuSeparator,
  BaseIconButton,
} from '@/shared/components'

import type { RecipeCategory, RecipeCategoryAction } from '../types'

const { category, disabled = false } = defineProps<{
  category: RecipeCategory
  /** Another action is running. */
  disabled?: boolean
}>()

// The menu only asks: the screen decides (as Inventory 06 §9.3)
const emit = defineEmits<{ request: [action: RecipeCategoryAction, category: RecipeCategory] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${category.name}`" :disabled="disabled" />
    </template>

    <BaseDropdownMenuItem :icon="Pencil" @select="emit('request', { kind: 'rename' }, category)">Renomear</BaseDropdownMenuItem>
    <BaseDropdownMenuSeparator />
    <BaseDropdownMenuItem v-if="category.is_active" :icon="EyeOff" @select="emit('request', { kind: 'deactivate' }, category)">
      Inativar
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-else :icon="Eye" @select="emit('request', { kind: 'reactivate' }, category)">
      Reativar
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem :icon="Unlink" @select="emit('request', { kind: 'unlink' }, category)">Tirar do grupo</BaseDropdownMenuItem>
    <!-- Always offered: with recipes, the screen explains why and offers to deactivate -->
    <BaseDropdownMenuItem :icon="Trash2" @select="emit('request', { kind: 'delete' }, category)">Excluir</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
