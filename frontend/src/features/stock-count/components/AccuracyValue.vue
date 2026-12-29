<script setup lang="ts">
import { computed } from 'vue'

import { ACCURACY_BANDS } from '../constants'
import { accuracyBand } from '../utils'

const { accuracy, text } = defineProps<{
  /** The accuracy as the API sends it ("96.5"), or null. */
  accuracy: string | null
  /** The number as the screen writes it ("97%", "96,5%", "—"). */
  text: string
}>()

const band = computed(() => {
  const current = accuracyBand(accuracy)
  return current ? ACCURACY_BANDS[current] : null
})
</script>

<template>
  <!-- The color follows the band (Stock-Count 14 §6.4); the number stays and the band is read aloud -->
  <span data-part="accuracy-value" :data-band="accuracyBand(accuracy) ?? undefined" :class="band?.className ?? 'text-text'"
    >{{ text }}<span v-if="band" class="sr-only">, acuracidade {{ band.label }}</span></span
  >
</template>
