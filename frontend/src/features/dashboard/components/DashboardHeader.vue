<script setup lang="ts">
import type { PeriodChoice, Periods } from '../types'
import PeriodField from './period/PeriodField.vue'

defineProps<{
  /** undefined while they load. */
  periods: Periods | undefined
  /** Without the periods there is nothing to choose. */
  hideField?: boolean
}>()
defineEmits<{ select: [choice: PeriodChoice] }>()
</script>

<template>
  <header class="flex flex-col gap-x-6 gap-y-3.5 md:flex-row md:items-center md:justify-between">
    <div class="flex min-w-0 flex-col gap-0.5">
      <h1 class="font-heading text-[28px] leading-9 font-bold text-text">Painel</h1>
      <p class="text-sm text-text-body">Como o restaurante foi no período e onde perdeu dinheiro.</p>
    </div>
    <PeriodField v-if="!hideField" :periods="periods" class="md:shrink-0" @select="$emit('select', $event)" />
  </header>
</template>
