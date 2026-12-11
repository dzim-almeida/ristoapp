<script setup lang="ts">
// "Avisos da contagem" (F16; Stock-Count 19 §9.6): what the admin reads before validating; nothing
// here stops the validation. Movements open in a new tab (D2).
import { ArrowRight, Plus, TriangleAlert } from '@lucide/vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseButton, BaseDrawer } from '@/shared/components'

import { MOVEMENTS_ROUTE_NAME, ORDER_ROUTE_NAME } from '../constants'
import type { CountWarning } from '../types'
import { warningText } from '../utils'

const { warnings, cutAt, unitOf } = defineProps<{
  warnings: CountWarning[]
  cutAt: string
  /** The display unit of an item of the count. */
  unitOf: (itemId: string) => string | null
}>()

const open = defineModel<boolean>('open', { default: false })

const router = useRouter()
const texts = (warning: CountWarning) => warningText(warning, cutAt, warning.item ? unitOf(warning.item.id) : null)
const movementsHref = (search?: string) =>
  router.hasRoute(MOVEMENTS_ROUTE_NAME) ? router.resolve({ name: MOVEMENTS_ROUTE_NAME, query: search ? { busca: search } : {} }).href : null
const orderRoute = (warning: CountWarning) =>
  warning.order && router.hasRoute(ORDER_ROUTE_NAME) ? { name: ORDER_ROUTE_NAME, params: { orderId: warning.order.id } } : null

function newEntry(): void {
  const href = movementsHref()
  if (href) window.open(href, '_blank', 'noopener')
}
const LINK = 'inline-flex w-fit items-center gap-1 text-xs font-semibold text-info hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none'
</script>

<template>
  <BaseDrawer v-model:open="open" title="Avisos da contagem" description="Não impedem a validação. Confira antes de baixar." side="right" width="lg" variant="panel">
    <ul class="flex flex-col gap-3">
      <li v-for="(warning, index) in warnings" :key="index" data-part="warning" :data-kind="warning.kind" class="flex flex-col gap-2 rounded-xl border border-border p-4">
        <div class="flex items-start gap-2">
          <TriangleAlert class="mt-0.5 size-4 shrink-0 text-amber" aria-hidden="true" />
          <div class="min-w-0">
            <h3 data-part="warning-title" class="text-sm font-semibold text-text">{{ texts(warning).title }}</h3>
            <p data-part="warning-text" class="text-xs text-text-muted">{{ texts(warning).text }}</p>
          </div>
        </div>
        <div v-if="warning.kind === 'consumption_below_estimate' && movementsHref()">
          <BaseButton variant="secondary" size="sm" :leading-icon="Plus" @click="newEntry">Nova Entrada</BaseButton>
        </div>
        <RouterLink v-else-if="orderRoute(warning)" :to="orderRoute(warning)!" :class="LINK">Ver OP <ArrowRight class="size-3.5" aria-hidden="true" /></RouterLink>
        <a
          v-else-if="warning.kind === 'purchase_after_marker' && movementsHref(warning.item?.name)"
          :href="movementsHref(warning.item?.name)!"
          target="_blank"
          rel="noopener"
          :class="LINK"
        >
          Ver entradas <ArrowRight class="size-3.5" aria-hidden="true" />
        </a>
      </li>
    </ul>
    <template #footer>
      <div class="flex w-full items-center justify-between gap-3">
        <p class="text-xs text-text-muted">Os avisos continuam no resultado.</p>
        <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
      </div>
    </template>
  </BaseDrawer>
</template>
