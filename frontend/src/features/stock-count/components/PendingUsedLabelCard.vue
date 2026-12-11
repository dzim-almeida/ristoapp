<script setup lang="ts">
// F14n-A2 (1848:7854): a used label found in the fridge. "Estornar leitura" registers the reversal of
// the reading (D5, D06c-3b; the stock moves in the validation); "Justificar" keeps it used (F04n).
// A label that left by loss, discard or count only takes the justification (Stock-Count 32 §10.3).
import { CircleCheck, Pencil, Undo2 } from '@lucide/vue'

import { BaseButton } from '@/shared/components'

import type { LabelResolution } from '../composables/useReviewState'

const { resolution = null, reversible = true } = defineProps<{ resolution?: LabelResolution | null; reversible?: boolean }>()
const emit = defineEmits<{ reverse: []; justify: []; undo: []; cancel: [] }>()

const resolvedText = (value: LabelResolution) => (value.kind === 'reversal' ? 'Estorno registrado' : 'Justificada')
</script>

<template>
  <div v-if="resolution" class="flex items-center justify-between gap-3">
    <span data-part="resolution" class="inline-flex items-center gap-1.5 text-sm font-semibold text-success-text">
      <CircleCheck class="size-4" aria-hidden="true" />{{ resolvedText(resolution) }}
    </span>
    <BaseButton variant="ghost" size="sm" :leading-icon="Undo2" @click="emit('undo')">Desfazer</BaseButton>
  </div>
  <div v-else class="flex flex-col gap-2">
    <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
      <BaseButton v-if="reversible" :leading-icon="Undo2" @click="emit('reverse')">Estornar leitura</BaseButton>
      <BaseButton variant="secondary" :leading-icon="Pencil" @click="emit('justify')">Justificar</BaseButton>
    </div>
    <BaseButton variant="ghost" size="sm" class="self-start" @click="emit('cancel')">Cancelar</BaseButton>
  </div>
</template>
