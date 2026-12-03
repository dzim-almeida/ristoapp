<script setup lang="ts">
import { onUnmounted, ref, shallowRef, watch } from 'vue'

import { registerDeclaredLossHost, type DeclaredLossRequest } from '@/shared/composables/useDeclaredLoss'

import DeclaredLossDialog from './DeclaredLossDialog.vue'

/**
 * The host of the declared loss bridge (Transactions 20 §6.1): Estoque and Minhas movimentações ask
 * for the dialog through `shared/composables/useDeclaredLoss` and hear "saved" or "cancelled".
 * Mounted once by `App.vue`, as the StockAdjustmentHost. Every role declares (Inventory 29 §4).
 */
const host = registerDeclaredLossHost()
onUnmounted(host.unregister)

const open = ref(false)
const request = shallowRef<DeclaredLossRequest | null>(null)
let saved = false

watch(
  () => host.pending.value,
  (pending) => {
    if (!pending) return
    saved = false
    request.value = pending
    open.value = true
  },
  { immediate: true },
)

function onSaved(): void {
  saved = true
}

watch(open, (isOpen) => {
  if (isOpen || !host.pending.value) return
  host.settle({ status: saved ? 'saved' : 'cancelled' })
})
</script>

<template>
  <DeclaredLossDialog v-model:open="open" :request="request" @saved="onSaved" />
</template>
