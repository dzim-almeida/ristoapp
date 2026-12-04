<script setup lang="ts">
import { CalendarDays, FileText, Info, RefreshCcw } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseBadge, BaseTooltip } from '@/shared/components'

import { correctionNotice } from '../composables/useOrderLabelUses'

import type { Order } from '../types'
import { formatDateTime, openedFor, percentBelow } from '../utils'
import { LOSS_BADGE, LOW_YIELD_BADGE } from './order-status-presentation'
import OrderStatusBadge from './OrderStatusBadge.vue'

const { order, now = new Date() } = defineProps<{
  order: Order
  /** Clock of "aberta há…" (tests and stories pass a fixed one). */
  now?: Date
}>()

/** A label read in the order was given back after the completion (count decision 125). */
const corrected = computed(() => order.lot?.origin_corrected === true)
const notice = computed(() => (corrected.value ? correctionNotice(order) : null))
</script>

<template>
  <!-- Figma 480:868: the recipe name as the title; "Parte da #OP…" becomes the code, the opening
       and the author (decision 34) -->
  <header data-part="order-header">
    <div class="flex flex-wrap items-center gap-3">
      <h1 id="order-title" class="text-3xl font-bold tracking-tight text-text">{{ order.recipe.name }}</h1>
      <OrderStatusBadge :status="order.status" />
      <BaseBadge v-if="order.cancel_kind === 'loss'" :tone="LOSS_BADGE.tone" :icon="LOSS_BADGE.icon" shape="pill">
        {{ LOSS_BADGE.label }}
      </BaseBadge>
      <BaseBadge v-if="corrected" data-part="origin-corrected" tone="info" :icon="RefreshCcw" shape="pill">Origem corrigida</BaseBadge>
      <BaseTooltip v-if="order.low_yield && order.yield_variance_percent" :text="`Rendeu ${percentBelow(order.yield_variance_percent)}% abaixo do previsto`">
        <span tabindex="0" class="inline-flex rounded-full focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none">
          <BaseBadge :tone="LOW_YIELD_BADGE.tone" :icon="LOW_YIELD_BADGE.icon" shape="pill">{{ LOW_YIELD_BADGE.label }}</BaseBadge>
        </span>
      </BaseTooltip>
    </div>
    <p class="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-text-muted">
      <FileText class="size-4" aria-hidden="true" />
      <span class="font-mono font-bold text-primary">{{ order.code }}</span>
      <span aria-hidden="true">·</span>
      <CalendarDays class="size-4 text-primary" aria-hidden="true" />
      <span data-part="opened">Aberta em {{ formatDateTime(order.created_at) }} por {{ order.author_name }}</span>
      <template v-if="order.status === 'pending'">
        <span aria-hidden="true">·</span>
        <span data-part="opened-for">{{ openedFor(order.created_at, now) }}</span>
      </template>
    </p>
    <p v-if="order.closed_at" data-part="closed" class="mt-1 text-sm text-text-muted">
      {{ order.status === 'completed' ? 'Concluída' : 'Cancelada' }} em {{ formatDateTime(order.closed_at) }}
      <template v-if="order.closed_by_name">por {{ order.closed_by_name }}</template>
    </p>
    <BaseAlert v-if="notice" data-part="correction-notice" :icon="Info" title="Origem corrigida" class="mt-4">{{ notice }}</BaseAlert>
  </header>
</template>
