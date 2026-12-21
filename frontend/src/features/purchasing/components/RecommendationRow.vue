<script setup lang="ts">
import { Clock, Plus } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton } from '@/shared/components'

import { RECOMMENDATION_COLUMNS } from '../constants'
import type { Recommendation } from '../types'
import { dailyText, forecastBadge, formatUnitQuantity } from '../utils'

const { recommendation, generatedAt, phone = false, disabled = false } = defineProps<{
  recommendation: Recommendation
  generatedAt: string
  phone?: boolean
  /** The purchase is at the limit of lines. */
  disabled?: boolean
}>()

const emit = defineEmits<{ include: [] }>()

const badge = computed(() => forecastBadge(recommendation, generatedAt))
const meta = computed(() => [recommendation.item.sku, recommendation.category].filter(Boolean).join(' · '))
</script>

<template>
  <li class="rounded-xl border border-primary-soft-border bg-surface px-4 py-3" :data-key="recommendation.item.id">
    <div :class="phone ? 'flex flex-col gap-3' : ['grid items-center gap-4', RECOMMENDATION_COLUMNS]">
      <div class="min-w-0">
        <p class="truncate font-semibold text-text" :title="recommendation.item.name">{{ recommendation.item.name }}</p>
        <p class="truncate text-xs text-text-muted">{{ meta }}</p>
      </div>
      <!-- Wide: the three values are cells of the grid, named by the header row (sr-only for a reader); phone: a wrapped line with the names under -->
      <div :class="phone ? 'flex flex-wrap items-start gap-x-6 gap-y-2' : 'contents'">
        <div :class="phone ? '' : 'text-right'" data-part="stock">
          <p class="text-sm font-semibold text-text tabular-nums">{{ formatUnitQuantity(recommendation.projected_balance, recommendation.item.unit) }}</p>
          <p :class="phone ? 'text-xs text-text-muted' : 'sr-only'">estoque</p>
        </div>
        <div :class="phone ? '' : 'text-right'" data-part="daily">
          <p class="text-sm font-semibold text-text tabular-nums">{{ dailyText(recommendation) }}</p>
          <p :class="phone ? 'text-xs text-text-muted' : 'sr-only'">uso médio</p>
        </div>
        <div data-part="badge" class="min-w-0">
          <BaseBadge tone="amber"><Clock class="size-3.5" aria-hidden="true" />{{ badge.label }}</BaseBadge>
          <p class="mt-0.5 truncate text-xs text-text-muted">{{ badge.detail }}</p>
        </div>
      </div>
      <BaseButton
        variant="secondary"
        size="sm"
        class="w-full"
        :leading-icon="Plus"
        :disabled="disabled"
        :aria-label="`Incluir ${recommendation.item.name} na compra`"
        @click="emit('include')"
      >
        Incluir
      </BaseButton>
    </div>
  </li>
</template>
