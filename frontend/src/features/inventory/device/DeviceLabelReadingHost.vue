<script setup lang="ts">
import { onUnmounted, ref, shallowRef, watch } from 'vue'

import { registerLabelReadingHost, type LabelReadingRequest } from '@/shared/composables/useLabelReading'

import DeviceLabelReadingDialog from './DeviceLabelReadingDialog.vue'

/**
 * The host of the label reading bridge on the shared device (Operational 10 §11.1): Produções,
 * the order and Movimentações ask for the dialog through `shared/composables/useLabelReading`.
 * `App.vue` mounts it only in the device area, where the host of the app is not mounted.
 */
const host = registerLabelReadingHost()
onUnmounted(host.unregister)

const open = ref(false)
const request = shallowRef<LabelReadingRequest | null>(null)
/** A new request remounts the dialog: a second request while open starts a new list. */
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
  <DeviceLabelReadingDialog :key="session" v-model:open="open" :request="request" @changed="onChanged" />
</template>
