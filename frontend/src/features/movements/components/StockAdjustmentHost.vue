<script setup lang="ts">
import { CircleX } from '@lucide/vue'
import { computed, onUnmounted, ref, watch } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseButton, BaseDialog } from '@/shared/components'
import { registerStockAdjustmentHost } from '@/shared/composables/useStockAdjustment'

import { MANUAL_MOVEMENT_GONE } from '../constants'

/**
 * The host of the stock adjustment bridge (Stock-Count 14 §6.3). Saída, Perda and Ajuste left the
 * app (Inventory 29): a request opens only the refusal, and the screen that asked hears
 * "cancelled" (Transactions 20 D4). The bridge leaves with Stock-Count 20. Mounted once by `App.vue`.
 */
const auth = useAuthStore()
const canMove = computed(() => auth.hasRole('admin', 'stockist'))

const host = registerStockAdjustmentHost()
onUnmounted(host.unregister)

const open = ref(false)

watch(
  () => host.pending.value,
  (request) => {
    if (!request) return
    if (!canMove.value) return host.settle({ status: 'cancelled' })
    open.value = true
  },
  { immediate: true },
)

watch(open, (isOpen) => {
  if (!isOpen && host.pending.value) host.settle({ status: 'cancelled' })
})
</script>

<template>
  <BaseDialog v-model:open="open" title="Ajuste de estoque" :icon="CircleX" icon-tone="brand" size="sm">
    <p data-part="gone" class="text-sm text-text-body">{{ MANUAL_MOVEMENT_GONE }}</p>
    <template #footer>
      <BaseButton variant="secondary" @click="open = false">Entendi</BaseButton>
    </template>
  </BaseDialog>
</template>
