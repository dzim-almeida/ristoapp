<script setup lang="ts">
import { Printer, Tag } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseBadge, BaseButton, BaseIconTile } from '@/shared/components'

import { LOT_ROUTE_NAME } from '../route'
import type { OrderLot, Unit } from '../types'
import { formatDateTime, formatQuantity } from '../utils'
import LotStatusBadge from './LotStatusBadge.vue'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName } = useProductionApi()
const { lot, unit } = defineProps<{ lot: OrderLot; unit: Unit }>()
const labels = computed(() => (lot.label_count === 1 ? '1 etiqueta' : `${lot.label_count} etiquetas`))
</script>

<template>
  <!-- A completed order became this lot (Production 07) -->
  <section data-part="order-lot" aria-labelledby="order-lot-title" class="flex flex-col gap-4 rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <header class="flex flex-wrap items-start justify-between gap-3">
      <div class="flex items-start gap-3">
        <BaseIconTile :icon="Tag" tone="brand" size="sm" />
        <div>
          <h2 id="order-lot-title" class="text-base font-semibold text-text">Lote gerado</h2>
          <p class="text-xs text-text-muted">Validade e etiquetas do que esta produção rendeu.</p>
        </div>
      </div>
      <!-- Prints every printable label in the lot detail (Production 08 §5) -->
      <RouterLink v-slot="{ navigate }" :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: lot.id }, query: { imprimir: 'todas' } }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="Printer" @click="navigate">Imprimir etiquetas</BaseButton>
      </RouterLink>
    </header>
    <dl class="grid gap-4 sm:grid-cols-4">
      <div>
        <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Lote</dt>
        <dd class="mt-1 flex flex-wrap items-center gap-2">
          <RouterLink
            data-part="lot-link"
            :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: lot.id } }"
            class="font-mono text-sm font-bold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >
            {{ lot.code }}
          </RouterLink>
          <LotStatusBadge :status="lot.status" />
        </dd>
      </div>
      <div>
        <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Validade</dt>
        <dd class="mt-1 flex flex-wrap items-center gap-2 text-sm font-medium text-text">
          {{ formatDateTime(lot.expires_at) }}
          <BaseBadge v-if="lot.limited_by" tone="info" size="sm">Menor prazo</BaseBadge>
        </dd>
      </div>
      <div>
        <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Conservação</dt>
        <dd class="mt-1 text-sm font-medium text-text">{{ lot.conservation_mode.name }} · {{ lot.conservation_mode.temperature_range }}</dd>
      </div>
      <div>
        <!-- The kg left only to admin and stockist (count decision 122) -->
        <dt class="text-2xs font-semibold tracking-wider text-text-muted uppercase">{{ lot.balance === undefined ? 'Etiquetas' : 'Saldo · etiquetas' }}</dt>
        <dd data-part="lot-balance" class="mt-1 text-sm font-medium text-text">
          {{ lot.balance === undefined ? labels : `${formatQuantity(lot.balance, unit)} · ${labels}` }}
          <span v-if="lot.origin_unlotted" class="block text-xs font-normal text-text-muted">Origem não informada</span>
        </dd>
      </div>
    </dl>
  </section>
</template>
