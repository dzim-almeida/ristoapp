<script setup lang="ts">
import { ArrowLeftRight, ChevronDown, CircleDollarSign, PackageCheck, PackageX, Trash2 } from '@lucide/vue'

import {
  BaseButton,
  BaseDropdownMenu,
  BaseDropdownMenuItem,
  BaseDropdownMenuLabel,
  BaseDropdownMenuSeparator,
} from '@/shared/components'

import { MOVEMENTS_ONLY_DEACTIVATE } from '../constants'
import { BASE_UNIT_CHANGE_ROUTE_NAME } from '../route'
import type { Item } from '../types'

const { item, disabled = false } = defineProps<{
  item: Item
  /** Another action is running. */
  disabled?: boolean
}>()

// The menu only asks: the page confirms and calls the API (frontend rule §2)
const emit = defineEmits<{ request: [action: 'adjust-cost' | 'deactivate' | 'reactivate' | 'delete'] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseButton variant="secondary" :trailing-icon="ChevronDown" :disabled="disabled">Ações</BaseButton>
    </template>

    <!-- Inventory 61: the menu only exists for a raw item (the page hides it for a semi-prepared one) -->
    <BaseDropdownMenuItem v-if="item.is_active" :icon="CircleDollarSign" @select="emit('request', 'adjust-cost')">
      Ajustar custo médio
    </BaseDropdownMenuItem>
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
