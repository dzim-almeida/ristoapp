<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

import { BaseSpinner, BrandLogo } from '@/shared/components'

/** Quick checks end before this: the screen does not flash (Spec 12 §8.2). */
const SHOW_AFTER_MS = 150

const visible = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined

onMounted(() => {
  timer = setTimeout(() => (visible.value = true), SHOW_AFTER_MS)
})

onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <div class="flex min-h-dvh flex-col items-center justify-center gap-6 bg-background">
    <template v-if="visible">
      <BrandLogo size="lg" />
      <BaseSpinner size="lg" label="Verificando sua sessão" class="text-primary" />
    </template>
  </div>
</template>
