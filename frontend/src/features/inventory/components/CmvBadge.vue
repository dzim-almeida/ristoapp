<script setup lang="ts">
import { Calculator, CircleSlash } from '@lucide/vue'

import { BaseBadge } from '@/shared/components'

const { countsInCmv } = defineProps<{
  /** The group's `counts_in_cmv` (Inventory 51 §8.1). */
  countsInCmv: boolean
}>()
</script>

<template>
  <BaseBadge size="sm" :tone="countsInCmv ? 'success' : 'neutral'" :icon="countsInCmv ? Calculator : CircleSlash">
    {{ countsInCmv ? 'Conta no CMV' : 'Fora do CMV' }}
  </BaseBadge>
</template>
