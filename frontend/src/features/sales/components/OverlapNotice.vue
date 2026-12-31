<script setup lang="ts">
import { Clock } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseCheckbox } from '@/shared/components'

import type { Overlap, PostingPeriod } from '../types'
import { formatPeriod, overlapDays } from '../utils'

// Every posting received is listed, up to ten, with the box that declares them other sales (Sales 29;
// Sales 37 §8.4)
const {
  period,
  overlaps,
  total = 0,
} = defineProps<{
  period: PostingPeriod
  overlaps: Overlap[]
  /** All the overlapping postings; `overlaps` brings up to ten (Sales 27). */
  total?: number
}>()

/** "São vendas diferentes": born unmarked, never on its own (Sales 29 D2). */
const sameSales = defineModel<boolean>('sameSales', { default: false })

const lines = computed(() =>
  overlaps.map((overlap) => {
    const days = overlapDays(period, overlap)
    // "de 10/12 a 13/12" opens the sentence
    return `${days.charAt(0).toUpperCase()}${days.slice(1)} já ${days.includes(' ') ? 'estão' : 'está'} no lançamento ${overlap.code} (${formatPeriod(overlap.period_start, overlap.period_end)}).`
  }),
)
const others = computed(() => Math.max(total - overlaps.length, 0))
</script>

<template>
  <BaseAlert
    v-if="overlaps.length > 0"
    tone="warning"
    :icon="Clock"
    title="Já existem vendas lançadas em parte desse período"
    live
    data-part="overlap"
  >
    <!-- Never a block (decision 24): without the declaration, the revenue of these days counts twice -->
    <p v-for="line in lines" :key="line">{{ line }}</p>
    <p v-if="others > 0" data-part="others">
      {{
        others === 1
          ? 'Há mais 1 lançamento nesses dias. Confirme o outro no detalhe deste lançamento.'
          : `Há mais ${others} lançamentos nesses dias. Confirme os outros no detalhe deste lançamento.`
      }}
    </p>
    <p class="mt-2">
      Você pode lançar mesmo assim. Se os dois tiverem as mesmas vendas, o faturamento desses dias conta em dobro: cancele um deles.
      Se forem vendas diferentes, marque abaixo.
    </p>
    <BaseCheckbox v-model="sameSales" hint="Por exemplo, um relatório do salão e outro do delivery.">
      São vendas diferentes
    </BaseCheckbox>
  </BaseAlert>
</template>
