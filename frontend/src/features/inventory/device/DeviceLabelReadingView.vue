<script setup lang="ts">
// "Ler etiqueta" of the device menu (Operational 10 §11.7, D4): the page opens the dialog and goes
// back to Produções once it closes. Without a host (outside the device area), it goes back at once.
import { ScanLine } from '@lucide/vue'
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'

import { requestLabelReading } from '@/shared/composables/useLabelReading'

import { DEVICE_PRODUCTION_HOME_ROUTE_NAME } from '../constants'

const router = useRouter()

onMounted(async () => {
  await requestLabelReading()
  await router.replace({ name: DEVICE_PRODUCTION_HOME_ROUTE_NAME })
})
</script>

<template>
  <section aria-labelledby="device-label-reading-title" class="flex flex-col gap-2">
    <h1 id="device-label-reading-title" class="flex items-center gap-2 text-2xl font-bold tracking-tight text-text">
      <ScanLine class="size-6 text-primary" aria-hidden="true" />
      Ler etiqueta
    </h1>
    <p class="text-sm text-text-muted">Leia tudo o que vai usar ou devolver. O nome e o PIN vêm no fim.</p>
  </section>
</template>
