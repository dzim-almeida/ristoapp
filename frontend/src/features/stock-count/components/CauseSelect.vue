<script setup lang="ts">
import { BaseSelect, type SelectOption } from '@/shared/components'

import { CAUSE_LABELS } from '../constants'
import type { CauseCode } from '../types'

defineProps<{
  /** What the screen shows: the choice, or "Não identificada" (D4). */
  cause: CauseCode
  itemName: string
}>()

const emit = defineEmits<{ change: [cause: CauseCode] }>()

const OPTIONS: SelectOption[] = (Object.entries(CAUSE_LABELS) as [CauseCode, string][]).map(([value, label]) => ({ value, label }))
</script>

<template>
  <BaseSelect
    :model-value="cause"
    :options="OPTIONS"
    :label="`Causa da divergência de ${itemName}`"
    class="w-44"
    @update:model-value="emit('change', $event as CauseCode)"
  />
</template>
