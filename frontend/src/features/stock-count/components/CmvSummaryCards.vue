<script setup lang="ts">
// The three cards of the CMV by cycle (G03a; Stock-Count 32 §10.5): the sum of the closed cycles, how many
// they are and how many were revised after the validation. No seal, no revenue (decisions 146 and 147).
import { Check } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { CmvCycles } from '../schemas/cmv.schema'

const { cmv } = defineProps<{ cmv: CmvCycles }>()

const revised = computed(() => cmv.cycles.filter((cycle) => cycle.revisions.length > 0).length)

const CARD = 'flex flex-col gap-1 rounded-2xl border border-border/90 bg-surface p-5 shadow-field'
const LABEL = 'text-2xs font-semibold tracking-wide text-text-muted uppercase'
</script>

<template>
  <dl data-part="cmv-cards" class="grid grid-cols-1 gap-4 md:grid-cols-3">
    <div :class="CARD">
      <div class="flex items-center justify-between gap-2">
        <dt :class="LABEL">CMV do período</dt>
        <BaseBadge data-part="cmv-seal" tone="success" shape="pill" :icon="Check">CMV fechado</BaseBadge>
      </div>
      <dd data-part="cmv-total" class="text-3xl font-bold text-text tabular-nums">{{ formatMoney(cmv.total ?? '0') }}</dd>
    </div>
    <div :class="CARD">
      <dt :class="LABEL">Ciclos fechados</dt>
      <dd data-part="cmv-cycles" class="text-3xl font-bold text-text tabular-nums">{{ cmv.cycles.length }}</dd>
    </div>
    <div :class="CARD">
      <dt :class="LABEL">Revisados</dt>
      <dd data-part="cmv-revised" class="text-2xl font-bold text-text tabular-nums">{{ revised }} {{ revised === 1 ? 'ciclo' : 'ciclos' }}</dd>
    </div>
  </dl>
</template>
