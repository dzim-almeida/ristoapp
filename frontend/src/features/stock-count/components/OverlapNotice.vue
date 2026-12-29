<script setup lang="ts">
import { Info } from '@lucide/vue'

import type { Execution } from '../types'

const { overlaps } = defineProps<{ overlaps: Execution['overlaps'] }>()

/** "2 insumos desta contagem também estão em CT-0030, que está aberta. Você pode contar normalmente." */
const sentence = (overlap: Execution['overlaps'][number]) =>
  overlap.item_count === 1
    ? `1 insumo desta contagem também está em ${overlap.execution.code}, que está aberta. Você pode contar normalmente.`
    : `${overlap.item_count} insumos desta contagem também estão em ${overlap.execution.code}, que está aberta. Você pode contar normalmente.`
</script>

<template>
  <ul v-if="overlaps.length > 0" data-part="overlaps" class="flex flex-col gap-1 rounded-xl border border-info-border bg-info-soft px-4 py-3 text-sm text-info">
    <li v-for="overlap in overlaps" :key="overlap.execution.id" class="flex items-start gap-2">
      <Info class="mt-0.5 size-4 shrink-0" aria-hidden="true" />{{ sentence(overlap) }}
    </li>
  </ul>
</template>
