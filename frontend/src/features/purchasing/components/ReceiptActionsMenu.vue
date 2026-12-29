<script setup lang="ts">
import { Ellipsis, Pencil, Undo2 } from '@lucide/vue'
import { computed } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { PurchaseItem } from '../types'

const { item } = defineProps<{ item: PurchaseItem }>()

// The menu only asks: the screen opens the dialog (frontend rule §2)
const emit = defineEmits<{ correct: [item: PurchaseItem]; cancelReceipt: [item: PurchaseItem] }>()

// Only the admin adjusts, and only a line with an active receipt (decision 3; the API checks again)
const auth = useAuthStore()
const visible = computed(() => auth.hasRole('admin') && item.receipt !== null && item.receipt.status === 'active')
</script>

<template>
  <BaseDropdownMenu v-if="visible" align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="Ellipsis" :label="`Ações para ${item.item.name}`" />
    </template>
    <BaseDropdownMenuItem :icon="Pencil" @select="emit('correct', item)">Corrigir valor</BaseDropdownMenuItem>
    <BaseDropdownMenuItem :icon="Undo2" @select="emit('cancelReceipt', item)">Cancelar recebimento</BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
