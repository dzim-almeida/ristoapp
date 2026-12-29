<script setup lang="ts">
import { CircleCheck, CircleX, Ellipsis, Eye, Lock } from '@lucide/vue'
import { computed } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import { ORDER_ROUTE_NAME } from '../route'
import type { OrderListItem } from '../types'
import { useProductionApi } from '../composables/useProductionApi'

// On the device the protected actions show a padlock: they ask for the PIN (Production 19)
const { routeName, device } = useProductionApi()
const { order } = defineProps<{ order: Pick<OrderListItem, 'id' | 'code' | 'status'> }>()
// Concluir and Cancelar are writes: the app's cook only consults (decision 159); the device asks the PIN
const auth = useAuthStore()
const canWrite = computed(() => device || auth.hasRole('admin', 'stockist'))

// "Concluir" and "Cancelar" open the detail with the dialog: one place for the dialogs, and the
// cook checks the items before completing (D3)
const detail = (action?: 'concluir' | 'cancelar') => ({
  name: routeName(ORDER_ROUTE_NAME),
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
    <template v-if="order.status === 'pending' && canWrite">
      <BaseDropdownMenuItem :icon="CircleCheck" :to="detail('concluir')" text-value="Concluir produção">
        Concluir produção
        <template v-if="device" #trailing>
          <Lock data-part="pin-lock" class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
          <span class="sr-only">(pede PIN)</span>
        </template>
      </BaseDropdownMenuItem>
      <BaseDropdownMenuItem :icon="CircleX" :to="detail('cancelar')" text-value="Cancelar produção">
        Cancelar produção
        <template v-if="device" #trailing>
          <Lock data-part="pin-lock" class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
          <span class="sr-only">(pede PIN)</span>
        </template>
      </BaseDropdownMenuItem>
    </template>
  </BaseDropdownMenu>
</template>
