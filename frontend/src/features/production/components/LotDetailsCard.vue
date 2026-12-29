<script setup lang="ts">
import { FileText } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseAvatar, BaseIconTile } from '@/shared/components'

import { LOT_ROUTE_NAME, ORDER_ROUTE_NAME } from '../route'
import type { AnyLot } from '../types'
import { formatDateTime, formatQuantity, isManagerLot } from '../utils'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const { lot } = defineProps<{ lot: AnyLot }>()
</script>

<template>
  <section aria-labelledby="lot-details-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <header class="flex items-start gap-3 border-b border-divider pb-4">
      <BaseIconTile :icon="FileText" tone="brand" size="sm" />
      <div>
        <h2 id="lot-details-title" class="text-base font-semibold text-text">Detalhes do Lote</h2>
        <p class="text-xs text-text-muted">Dados registrados na conclusão da produção.</p>
      </div>
    </header>
    <dl class="mt-4 grid gap-x-6 gap-y-4 sm:grid-cols-3">
      <div>
        <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Ordem de produção</dt>
        <dd class="mt-1">
          <RouterLink
            :to="{ name: routeName(ORDER_ROUTE_NAME), params: { orderId: lot.reference_id } }"
            class="font-mono text-sm font-bold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >
            {{ lot.code }}
          </RouterLink>
        </dd>
      </div>
      <div>
        <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Responsável</dt>
        <dd class="mt-1 flex items-center gap-2 text-sm font-medium text-text">
          <BaseAvatar :name="lot.created_by_name" size="sm" />
          {{ lot.created_by_name }}
        </dd>
      </div>
      <div>
        <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Categoria</dt>
        <dd class="mt-1 text-sm font-medium text-text">{{ lot.item.category_name }}</dd>
      </div>
      <div>
        <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Fabricação</dt>
        <dd class="mt-1 text-sm font-medium text-text">{{ formatDateTime(lot.produced_at) }}</dd>
      </div>
      <!-- The yield in kg: admin and stockist (the cook's lot has no quantity, Production 21) -->
      <div v-if="isManagerLot(lot)" data-part="lot-yield">
        <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Rendimento</dt>
        <dd class="mt-1 text-sm font-medium text-text">{{ formatQuantity(lot.initial_quantity, lot.item.unit) }}</dd>
      </div>
      <!-- The expiry came from a shorter one (decision 54) or from balance without lot -->
      <div v-if="lot.limited_by || lot.origin_unlotted">
        <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Validade limitada por</dt>
        <dd class="mt-1 text-sm font-medium text-text">
          <RouterLink
            v-if="lot.limited_by"
            :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: lot.limited_by.id } }"
            class="font-mono font-bold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >
            {{ lot.limited_by.code }}
          </RouterLink>
          <span v-if="lot.limited_by" class="text-text-muted"> · {{ lot.limited_by.item_name }}</span>
          <span v-if="lot.origin_unlotted" data-part="origin-unlotted" class="block text-xs text-text-muted">Origem sem lote</span>
        </dd>
      </div>
    </dl>
  </section>
</template>
