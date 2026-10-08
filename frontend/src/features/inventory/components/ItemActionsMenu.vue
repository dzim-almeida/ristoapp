<script setup lang="ts">
import { EllipsisVertical, PackageCheck, PackageX } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { ItemAction, ItemListEntry } from '../types'

const { item, disabled = false } = defineProps<{
  item: ItemListEntry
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

    <BaseDropdownMenuItem v-if="item.is_active" :icon="PackageX" @select="emit('request', { kind: 'deactivate' }, item)">
      Inativar
    </BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-else :icon="PackageCheck" @select="emit('request', { kind: 'reactivate' }, item)">
      Reativar
    </BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
