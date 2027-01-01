<script setup lang="ts">
// The number pad of the measure mode (Stock-Count 70 §6.2): the keyboard of the phone never opens over the measurement.
import { Delete } from '@lucide/vue'

import { DIGIT_KEYS, type KeypadKey } from '../utils'

const { decimals = true, disabled = false } = defineProps<{
  /** false: grams and milliliters are whole. */
  decimals?: boolean
  disabled?: boolean
}>()

const emit = defineEmits<{ press: [key: KeypadKey] }>()

const DIGITS = DIGIT_KEYS.slice(0, 9)
const key =
  'flex h-[clamp(2.75rem,7.5dvh,4rem)] touch-manipulation items-center justify-center rounded-xl border border-border bg-surface-muted text-2xl font-semibold text-text select-none focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none active:bg-surface-strong disabled:opacity-40 landscape:h-[clamp(2.75rem,13.5dvh,4rem)]'
</script>

<template>
  <!-- mousedown.prevent: a tap does not take the focus from the item -->
  <div role="group" aria-label="Teclado numérico" class="grid grid-cols-3 gap-1.5" @mousedown.prevent>
    <button v-for="digit in DIGITS" :key="digit" type="button" :class="key" :disabled="disabled" @click="emit('press', digit)">{{ digit }}</button>
    <button type="button" :class="key" aria-label="Vírgula" :disabled="disabled || !decimals" @click="emit('press', ',')">,</button>
    <button type="button" :class="key" :disabled="disabled" @click="emit('press', '0')">0</button>
    <button type="button" :class="key" aria-label="Apagar" :disabled="disabled" @click="emit('press', 'backspace')">
      <Delete class="size-6 text-text-body" aria-hidden="true" />
    </button>
  </div>
</template>
