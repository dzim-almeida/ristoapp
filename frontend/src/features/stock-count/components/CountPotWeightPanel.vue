<script setup lang="ts">
// "Pote lido: informe o peso" (E08b): the pot of a whole lot asks its weight at the reading. It takes
// the place of the camera, which stays paused (Stock-Count 19 §9.4).
import { Check, Info, Scale } from '@lucide/vue'
import { ref } from 'vue'

import { BaseAlert, BaseButton, BaseDecimalInput, BaseField, BaseIconTile, BaseSelect, type SelectOption } from '@/shared/components'

import { UNIT_LABELS } from '../constants'
import type { Unit } from '../types'

const { title, disabled = false } = defineProps<{
  /** What was read: the typed code or the portion of the QR. */
  title: string
  disabled?: boolean
}>()

const emit = defineEmits<{ save: [weight: string, unit: Unit]; skip: [] }>()

const UNITS: Unit[] = ['kg', 'g', 'l', 'ml']
const OPTIONS: SelectOption[] = UNITS.map((unit) => ({ value: unit, label: UNIT_LABELS[unit] }))

const weight = ref<string | null>(null)
const unit = ref<Unit>('kg')
const error = ref<string | null>(null)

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
        <p class="text-sm text-text-muted">Etiqueta do lote inteiro · {{ title }}</p>
      </div>
    </header>

    <div class="flex items-end gap-2">
      <BaseField label="Peso do conteúdo" :error="error ?? undefined" class="min-w-0 flex-1">
        <BaseDecimalInput v-model="weight" :places="3" :invalid="!!error" :disabled="disabled" @keydown.enter.prevent="save" />
      </BaseField>
      <BaseSelect v-model="unit" :options="OPTIONS" label="Unidade do peso" :disabled="disabled" class="w-28" :class="error && 'mb-6'" />
    </div>

    <BaseAlert tone="neutral" :icon="Info">Desconte o peso do pote vazio. Zero é um peso válido: o pote acabou.</BaseAlert>

    <div class="flex justify-end gap-2">
      <BaseButton variant="secondary" :disabled="disabled" @click="emit('skip')">Não ler</BaseButton>
      <BaseButton :leading-icon="Check" :disabled="disabled" @click="save">Salvar e continuar lendo</BaseButton>
    </div>
  </section>
</template>
