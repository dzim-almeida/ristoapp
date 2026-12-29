<script setup lang="ts">
import { computed } from 'vue'

import { BaseSkeleton } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import { useItemLots } from '../composables/useItemLots'
import type { Unit } from '../types'
import { formatDate } from '../utils'

const props = defineProps<{ executionId: string; itemId: string; itemName: string }>()

// Read when the band opens (§9.4), only for the semi-prepared
const lots = useItemLots(
  computed(() => props.executionId),
  computed(() => props.itemId),
  computed(() => true),
)
const unitLabel = (unit: string) => UNIT_LABELS[unit as Unit] ?? unit
</script>

<template>
  <div data-part="item-lots" class="flex flex-col gap-2 bg-surface-muted/40 px-4 py-3">
    <p class="text-xs text-text-muted">
      <span class="font-semibold text-text">Lotes de {{ itemName }} ({{ lots.data.value?.length ?? '…' }})</span>
      · só leitura, sem comparação com o físico
    </p>
    <div v-if="lots.isPending.value" class="flex flex-col gap-2" aria-hidden="true">
      <BaseSkeleton v-for="n in 2" :key="n" width="w-full" height="h-9" />
    </div>
    <p v-else-if="lots.isError.value" class="text-xs text-text-muted">Não foi possível carregar os lotes.</p>
    <p v-else-if="(lots.data.value ?? []).length === 0" class="text-xs text-text-muted">Nenhum lote com saldo.</p>
    <ul v-else class="flex flex-col gap-2">
      <li
        v-for="lot in lots.data.value"
        :key="lot.id"
        data-part="lot"
        class="grid grid-cols-3 items-center gap-3 rounded-lg border border-border bg-surface px-3 py-2 text-sm"
      >
        <span class="font-semibold text-text">{{ lot.code }}</span>
        <span class="text-center text-text-body">Validade {{ formatDate(lot.expires_at) }}</span>
        <span class="text-right font-semibold text-text">{{ formatDecimal(lot.balance, { minPlaces: 3 }) }} {{ unitLabel(lot.item.unit) }}</span>
      </li>
    </ul>
  </div>
</template>
