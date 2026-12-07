<script setup lang="ts">
// Losses by cause of the cycle (Dashboard 08 §7.5): one bar split by the value of each cause. The
// causes are not links: the Transactions screen has no shortcut per cause (decision D7).
import { BaseEmptyState } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import type { LossesBlock } from '../schemas/financial.schema'
import type { CycleRef } from '../types'
import { LOSS_CATEGORY_COLORS, LOSS_CATEGORY_LABELS, lossCategoryKey } from '../constants'
import { isZeroValue } from '../utils'

import CycleSelect from './CycleSelect.vue'

const props = defineProps<{ losses: LossesBlock; cycles: CycleRef[] }>()
const emit = defineEmits<{ select: [executionId: string | undefined] }>()

const rows = () =>
  props.losses.by_category.map((item) => ({
    ...item,
    key: lossCategoryKey(item.category),
    label: LOSS_CATEGORY_LABELS[lossCategoryKey(item.category)],
    color: LOSS_CATEGORY_COLORS[lossCategoryKey(item.category)],
  }))

const warning = () => {
  const count = props.losses.without_value_count
  if (count === 0) return ''
  return count === 1 ? '1 perda antiga, sem valor, fica fora do total' : `${count} perdas antigas, sem valor, ficam fora do total`
}
</script>

<template>
  <article class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex items-start justify-between gap-3">
      <div class="flex flex-col gap-1">
        <p class="text-xs font-semibold tracking-wide text-text-muted uppercase">Perdas por causa</p>
        <p class="text-2xl font-bold text-text">{{ formatMoney(props.losses.total_value) }}</p>
      </div>
      <CycleSelect compact :cycles="props.cycles" :selected="props.losses.cycle.execution_id" @select="(id) => emit('select', id)" />
    </div>

    <p v-if="warning()" class="text-sm text-amber">{{ warning() }}</p>

    <template v-if="rows().length > 0">
      <div class="flex h-3 w-full overflow-hidden rounded-full bg-surface-subtle" role="img" aria-label="Perdas por causa no ciclo">
        <div
          v-for="row in rows().filter((item) => !isZeroValue(item.value))"
          :key="row.key"
          :class="row.color"
          :style="{ flexGrow: row.value }"
          :title="`${row.label}: ${formatMoney(row.value)}`"
        />
      </div>
      <ul class="flex flex-col gap-2 text-sm">
        <li v-for="row in rows()" :key="row.key" class="flex items-center justify-between gap-3">
          <span class="flex items-center gap-2 text-text-body">
            <span class="size-2.5 rounded-full" :class="row.color" aria-hidden="true" />
            {{ row.label }}
          </span>
          <span class="font-medium text-text">{{ formatMoney(row.value) }}</span>
        </li>
      </ul>
      <p class="text-xs text-text-muted">Cores identificam causas, não gravidade.</p>
    </template>
    <BaseEmptyState v-else title="Nenhuma perda declarada no ciclo" />
  </article>
</template>
