<script setup lang="ts">
import { EllipsisVertical, Pencil } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { SupplierListEntry } from '../types'

const { supplier } = defineProps<{ supplier: SupplierListEntry }>()

// The menu only asks: the screen navigates (Purchasing 01 §9.4)
const emit = defineEmits<{ edit: [supplier: SupplierListEntry] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${supplier.name}`" />
    </template>

    <BaseDropdownMenuItem :icon="Pencil" @select="emit('edit', supplier)">Editar fornecedor</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
