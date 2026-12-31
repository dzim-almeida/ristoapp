<script setup lang="ts">
// "Pote lido: informe o peso" (E08b): the pot of a whole lot asks its weight at the reading. It takes
// the place of the camera, which stays paused (Stock-Count 19 §9.4).
import { Check, Info, Scale } from '@lucide/vue'
import { useEventListener } from '@vueuse/core'
import { computed, ref } from 'vue'

import { BaseAlert, BaseButton, BaseDecimalInput, BaseField, BaseIconTile, BaseSelect, type SelectOption } from '@/shared/components'

import { UNIT_LABELS } from '../constants'
import type { Unit } from '../types'
import { formatTyped, type KeypadKey, keypadKeyOf, pressKey, takesDecimals, toQuantity } from '../utils'
import MeasureKeypad from './MeasureKeypad.vue'

const { itemName = null, code = null, disabled = false, keypad = false } = defineProps<{
  /** The item of the pot, once the API says it. */
  itemName?: string | null
  /** The code of the lot, or the one typed. */
  code?: string | null
  disabled?: boolean
  /** The pad on the screen in the place of the field, so the keyboard of the phone does not open (Stock-Count 70). */
  keypad?: boolean
}>()

const emit = defineEmits<{ save: [weight: string, unit: Unit]; skip: [] }>()

const UNITS: Unit[] = ['kg', 'g', 'l', 'ml']
const OPTIONS: SelectOption[] = UNITS.map((unit) => ({ value: unit, label: UNIT_LABELS[unit] }))

const weight = ref<string | null>(null)
const unit = ref<Unit>('kg')
const error = ref<string | null>(null)

// --- with the pad ---------------------------------------------------------------------------------
const typed = ref('')
const decimals = computed(() => takesDecimals({ unit: unit.value, packageId: null }))
function press(key: KeypadKey): void {
  typed.value = pressKey(typed.value, key, { decimals: decimals.value })
  weight.value = toQuantity(typed.value)
  error.value = null
}
useEventListener(window, 'keydown', (event: KeyboardEvent) => {
  const key = keypad && !disabled ? keypadKeyOf(event.key) : null
  if (!key || event.ctrlKey || event.metaKey || event.altKey) return
  event.preventDefault()
  press(key)
})

function save(): void {
  if (weight.value === null || weight.value === '') {
    error.value = 'Informe o peso do conteúdo.'
    return
  }
  error.value = null
  emit('save', weight.value, unit.value)
}
</script>

<template>
  <section data-part="pot-weight" class="flex flex-col gap-4" aria-labelledby="pot-weight-title">
    <header class="flex items-start gap-3">
      <BaseIconTile :icon="Scale" tone="brand" />
      <div class="min-w-0">
        <h3 id="pot-weight-title" class="text-base font-semibold text-text">Pote lido: informe o peso</h3>
        <div aria-live="polite">
          <p v-if="itemName" data-part="pot-item" class="text-sm font-semibold text-text">{{ itemName }}</p>
          <p class="text-sm text-text-muted">{{ code ? `Lote inteiro · ${code}` : 'Lote inteiro' }}</p>
        </div>
        <p v-if="keypad" class="text-sm text-text-muted">Desconte o peso do pote vazio.</p>
      </div>
    </header>

    <template v-if="keypad">
      <p data-part="typed-weight" aria-live="polite" aria-atomic="true" class="text-center text-4xl leading-none font-bold text-text tabular-nums">
        <span class="sr-only">Peso do conteúdo: </span>{{ formatTyped(typed) || '–' }} <span class="text-base font-medium text-text-body">{{ UNIT_LABELS[unit] }}</span>
      </p>
      <div role="group" aria-label="Unidade do peso" class="flex gap-2">
        <button
          v-for="option in UNITS"
          :key="option"
          type="button"
          class="min-h-11 flex-1 touch-manipulation rounded-xl border text-sm font-semibold focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          :class="option === unit ? 'border-primary bg-primary-soft text-primary' : 'border-border bg-surface text-text-body'"
          :aria-pressed="option === unit"
          :disabled="disabled"
          @click="unit = option"
        >
          {{ UNIT_LABELS[option] }}
        </button>
      </div>
      <p v-if="error" role="alert" class="text-sm text-danger-text">{{ error }}</p>
      <MeasureKeypad :decimals="decimals" :disabled="disabled" @press="press" />
    </template>
    <div v-else class="flex items-end gap-2">
      <BaseField label="Peso do conteúdo" :error="error ?? undefined" class="min-w-0 flex-1">
        <BaseDecimalInput v-model="weight" :places="3" :invalid="!!error" :disabled="disabled" @keydown.enter.prevent="save" />
      </BaseField>
      <BaseSelect v-model="unit" :options="OPTIONS" label="Unidade do peso" :disabled="disabled" class="w-28" :class="error && 'mb-6'" />
    </div>

    <BaseAlert v-if="!keypad" tone="neutral" :icon="Info">Desconte o peso do pote vazio. Zero é um peso válido: o pote acabou.</BaseAlert>

    <div class="flex justify-end gap-2">
      <BaseButton variant="secondary" :disabled="disabled" @click="emit('skip')">Não ler</BaseButton>
      <BaseButton :leading-icon="Check" :disabled="disabled" :class="keypad && 'min-w-0 flex-1 px-2! whitespace-nowrap'" @click="save">{{ keypad ? 'Salvar peso' : 'Salvar e continuar lendo' }}</BaseButton>
    </div>
  </section>
</template>
