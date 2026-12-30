<script setup lang="ts">
import { BaseAlert } from '@/shared/components'

import { namesText } from '../utils'

const { names, dish = false } = defineProps<{
  /** Ingredients of the composition without cost; the alert is there only while there is one. */
  names: string[]
  /** Only a dish has a price and a margin to miss. */
  dish?: boolean
}>()
</script>

<template>
  <BaseAlert v-if="names.length > 0" data-part="missing-costs" tone="warning" live>
    Falta o custo de {{ namesText(names) }}. Os valores abaixo estão menores que o
    real{{ dish ? ', e o CMV, o preço sugerido e a margem só aparecem com todos os custos.' : '.' }}
  </BaseAlert>
</template>
