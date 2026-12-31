<script setup lang="ts">
import type { PeriodChoice, Periods } from '../types'
import PeriodField from './period/PeriodField.vue'

defineProps<{
  title: string
  /** undefined while it is not known. */
  description: string | undefined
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
      <h1 class="font-heading text-2xl leading-8 font-bold text-text sm:text-[28px] sm:leading-9">{{ title }}</h1>
      <p class="min-h-5 text-sm text-text-body">{{ description }}</p>
    </div>
    <PeriodField v-if="!hideField" :periods="periods" class="md:shrink-0" @select="$emit('select', $event)" />
  </header>
</template>
