<script setup lang="ts">
import { Eye, EllipsisVertical, Pencil, Trash2 } from '@lucide/vue'

import {
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuSeparator,
  BaseIconButton,
} from '@/shared/components'

import type { Group, GroupAction } from '../types'

const { group, disabled = false } = defineProps<{
  group: Group
  /** Another action is running. */
  disabled?: boolean
}>()

// The menu only asks: the screen decides (Inventory 48 §8.3)
const emit = defineEmits<{ request: [action: GroupAction, group: Group] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${group.name}`" :disabled="disabled" />
    </template>

    <BaseDropdownMenuItem :icon="Eye" @select="emit('request', { kind: 'view' }, group)">Visualizar</BaseDropdownMenuItem>
    <BaseDropdownMenuItem :icon="Pencil" @select="emit('request', { kind: 'rename' }, group)">Renomear</BaseDropdownMenuItem>
    <BaseDropdownMenuSeparator />
    <!-- Always offered: with items, the screen explains why and offers a way to them (D7) -->
    <BaseDropdownMenuItem :icon="Trash2" @select="emit('request', { kind: 'delete' }, group)">Excluir</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
