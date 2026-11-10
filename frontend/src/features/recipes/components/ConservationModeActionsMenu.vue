<script setup lang="ts">
import { EllipsisVertical, Eye, EyeOff, Pencil, Trash2 } from '@lucide/vue'

import {
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuSeparator,
  BaseIconButton,
} from '@/shared/components'

import type { ConservationMode, ConservationModeAction } from '../types'

const { mode, disabled = false } = defineProps<{
  mode: ConservationMode
  /** Another action is running. */
  disabled?: boolean
}>()

// The menu only asks: the screen decides (as the recipe categories)
const emit = defineEmits<{ request: [action: ConservationModeAction, mode: ConservationMode] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${mode.name}`" :disabled="disabled" />
    </template>

    <BaseDropdownMenuItem :icon="Pencil" @select="emit('request', { kind: 'edit' }, mode)">Editar</BaseDropdownMenuItem>
    <BaseDropdownMenuSeparator />
    <BaseDropdownMenuItem v-if="mode.is_active" :icon="EyeOff" @select="emit('request', { kind: 'deactivate' }, mode)">
      Inativar
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-else :icon="Eye" @select="emit('request', { kind: 'reactivate' }, mode)">Reativar</BaseDropdownMenuItem>
    <!-- Always offered: in use, the screen explains why and offers to deactivate -->
    <BaseDropdownMenuItem :icon="Trash2" @select="emit('request', { kind: 'delete' }, mode)">Excluir</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
