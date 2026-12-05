<script setup lang="ts">
import { BaseSelect, type SelectOption } from '@/shared/components'

import { CAUSE_LABELS } from '../constants'
import type { CauseCode } from '../types'
import { VALIDATION_CAUSES, type ValidationCause } from '../schemas/review-actions.schema'

defineProps<{
  /** What the screen shows: the choice, or "Não identificada" (D4). */
  cause: CauseCode
  itemName: string
}>()

const emit = defineEmits<{ change: [cause: ValidationCause] }>()

// Only the four causes the validation takes (Stock-Count 19 §9.5)
const OPTIONS: SelectOption[] = VALIDATION_CAUSES.map((value) => ({ value, label: CAUSE_LABELS[value] }))
</script>

<template>
  <BaseSelect
    :model-value="cause"
    :options="OPTIONS"
    :label="`Causa da divergência de ${itemName}`"
    class="w-44"
    @update:model-value="emit('change', $event as ValidationCause)"
  />
</template>
