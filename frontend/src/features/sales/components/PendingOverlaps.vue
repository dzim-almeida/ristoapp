<script setup lang="ts">
import { computed } from 'vue'

import { BaseAlert, BaseButton, BaseLink } from '@/shared/components'

import { POSTING_ROUTE_NAME } from '../constants'
import type { Overlap, PostingDetail } from '../types'
import { formatPeriod, overlapDays } from '../utils'

/** The repeated periods of a confirmed posting that nobody declared (Sales 29 §8.3). */
const { posting, busy = false } = defineProps<{ posting: PostingDetail; busy?: boolean }>()

const emit = defineEmits<{ confirm: [overlap: Overlap] }>()

const rows = computed(() =>
  posting.pending_overlaps.map((overlap) => ({
    overlap,
    detail: ` (${formatPeriod(overlap.period_start, overlap.period_end)}): ${overlapDays(
      { start: posting.period_start, end: posting.period_end },
      overlap,
    )} em comum`,
  })),
)
const more = computed(() => posting.pending_overlaps_total - posting.pending_overlaps.length)
</script>

<template>
  <BaseAlert v-if="rows.length > 0" tone="warning" title="Período repetido com outro lançamento" live data-part="pending-overlaps">
    <p>
      O CMV % e o consumo esperado das contagens desses dias não aparecem até você resolver. Se for a mesma venda, cancele um dos
      lançamentos.
    </p>
    <ul class="mt-3 flex flex-col gap-3">
      <li v-for="row in rows" :key="row.overlap.posting_id" class="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <span>
          <BaseLink :to="{ name: POSTING_ROUTE_NAME, params: { postingId: row.overlap.posting_id } }" variant="inline">
            {{ row.overlap.code }}</BaseLink
          >{{ row.detail }}
        </span>
        <BaseButton variant="secondary" size="sm" class="self-start sm:self-auto" :disabled="busy" @click="emit('confirm', row.overlap)">
          São vendas diferentes
        </BaseButton>
      </li>
    </ul>
    <p v-if="more > 0" class="mt-3">e mais {{ more }} {{ more === 1 ? 'lançamento' : 'lançamentos' }}. Eles aparecem aqui depois destes.</p>
  </BaseAlert>
</template>
