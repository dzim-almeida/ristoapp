<script setup lang="ts">
import { ClipboardList, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseCard, BaseSectionHeader } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import type { Item } from '../types'
import { formatQuantity } from '../utils'

const { item } = defineProps<{ item: Item }>()

// The order page, written as text: features do not import each other (D3, as the recipe link)
const ORDER_ROUTE_NAME = 'producao-ordem'

/** A loss or an adjustment may take the balance under the reservations (production decision 5). */
const belowReserved = computed(() => compareDecimal(item.stock, item.reserved_quantity) < 0)
</script>

<template>
  <!-- Only with reservations: without pending orders free equals the balance (D1) -->
  <BaseCard v-if="item.reservations.length > 0" as="section" data-part="reservations" aria-label="Reservas de produção">
    <div class="flex flex-col gap-4">
      <BaseSectionHeader
        title="Reservas de produção"
        description="Saldo prometido a ordens de produção pendentes. Saídas manuais só usam o saldo livre."
        :icon="ClipboardList"
      />
      <p data-part="totals" class="text-sm text-text-body">
        Reservado: <strong class="font-bold text-text">{{ formatQuantity(item.reserved_quantity, item.unit) }}</strong>
        · Livre: <strong class="font-bold text-text">{{ formatQuantity(item.free_quantity, item.unit) }}</strong>
      </p>
      <div
        v-if="belowReserved"
        data-part="below-reserved"
        role="status"
        class="flex items-start gap-2.5 rounded-xl border border-amber-border/70 bg-amber-soft p-4 text-xs leading-relaxed text-amber"
      >
        <TriangleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p>O saldo está abaixo do reservado. Confira as ordens pendentes ou lance um Ajuste.</p>
      </div>
      <!-- Oldest first, as the API sends them -->
      <ul class="divide-y divide-divider rounded-xl border border-border">
        <li
          v-for="reservation in item.reservations"
          :key="reservation.reference_id"
          data-part="reservation"
          class="flex items-center justify-between gap-4 px-4 py-2.5 text-sm"
        >
          <RouterLink
            :to="{ name: ORDER_ROUTE_NAME, params: { orderId: reservation.reference_id } }"
            class="font-mono text-xs font-bold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >
            {{ reservation.reference_code }}
          </RouterLink>
          <span class="font-mono text-sm tabular-nums text-text-body">{{ formatQuantity(reservation.quantity, item.unit) }}</span>
        </li>
      </ul>
    </div>
  </BaseCard>
</template>
