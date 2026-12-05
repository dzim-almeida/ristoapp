<script setup lang="ts">
import { ArrowLeftRight, ChevronDown, PackageCheck, PackageX, Trash2, TriangleAlert } from '@lucide/vue'

import {
  BaseButton,
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuLabel,
  BaseDropdownMenuSeparator,
} from '@/shared/components'
import { isDeclaredLossAvailable } from '@/shared/composables/useDeclaredLoss'

import { MOVEMENTS_ONLY_DEACTIVATE } from '../constants'
import { BASE_UNIT_CHANGE_ROUTE_NAME } from '../route'
import type { Item } from '../types'

const { item, disabled = false } = defineProps<{
  item: Item
  /** Another action is running. */
  disabled?: boolean
}>()

// The menu only asks: the page confirms and calls the API (frontend rule §2)
const emit = defineEmits<{ request: [action: 'declare-loss' | 'deactivate' | 'reactivate' | 'delete'] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseButton variant="secondary" :trailing-icon="ChevronDown" :disabled="disabled">Ações</BaseButton>
    </template>

    <!-- First, with a separator, on a raw item (Inventory 32 §11.3) -->
    <template v-if="item.kind === 'raw' && isDeclaredLossAvailable()">
      <BaseDropdownMenuItem :icon="TriangleAlert" @select="emit('request', 'declare-loss')">Declarar perda</BaseDropdownMenuItem>
      <BaseDropdownMenuSeparator />
    </template>
    <BaseDropdownMenuItem v-if="item.is_active" :icon="PackageX" @select="emit('request', 'deactivate')">
      Inativar insumo
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-else :icon="PackageCheck" @select="emit('request', 'reactivate')">
      Reativar insumo
    </BaseDropdownMenuItem>

    <template v-if="item.is_newly_created">
      <BaseDropdownMenuItem
        v-if="item.is_active"
        :icon="ArrowLeftRight"
        :to="{ name: BASE_UNIT_CHANGE_ROUTE_NAME, params: { itemId: item.id } }"
      >
        Trocar unidade base
      </BaseDropdownMenuItem>
      <BaseDropdownMenuItem :icon="Trash2" @select="emit('request', 'delete')">Excluir insumo</BaseDropdownMenuItem>
    </template>
    <!-- Why the other actions are gone (D7) -->
    <template v-else>
      <BaseDropdownMenuSeparator />
      <BaseDropdownMenuLabel>{{ MOVEMENTS_ONLY_DEACTIVATE }}</BaseDropdownMenuLabel>
    </template>
  </BaseDropdownMenu>
</template>
