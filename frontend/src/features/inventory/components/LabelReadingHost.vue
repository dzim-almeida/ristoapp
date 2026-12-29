<script setup lang="ts">
import { onUnmounted, ref, shallowRef, watch } from 'vue'

import { registerLabelReadingHost, type LabelReadingRequest } from '@/shared/composables/useLabelReading'

import LabelReadingDialog from './LabelReadingDialog.vue'

/**
 * The host of the label reading bridge (Inventory 32 §11.6): Produções and Minhas movimentações ask
 * for the dialog through `shared/composables/useLabelReading` and hear whether anything changed.
 * Mounted once by `App.vue`, as the DeclaredLossHost.
 */
const host = registerLabelReadingHost()
onUnmounted(host.unregister)

const open = ref(false)
const request = shallowRef<LabelReadingRequest | null>(null)
/** A new request remounts the dialog: a second request while open starts a new session (§12.1). */
const session = ref(0)

watch(
  () => host.pending.value,
  (pending) => {
    if (!pending) return
    request.value = pending.request
    session.value += 1
    open.value = true
  },
  { immediate: true },
)

function onChanged(changed: boolean): void {
  if (host.pending.value) host.settle({ status: 'closed', changed })
}
</script>

<template>
  <LabelReadingDialog :key="session" v-model:open="open" :request="request" @changed="onChanged" />
</template>
