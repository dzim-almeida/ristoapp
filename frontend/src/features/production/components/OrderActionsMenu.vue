<script setup lang="ts">
import { CircleCheck, CircleX, Ellipsis, Eye } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import { ORDER_ROUTE_NAME } from '../route'
import type { OrderListItem } from '../types'

const { order } = defineProps<{ order: Pick<OrderListItem, 'id' | 'code' | 'status'> }>()

// "Concluir" and "Cancelar" open the detail with the dialog: one place for the dialogs, and the
// cook checks the items before completing (D3)
const detail = (action?: 'concluir' | 'cancelar') => ({
  name: ORDER_ROUTE_NAME,
  params: { orderId: order.id },
  ...(action ? { query: { acao: action } } : {}),
})
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <!-- Horizontal dots, as the Figma (480:538) -->
      <BaseIconButton :icon="Ellipsis" :label="`Ações para ${order.code}`" />
    </template>

    <BaseDropdownMenuItem :icon="Eye" :to="detail()">Ver detalhes</BaseDropdownMenuItem>
    <template v-if="order.status === 'pending'">
      <BaseDropdownMenuItem :icon="CircleCheck" :to="detail('concluir')">Concluir produção</BaseDropdownMenuItem>
      <BaseDropdownMenuItem :icon="CircleX" :to="detail('cancelar')">Cancelar produção</BaseDropdownMenuItem>
    </template>
  </BaseDropdownMenu>
</template>
