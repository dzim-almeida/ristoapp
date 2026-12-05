<script setup lang="ts">
import { onUnmounted, ref, shallowRef, watch } from 'vue'

import { registerDeclaredLossHost, type DeclaredLossRequest } from '@/shared/composables/useDeclaredLoss'

import DeviceDeclaredLossDialog from './DeviceDeclaredLossDialog.vue'

/**
 * The host of the declared loss bridge on the shared device (Operational 10 §11.6): the production
 * overview asks for the dialog through `shared/composables/useDeclaredLoss`. `App.vue` mounts it
 * only in the device area, where the host of the app is not mounted.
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

/** A cancelled loss also changed the data: the caller refreshes as after a save. */
function onSaved(): void {
  saved = true
}

watch(open, (isOpen) => {
  if (isOpen || !host.pending.value) return
  host.settle({ status: saved ? 'saved' : 'cancelled' })
})
</script>

<template>
  <DeviceDeclaredLossDialog v-model:open="open" :request="request" @saved="onSaved" @cancelled="onSaved" />
</template>
