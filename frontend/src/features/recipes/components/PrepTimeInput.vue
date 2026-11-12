<script setup lang="ts">
import { Clock } from '@lucide/vue'

import { BaseInput } from '@/shared/components'

const { readonly = false, invalid = false } = defineProps<{
  readonly?: boolean
  invalid?: boolean
}>()

/** Two digits each, '' while empty (decision 39). */
const model = defineModel<{ hours: string; minutes: string }>({ required: true })
const emit = defineEmits<{ blur: [] }>()

const digits = (value: string | null | undefined) => (value ?? '').replace(/\D/g, '').slice(0, 2)
</script>

<template>
  <!-- "TEMPO DE PREPARO: 00 h : 35 m" of the Figma (431:48) -->
  <fieldset
    data-part="prep-time"
    class="relative flex max-w-full flex-wrap items-center gap-x-2 gap-y-1.5 rounded-lg border px-3 py-1.5"
    :class="invalid ? 'border-danger' : 'border-border'"
  >
    <legend class="sr-only">Tempo de preparo (opcional)</legend>
    <Clock class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
    <span class="text-2xs font-bold tracking-wider text-text-body uppercase" aria-hidden="true">Tempo de preparo (opcional):</span>
    <BaseInput
      :model-value="model.hours"
      name="prepHours"
      aria-label="Horas de preparo"
      inputmode="numeric"
      maxlength="2"
      placeholder="00"
      align="end"
      :readonly="readonly"
      class="w-14"
      @update:model-value="(value) => (model = { ...model, hours: digits(value) })"
      @blur="emit('blur')"
    />
    <span class="text-xs text-text-muted" aria-hidden="true">h :</span>
    <BaseInput
      :model-value="model.minutes"
      name="prepMinutes"
      aria-label="Minutos de preparo"
      inputmode="numeric"
      maxlength="2"
      placeholder="00"
      align="end"
      :readonly="readonly"
      :invalid="invalid"
      class="w-14"
      @update:model-value="(value) => (model = { ...model, minutes: digits(value) })"
      @blur="emit('blur')"
    />
    <span class="text-xs text-text-muted" aria-hidden="true">m</span>
  </fieldset>
</template>
