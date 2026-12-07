<script setup lang="ts">
// "Estoque abaixo do mínimo" (Dashboard 09 §5.2): zeroed and with balance, the two parts sum to the total
import { computed } from 'vue'

import { BaseBadge } from '@/shared/components'
import CardEmpty from './CardEmpty.vue'

import type { Stock } from '../schemas/stock.schema'

import TimeBasisChip from './TimeBasisChip.vue'

const props = defineProps<{ belowMinimum: Stock['below_minimum'] }>()

const zero = computed(() => props.belowMinimum.total === 0)
</script>

<template>
  <article class="flex flex-col gap-4 rounded-xl border border-border bg-surface p-5">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2">
        <h3 class="text-[15px] font-bold text-text">Estoque abaixo do mínimo</h3>
        <TimeBasisChip text="Hoje" />
      </div>
      <BaseBadge v-if="!zero" tone="neutral" size="md">{{ props.belowMinimum.total }} insumos</BaseBadge>
    </div>

    <CardEmpty v-if="zero" title="Nenhum insumo abaixo do mínimo" />
    <div v-else class="grid grid-cols-2 gap-3">
      <div class="flex flex-col gap-1 rounded-lg bg-danger-soft p-3">
        <span class="text-2xl font-bold text-danger-text">{{ props.belowMinimum.out_of_stock }}</span>
        <span class="text-sm text-text-body">Zerados</span>
      </div>
      <div class="flex flex-col gap-1 rounded-lg bg-amber-soft p-3">
        <span class="text-2xl font-bold text-amber">{{ props.belowMinimum.below_minimum_with_balance }}</span>
        <span class="text-sm text-text-body">Com saldo, abaixo do mínimo</span>
      </div>
    </div>
  </article>
</template>
