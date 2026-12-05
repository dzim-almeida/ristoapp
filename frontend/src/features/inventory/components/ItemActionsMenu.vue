<script setup lang="ts">
import { EllipsisVertical, Eye, PackageCheck, PackageX, TriangleAlert } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'
import { isDeclaredLossAvailable } from '@/shared/composables/useDeclaredLoss'

import { ITEM_DETAIL_ROUTE_NAME } from '../route'
import type { ItemAction, ItemListEntry } from '../types'

const { item, canEdit, disabled = false } = defineProps<{
  item: ItemListEntry
  /** Admin and stockist; the cook sees only "Ver detalhes" (Inventory 08 §9.8). */
  canEdit: boolean
  /** Another action is running (Inventory 05 §10). */
  disabled?: boolean
}>()

// The menu only asks: the screen confirms and calls the API (frontend rule §2)
const emit = defineEmits<{ request: [action: ItemAction, item: ItemListEntry] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${item.name}`" :disabled="disabled" />
    </template>

    <BaseDropdownMenuItem :icon="Eye" :to="{ name: ITEM_DETAIL_ROUTE_NAME, params: { itemId: item.id } }">
      Ver detalhes
    </BaseDropdownMenuItem>
    <!-- A raw item, active or not, while the loss dialog is mounted (Inventory 32 §11.3) -->
    <BaseDropdownMenuItem
      v-if="item.kind === 'raw' && isDeclaredLossAvailable()"
      :icon="TriangleAlert"
      @select="emit('request', { kind: 'declare-loss' }, item)"
    >
      Declarar perda
    </BaseDropdownMenuItem>
    <!-- A semi-prepared item follows its recipe (Inventory 13 D4) -->
    <template v-if="canEdit && item.kind !== 'semi_prepared'">
      <BaseDropdownMenuItem v-if="item.is_active" :icon="PackageX" @select="emit('request', { kind: 'deactivate' }, item)">
        Inativar
      </BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-else :icon="PackageCheck" @select="emit('request', { kind: 'reactivate' }, item)">
        Reativar
      </BaseDropdownMenuItem>
    </template>
  </BaseDropdownMenu>
</template>
