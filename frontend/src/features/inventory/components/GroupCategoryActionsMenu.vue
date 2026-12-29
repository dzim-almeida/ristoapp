<script setup lang="ts">
import { EllipsisVertical, Eye, EyeOff, Pencil, Unlink } from '@lucide/vue'

import {
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuSeparator,
  BaseIconButton,
} from '@/shared/components'

import type { GroupCategory, GroupCategoryAction } from '../types'

const { category, disabled = false } = defineProps<{
  category: GroupCategory
  /** Another action is running. */
  disabled?: boolean
}>()

// The menu only asks: the screen decides (Inventory 48 §9.3)
const emit = defineEmits<{ request: [action: GroupCategoryAction, category: GroupCategory] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${category.name}`" :disabled="disabled" />
    </template>

    <BaseDropdownMenuItem :icon="Pencil" @select="emit('request', { kind: 'rename' }, category)">Renomear</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="category.is_active" :icon="EyeOff" @select="emit('request', { kind: 'deactivate' }, category)">
      Inativar
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-else :icon="Eye" @select="emit('request', { kind: 'reactivate' }, category)">
      Reativar
    </BaseDropdownMenuItem>
    <BaseDropdownMenuSeparator />
    <!-- Always offered: with items, the screen explains why and offers a way to them -->
    <BaseDropdownMenuItem :icon="Unlink" @select="emit('request', { kind: 'unlink' }, category)">Desvincular</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
