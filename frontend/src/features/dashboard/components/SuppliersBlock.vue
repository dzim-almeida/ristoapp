<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseLink, BaseSkeleton } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import { useRouteTarget } from '../composables/useRouteTarget'
import { CHART_COLORS, ROUTES, SUPPLIER_COLORS } from '../constants'
import { toPeriodQuery } from '../schemas/period-query.schema'
import type { PeriodChoice } from '../types'
import { overpaidText, percent, type Suppliers, wholeMoney } from '../utils'
import BlockCard from './BlockCard.vue'
import SupplierRing from './SupplierRing.vue'
import { FOOT_TAP, ROW_TAP } from './tap-area'

const { suppliers, period } = defineProps<{
  /** undefined while they load. */
  suppliers: Suppliers | undefined
  period: PeriodChoice | null
}>()

const target = useRouteTarget()
const all = computed(() => target(ROUTES.allSuppliers, { query: toPeriodQuery(period) }))

/** What is not one supplier: no link, and a quieter name. */
const rest = (key: 'others' | 'without', name: string, sum: Suppliers['others']) =>
  sum ? [{ key, name, amount: sum.purchases_value, share: sum.percent, color: SUPPLIER_COLORS[key], to: null, named: false }] : []

/** The largest ones, "Outros" and "Sem fornecedor", in the order of the ring. */
const parts = computed(() => {
  if (!suppliers) return []
  const { rows, others, without_supplier: without } = suppliers
  return [
    ...rows.flatMap(({ supplier, purchases_value: amount, percent: share }, index) => {
      if (!supplier) return []
      const to = target(ROUTES.supplier, { params: { supplierId: supplier.id } })
      return [{ key: supplier.id, name: supplier.name, amount, share, color: SUPPLIER_COLORS.positions[index]!, to, named: true }]
    }),
    ...rest('others', others?.suppliers === 1 ? 'Outro fornecedor' : `Outros ${others?.suppliers}`, others),
    ...rest('without', 'Sem fornecedor', without),
  ]
})
const overpaid = computed(() => {
  if (!suppliers?.overpaid_value || compareDecimal(suppliers.overpaid_value, '0') <= 0) return null
  // The sentence breaks between its words, never inside an amount
  return { value: wholeMoney(suppliers.overpaid_value), text: overpaidText(suppliers).replaceAll('R$ ', 'R$\u00a0') }
})
</script>

<template>
  <BlockCard title="Fornecedores" description="Compras recebidas por fornecedor" :aria-busy="!suppliers" class="flex flex-col">
    <div v-if="!suppliers" class="flex flex-1 items-center gap-4.5 px-5 pb-4.5">
      <BaseSkeleton shape="circle" width="size-39" />
      <div class="flex flex-1 flex-col gap-3.5"><BaseSkeleton v-for="row in 7" :key="row" height="h-3.5" /></div>
    </div>
    <p v-else-if="!parts.length" class="px-5 pb-4.5 text-caption leading-5 text-text-body">Nenhuma compra recebida no período.</p>
    <template v-else>
      <div class="@container flex flex-1 flex-col gap-4.5 px-5 pt-2 pb-4.5">
        <!-- The ring goes over the legend where the names would not fit beside it -->
        <div class="flex flex-1 flex-col items-center gap-3.5 @sm:flex-row @sm:gap-4.5">
          <SupplierRing :parts="parts" :total="wholeMoney(suppliers.total)" class="size-43 @sm:size-39" />
          <ul aria-label="Compras por fornecedor" class="w-full min-w-0 flex-1">
            <li v-for="{ key, name, amount, share, color, to, named } in parts" :key="key" class="relative flex h-7 items-center gap-2 text-caption leading-5">
              <span aria-hidden="true" :class="['size-2.5 shrink-0 rounded-[3px]', CHART_COLORS[color].bg]" />
              <span :title="name" :class="['min-w-0 flex-1 truncate', named ? 'text-text' : 'text-text-body']">
                <RouterLink v-if="to" :to="to" :class="[ROW_TAP, 'rounded-sm underline-offset-2 hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none']">{{ name }}</RouterLink>
                <template v-else>{{ name }}</template>
              </span>
              <span class="shrink-0 font-bold text-text">{{ wholeMoney(amount) }}</span>
              <span class="min-w-10 shrink-0 text-right text-text-muted">{{ percent(share) }}</span>
            </li>
          </ul>
        </div>
        <div v-if="overpaid" data-part="overpaid" class="flex flex-col gap-0.5 rounded-xl border border-danger-border bg-danger-soft px-3.5 py-2.75 text-danger-text">
          <p class="text-caption leading-5 font-semibold">Pago acima do menor preço: {{ overpaid.value }}</p>
          <p class="text-xs leading-4 wrap-break-word">{{ overpaid.text }}</p>
        </div>
      </div>
      <footer v-if="all" class="border-t border-divider px-5 py-3.25 leading-4.5"><BaseLink :to="all" size="sm" :class="FOOT_TAP">Ver todos os fornecedores ›</BaseLink></footer>
    </template>
  </BlockCard>
</template>
