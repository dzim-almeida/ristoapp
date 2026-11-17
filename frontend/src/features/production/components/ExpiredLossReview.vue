<script setup lang="ts">
import { BaseAlert } from '@/shared/components'

import type { SeparationEntry, SeparationGroup } from '../types'
import { formatQuantity } from '../utils'

// The review of an expired loss, one lot at a time (decision 53), without the dialog (Production 18)
const { group, entry, error = null } = defineProps<{
  group: SeparationGroup
  entry: SeparationEntry
  error?: string | null
}>()
</script>

<template>
  <div>
    <p>
      Lançar perda de {{ formatQuantity(entry.quantity, group.item.unit) }} do {{ group.item.name }}
      <template v-if="entry.lot">({{ entry.lot.code }})</template> com o motivo "Validade vencida"?
    </p>
    <BaseAlert v-if="error" tone="danger" live class="mt-4">{{ error }}</BaseAlert>
  </div>
</template>
