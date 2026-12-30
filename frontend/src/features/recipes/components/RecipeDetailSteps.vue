<script setup lang="ts">
import { Clock, ListOrdered } from '@lucide/vue'

import { BaseSectionHeader } from '@/shared/components'

import type { Recipe } from '../types'
import { prepTimeText } from '../utils'

const { steps, prepTime = null } = defineProps<{
  steps: Recipe['steps']
  /** Minutes. */
  prepTime?: number | null
}>()
</script>

<template>
  <section class="flex flex-col gap-5" aria-labelledby="recipe-steps-title">
    <BaseSectionHeader id="recipe-steps-title" title="Modo de preparo" description="Passo a passo para a equipe repetir igual." :icon="ListOrdered" />
    <p v-if="prepTime" data-part="prep-time" class="flex items-center gap-2 text-sm text-text-body">
      <Clock class="size-4 text-text-muted" aria-hidden="true" />
      <span>Tempo de preparo: <strong class="font-semibold text-text">{{ prepTimeText(prepTime) }}</strong></span>
    </p>
    <p v-if="steps.length === 0" class="text-sm text-text-muted">Nenhum passo cadastrado.</p>
    <ol v-else class="flex flex-col gap-4">
      <li v-for="step in steps" :key="step.position" data-part="step" class="flex gap-3">
        <!-- The API counts from 0 -->
        <span class="flex size-7 shrink-0 items-center justify-center rounded-full bg-surface-subtle text-xs font-bold text-text-body tabular-nums">
          {{ step.position + 1 }}
        </span>
        <p class="min-w-0 pt-1 text-sm break-words whitespace-pre-line text-text">{{ step.text }}</p>
      </li>
    </ol>
  </section>
</template>
