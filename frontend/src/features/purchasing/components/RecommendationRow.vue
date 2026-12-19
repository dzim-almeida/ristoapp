<script setup lang="ts">
import { Clock, Plus } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { Recommendation } from '../types'
import { dailyText, forecastBadge } from '../utils'

const { recommendation, generatedAt, phone = false, disabled = false } = defineProps<{
  recommendation: Recommendation
  generatedAt: string
  phone?: boolean
  /** The purchase is at the limit of lines. */
  disabled?: boolean
}>()

const emit = defineEmits<{ include: [] }>()

const badge = computed(() => forecastBadge(recommendation, generatedAt))
const unit = computed(() => UNIT_LABELS[recommendation.item.unit])
const meta = computed(() => [recommendation.item.sku, recommendation.category].filter(Boolean).join(' · '))
</script>

<template>
  <li class="rounded-xl border border-amber-border bg-surface px-4 py-3" :data-key="recommendation.item.id">
    <div class="flex gap-4" :class="phone ? 'flex-col' : 'items-center'">
      <div class="min-w-0 flex-1">
        <p class="truncate font-semibold text-text" :title="recommendation.item.name">{{ recommendation.item.name }}</p>
        <p class="truncate text-xs text-text-muted">{{ meta }}</p>
      </div>
      <div class="flex flex-wrap items-center gap-x-6 gap-y-2" :class="phone ? '' : 'justify-end'">
        <div :class="phone ? '' : 'text-right'" data-part="stock">
          <p class="text-sm font-semibold text-text tabular-nums">{{ formatDecimal(recommendation.projected_balance) }} {{ unit }}</p>
          <p class="text-xs text-text-muted">estoque</p>
        </div>
        <div :class="phone ? '' : 'text-right'" data-part="daily">
          <p class="text-sm font-semibold text-text tabular-nums">{{ dailyText(recommendation) }}</p>
          <p class="text-xs text-text-muted">uso médio</p>
        </div>
        <div data-part="badge">
          <BaseBadge tone="amber"><Clock class="size-3.5" aria-hidden="true" />{{ badge.label }}</BaseBadge>
          <p class="mt-0.5 text-xs text-text-muted">{{ badge.detail }}</p>
        </div>
      </div>
      <BaseButton
        variant="secondary"
        size="sm"
        :class="phone ? 'w-full' : ''"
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
