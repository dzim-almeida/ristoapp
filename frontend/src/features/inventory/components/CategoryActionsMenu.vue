<script setup lang="ts">
import { EllipsisVertical, Eye, EyeOff, Pencil, Trash2 } from '@lucide/vue'

import {
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuSeparator,
  BaseIconButton,
} from '@/shared/components'

import type { Category, CategoryAction } from '../types'

const { category, disabled = false } = defineProps<{
  category: Category
  /** Another action is running. */
  disabled?: boolean
}>()

// The menu only asks: the screen decides (Inventory 06 §9.3)
const emit = defineEmits<{ request: [action: CategoryAction, category: Category] }>()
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
    <!-- Always offered: with items, the screen explains why and offers to deactivate (D3) -->
    <BaseDropdownMenuItem :icon="Trash2" @select="emit('request', { kind: 'delete' }, category)">Excluir</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
