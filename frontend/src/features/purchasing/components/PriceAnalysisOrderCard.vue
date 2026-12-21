<script setup lang="ts">
import { Info, Pencil, Truck, X } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed } from 'vue'

import { BaseBadge, BaseCard, BaseIconTile, BaseTable, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { NO_SUPPLIER_LABEL } from '../constants'
import type { PriceAnalysisLine, PriceAnalysisOrder } from '../types'
import {
  analysisItemMeta,
  analysisItemsNoun,
  analysisQuantityText,
  comparedLinesCount,
  impactTone,
  priceEffectText,
  signedMoney,
  signedPercent,
  signedUnitMoney,
  unitMoneyText,
} from '../utils'

const { order, lines } = defineProps<{ order: PriceAnalysisOrder; lines: PriceAnalysisLine[] }>()

const phone = useMediaQuery('(max-width: 639px)')

const name = computed(() => order.supplier?.name ?? NO_SUPPLIER_LABEL)
const effect = computed(() => priceEffectText(order, comparedLinesCount(lines), 'order'))

const columns = (): TableColumn[] => [
  { key: 'item', label: 'Insumo' },
  { key: 'received', label: 'Recebido' },
  { key: 'reference', label: 'Referência', align: 'end' },
  { key: 'paid', label: 'Pago', align: 'end' },
  { key: 'difference', label: 'Diferença por un.', align: 'end' },
  { key: 'impact', label: 'Impacto', align: 'end' },
]

const TONE_TEXT = { danger: 'text-danger-text', success: 'text-success-text', neutral: 'text-text-muted' } as const
const cameNot = (line: PriceAnalysisLine) => line.status === 'cancelled'
const compared = (line: PriceAnalysisLine) => !cameNot(line) && line.unit_difference !== null && line.price_impact !== null
const referenceText = (line: PriceAnalysisLine) => (line.reference_price === null ? null : unitMoneyText(line.reference_price, line.item.unit))
const paidUnit = (line: PriceAnalysisLine) => (line.paid_unit_price === null ? null : unitMoneyText(line.paid_unit_price, line.item.unit))
const received = (line: PriceAnalysisLine) =>
  line.received_quantity_display === null ? '—' : analysisQuantityText(line.received_quantity_display, line.item.unit)
const differenceText = (line: PriceAnalysisLine) => signedUnitMoney(line.unit_difference as string, line.item.unit)
</script>

<template>
  <BaseCard :data-order="order.supplier?.id ?? 'none'" data-part="analysis-order">
    <div class="flex flex-col gap-4">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div class="flex min-w-0 flex-1 items-center gap-3">
          <BaseIconTile :icon="Truck" :tone="order.supplier ? 'brand' : 'neutral'" />
          <div class="min-w-0">
            <h3 class="truncate text-base font-semibold text-text" data-part="order-name">{{ name }}</h3>
            <p class="text-xs text-text-muted" data-part="order-count">{{ analysisItemsNoun(lines.length) }}</p>
          </div>
        </div>
        <dl class="grid grid-cols-3 gap-4 sm:flex sm:gap-8" data-part="order-totals">
          <div>
            <dt class="text-xs text-text-muted">Estimado</dt>
            <dd class="text-sm font-semibold tabular-nums text-text">{{ formatMoney(order.estimated_total) }}</dd>
          </div>
          <div>
            <dt class="text-xs text-text-muted">Pago</dt>
            <dd class="text-sm font-semibold tabular-nums text-text">{{ formatMoney(order.paid_total) }}</dd>
          </div>
          <div>
            <dt class="text-xs text-text-muted">Diferença</dt>
            <dd class="text-sm font-semibold tabular-nums" :class="TONE_TEXT[impactTone(order.difference)]" data-part="order-difference">
              {{ signedMoney(order.difference) }}
            </dd>
          </div>
        </dl>
      </div>

      <div class="[&>div]:rounded-xl">
        <BaseTable :columns="columns()" :rows="lines" :row-key="(row: PriceAnalysisLine) => row.purchase_item_id" :stacked="phone" :caption="`Análise de preços de ${name}`">
          <template #cell-item="{ row }">
            <div class="min-w-0 max-w-64">
              <p class="truncate font-semibold text-text" :title="row.item.name">{{ row.item.name }}</p>
              <p v-if="analysisItemMeta(row.item)" class="mt-0.5 text-xs text-text-muted">{{ analysisItemMeta(row.item) }}</p>
              <div v-if="row.corrected || row.received_without_supplier" class="mt-1.5 flex flex-wrap gap-1.5">
                <BaseBadge v-if="row.corrected" tone="info" :icon="Pencil">Valor corrigido</BaseBadge>
                <BaseBadge v-if="row.received_without_supplier" tone="neutral">Recebido sem fornecedor</BaseBadge>
              </div>
            </div>
          </template>
          <template #cell-received="{ row }">
            <BaseBadge v-if="cameNot(row)" tone="neutral" :icon="X">Não veio</BaseBadge>
            <span v-else class="tabular-nums text-text">{{ received(row) }}</span>
          </template>
          <template #cell-reference="{ row }">
            <BaseBadge v-if="referenceText(row) === null" tone="amber">Sem referência</BaseBadge>
            <span v-else class="tabular-nums text-text">{{ referenceText(row) }}</span>
          </template>
          <template #cell-paid="{ row }">
            <span v-if="cameNot(row)" class="text-text-muted">—</span>
            <div v-else class="tabular-nums">
              <p class="text-text">{{ paidUnit(row) }}</p>
              <p class="mt-0.5 text-xs text-text-muted">{{ formatMoney(row.paid_total) }}</p>
            </div>
          </template>
          <template #cell-difference="{ row }">
            <p v-if="cameNot(row)" class="max-w-48 whitespace-normal text-xs text-text-muted" data-part="cancel-reason">{{ row.cancel_reason }}</p>
            <div v-else-if="compared(row)" class="tabular-nums">
              <p :class="TONE_TEXT[impactTone(row.unit_difference)]">{{ differenceText(row) }}</p>
              <p class="mt-0.5 text-xs text-text-muted">{{ signedPercent(row.unit_difference_percent) }}</p>
            </div>
            <span v-else class="text-text-muted">—</span>
          </template>
          <template #cell-impact="{ row }">
            <span v-if="cameNot(row)" class="text-xs text-text-muted">fora dos totais</span>
            <BaseBadge v-else-if="compared(row)" :tone="impactTone(row.price_impact)">{{ signedMoney(row.price_impact as string) }}</BaseBadge>
            <span v-else class="text-text-muted">—</span>
          </template>

          <!-- Phone: one card per line (Purchasing 19 §9.4) -->
          <template #card="{ row }">
            <div class="flex flex-col gap-1.5 p-4">
              <div class="min-w-0">
                <p class="truncate font-semibold text-text" :title="row.item.name">{{ row.item.name }}</p>
                <p v-if="analysisItemMeta(row.item)" class="mt-0.5 text-xs text-text-muted">{{ analysisItemMeta(row.item) }}</p>
              </div>
              <div v-if="row.corrected || row.received_without_supplier || cameNot(row)" class="flex flex-wrap gap-1.5">
                <BaseBadge v-if="cameNot(row)" tone="neutral" :icon="X">Não veio</BaseBadge>
                <BaseBadge v-if="row.corrected" tone="info" :icon="Pencil">Valor corrigido</BaseBadge>
                <BaseBadge v-if="row.received_without_supplier" tone="neutral">Recebido sem fornecedor</BaseBadge>
              </div>
              <template v-if="cameNot(row)">
                <p class="text-sm text-text-muted">Referência: {{ referenceText(row) ?? 'Sem referência' }}</p>
                <p v-if="row.cancel_reason" class="text-sm text-text-muted">{{ row.cancel_reason }}</p>
                <p class="text-xs text-text-muted">fora dos totais</p>
              </template>
              <template v-else>
                <p class="text-sm text-text-muted">
                  Recebido {{ received(row) }} · Referência
                  <BaseBadge v-if="referenceText(row) === null" tone="amber">Sem referência</BaseBadge>
                  <span v-else class="tabular-nums text-text">{{ referenceText(row) }}</span>
                </p>
                <p class="text-sm text-text-muted">
                  Pago <span class="tabular-nums text-text">{{ paidUnit(row) }}</span> ·
                  <span class="tabular-nums text-text">{{ formatMoney(row.paid_total) }}</span>
                </p>
                <template v-if="compared(row)">
                  <p class="text-sm text-text-muted">
                    Diferença
                    <span class="tabular-nums" :class="TONE_TEXT[impactTone(row.unit_difference)]">{{ differenceText(row) }} ({{ signedPercent(row.unit_difference_percent) }})</span>
                  </p>
                  <p class="flex items-center gap-1.5 text-sm text-text-muted">
                    Impacto <BaseBadge :tone="impactTone(row.price_impact)">{{ signedMoney(row.price_impact as string) }}</BaseBadge>
                  </p>
                </template>
              </template>
            </div>
          </template>
        </BaseTable>
      </div>

      <p class="flex items-center gap-1.5 text-sm text-text-body" data-part="order-effect">
        <Info class="size-4 shrink-0 text-text-muted" aria-hidden="true" />{{ effect }}
      </p>
    </div>
  </BaseCard>
</template>
