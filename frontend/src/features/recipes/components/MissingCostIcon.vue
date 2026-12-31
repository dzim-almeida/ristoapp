<script setup lang="ts">
import { TriangleAlert } from '@lucide/vue'

import { BaseTooltip } from '@/shared/components'

const TEXT = 'Algum insumo está sem custo: o valor real é maior.'
</script>

<template>
  <!-- Beside a cost that is lower than the real one (review R1) -->
  <BaseTooltip :text="TEXT">
    <span
      data-part="missing-cost"
      tabindex="0"
      class="inline-flex shrink-0 rounded-sm text-amber focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    >
      <TriangleAlert class="size-4" aria-hidden="true" />
      <span class="sr-only">{{ TEXT }}</span>
    </span>
  </BaseTooltip>
</template>
