<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed, ref, toRef, watch } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseCard, BaseSkeleton } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { usePriceAnalysis } from '../composables/usePriceAnalysis'
import { ANALYSIS_ERROR_TEXT } from '../constants'
import { analysisOrderLines, compareTotals, impactTone, paidShareText, priceEffectText, restText, signedMoney } from '../utils'
import PriceAnalysisBar from './PriceAnalysisBar.vue'
import PriceAnalysisOrderCard from './PriceAnalysisOrderCard.vue'

const { purchaseId } = defineProps<{ purchaseId: string }>()

const emit = defineEmits<{ notCompleted: [] }>()

const { query, notCompleted } = usePriceAnalysis(toRef(() => purchaseId), ref(true))

const analysis = computed(() => query.data.value ?? null)
const errorMessage = computed(() => (query.isError.value ? toApiError(query.error.value).message || ANALYSIS_ERROR_TEXT : null))

// The purchase stopped being completed (another tab): the screen reads it again and the switch goes away
watch(notCompleted, (value) => {
  if (value) emit('notCompleted')
}, { immediate: true })

const TONE_TEXT = { danger: 'text-danger-text', success: 'text-success-text', neutral: 'text-text' } as const
const direction = computed(() => (analysis.value ? compareTotals(analysis.value.totals) : 0))
const share = computed(() => (analysis.value ? paidShareText(analysis.value.totals) : null))
const effect = computed(() => (analysis.value ? priceEffectText(analysis.value.totals, analysis.value.compared_count, 'purchase') : ''))
const rest = computed(() => (analysis.value ? restText(analysis.value) : null))
</script>

<template>
  <div class="flex flex-col gap-6" data-part="price-analysis" :aria-busy="query.isPending.value">
    <template v-if="query.isPending.value">
      <BaseCard data-part="analysis-loading">
        <div class="grid grid-cols-1 gap-6 sm:grid-cols-3">
          <BaseSkeleton v-for="n in 3" :key="n" shape="block" />
        </div>
      </BaseCard>
      <BaseSkeleton shape="block" height="h-48" />
    </template>

    <BaseAlert v-else-if="notCompleted" tone="info" data-part="analysis-not-completed">{{ errorMessage }}</BaseAlert>

    <BaseAlert v-else-if="query.isError.value" tone="danger" live data-part="analysis-error">
      <div class="flex flex-wrap items-center gap-3">
        <span>{{ errorMessage }}</span>
        <BaseButton variant="secondary" size="sm" @click="query.refetch()">Tentar novamente</BaseButton>
      </div>
    </BaseAlert>

    <template v-else-if="analysis">
      <BaseCard data-part="analysis-summary">
        <div class="flex flex-col gap-5">
          <dl class="grid grid-cols-1 divide-y divide-border sm:grid-cols-3 sm:divide-x sm:divide-y-0">
            <div class="py-3 first:pt-0 sm:px-6 sm:py-0 sm:first:pl-0">
              <dt class="text-sm font-medium text-text-muted">Estimado na compra</dt>
              <dd class="mt-1 text-2xl font-bold tabular-nums text-text" data-part="analysis-estimated">{{ formatMoney(analysis.totals.estimated_total) }}</dd>
              <dd class="mt-0.5 text-xs text-text-muted">preço de referência no Feito</dd>
            </div>
            <div class="py-3 sm:px-6 sm:py-0">
              <dt class="text-sm font-medium text-text-muted">Pago</dt>
              <dd class="mt-1 text-2xl font-bold tabular-nums text-text" data-part="analysis-paid">{{ formatMoney(analysis.totals.paid_total) }}</dd>
              <dd class="mt-0.5 text-xs text-text-muted">soma das entregas recebidas</dd>
            </div>
            <div class="py-3 last:pb-0 sm:px-6 sm:py-0">
              <dt class="text-sm font-medium text-text-muted">Diferença</dt>
              <dd
                class="mt-1 text-2xl font-bold tabular-nums"
                :class="TONE_TEXT[impactTone(analysis.totals.difference)]"
                data-part="analysis-difference"
                :data-tone="impactTone(analysis.totals.difference)"
              >
                {{ signedMoney(analysis.totals.difference) }}
              </dd>
              <dd class="mt-0.5 text-xs text-text-muted">pago − estimado</dd>
            </div>
          </dl>

          <div class="flex flex-col gap-2">
            <PriceAnalysisBar :estimated="analysis.totals.estimated_total" :paid="analysis.totals.paid_total" />
            <ul class="flex flex-wrap items-center gap-x-5 gap-y-1 text-sm text-text-body" data-part="analysis-legend">
              <template v-if="direction > 0">
                <li class="flex items-center gap-1.5"><span class="size-2.5 rounded-full bg-text-muted" aria-hidden="true" />Estimado {{ formatMoney(analysis.totals.estimated_total) }}</li>
                <li class="flex items-center gap-1.5"><span class="size-2.5 rounded-full bg-danger" aria-hidden="true" />Pago a mais {{ formatMoney(analysis.totals.difference.replace('-', '')) }}</li>
              </template>
              <template v-else-if="direction < 0">
                <li class="flex items-center gap-1.5"><span class="size-2.5 rounded-full bg-text-muted" aria-hidden="true" />Pago {{ formatMoney(analysis.totals.paid_total) }}</li>
                <li class="flex items-center gap-1.5">
                  <span class="size-2.5 rounded-full border border-border bg-border" aria-hidden="true" />Pago a menos {{ formatMoney(analysis.totals.difference.replace('-', '')) }}
                </li>
              </template>
              <li v-else class="flex items-center gap-1.5"><span class="size-2.5 rounded-full bg-text-muted" aria-hidden="true" />Estimado {{ formatMoney(analysis.totals.estimated_total) }}</li>
              <li v-if="share" class="text-text-muted" data-part="share">{{ share }}</li>
            </ul>
          </div>

          <div class="flex gap-2.5 rounded-xl bg-surface-muted p-4 text-sm text-text-body" data-part="analysis-explanation">
            <Info class="mt-0.5 size-4 shrink-0 text-text-muted" aria-hidden="true" />
            <div class="flex flex-col gap-1">
              <p data-part="price-effect">{{ effect }}</p>
              <p v-if="rest" class="text-text-muted" data-part="rest">{{ rest }}</p>
            </div>
          </div>
        </div>
      </BaseCard>

      <PriceAnalysisOrderCard v-for="order in analysis.orders" :key="order.supplier?.id ?? 'none'" :order="order" :lines="analysisOrderLines(analysis, order)" />
    </template>
  </div>
</template>
