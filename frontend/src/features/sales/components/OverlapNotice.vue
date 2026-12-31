<script setup lang="ts">
import { Clock } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseCheckbox } from '@/shared/components'

import type { Overlap, PostingPeriod } from '../types'
import { formatPeriod, overlapDays } from '../utils'

const SHOWN = 3

const {
  period,
  overlaps,
  total = 0,
  consequence = false,
} = defineProps<{
  period: PostingPeriod
  overlaps: Overlap[]
  /** All the overlapping postings; `overlaps` brings up to ten (Sales 27). */
  total?: number
  /** The review: every one of them is listed, with the box that declares them other sales (Sales 29). */
  consequence?: boolean
}>()

/** "São vendas diferentes": born unmarked, never on its own (Sales 29 D2). */
const sameSales = defineModel<boolean>('sameSales', { default: false })

// The review declares only what it shows: it shows everything it received
const shown = computed(() => (consequence ? overlaps : overlaps.slice(0, SHOWN)))
const lines = computed(() =>
  shown.value.map(
    (overlap) =>
      `${overlapDays(period, overlap)} já ${overlapDays(period, overlap).includes(' ') ? 'estão' : 'está'} no lançamento ${overlap.code} (${formatPeriod(overlap.period_start, overlap.period_end)}).`,
  ),
)
const more = computed(() => overlaps.length - shown.value.length)
const others = computed(() => (consequence ? Math.max(total - overlaps.length, 0) : 0))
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
    <!-- Never a block (decision 24): without the declaration, the counts of these days have no CMV % -->
    <p v-for="line in lines" :key="line">{{ line }}</p>
    <p v-if="more > 0">e mais {{ more }} {{ more === 1 ? 'lançamento' : 'lançamentos' }}.</p>
    <template v-if="consequence">
      <p v-if="others > 0" data-part="others">
        {{
          others === 1
            ? 'Há mais 1 lançamento nesses dias. Confirme o outro no detalhe deste lançamento.'
            : `Há mais ${others} lançamentos nesses dias. Confirme os outros no detalhe deste lançamento.`
        }}
      </p>
      <p class="mt-2">
        Você pode lançar mesmo assim. Mas o CMV % e o consumo esperado das contagens desses dias só aparecem depois que você confirmar
        que são vendas diferentes ou cancelar um dos lançamentos.
      </p>
      <BaseCheckbox v-model="sameSales" hint="Marque se os lançamentos acima não repetem as mesmas vendas (salão e delivery, por exemplo).">
        São vendas diferentes
      </BaseCheckbox>
    </template>
  </BaseAlert>
</template>
