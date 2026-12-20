<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'

import { COUNT_RESULT_ROUTE_NAME, ORDER_ROUTE_NAME, POSTING_ROUTE_NAME, PURCHASE_ROUTE_NAME } from '../constants'
import type { MovementOrigin } from '../types'

// The production order or the sale posting of a line (Transactions 17 D1). Size and weight come
// from the caller's class: the table and the details panel write it differently.
const { reference, origin } = defineProps<{
  reference: { id: string; code: string }
  origin: MovementOrigin
}>()

const router = useRouter()
const auth = useAuthStore()

// /vendas is the admin's only (sales decision 2), and a RouterLink to a missing route throws (D2)
const linksPosting = computed(() => auth.hasRole('admin') && router.hasRoute(POSTING_ROUTE_NAME))
// The result of a count: admin and stockist see it (Stock-Count 12)
const linksCount = computed(() => router.hasRoute(COUNT_RESULT_ROUTE_NAME))

// Compras is for the same roles as Movimentações; hasRoute keeps the link from throwing while the route is missing
const linksPurchase = computed(() => router.hasRoute(PURCHASE_ROUTE_NAME))

const linkClass =
  'font-mono text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none'
</script>

<template>
  <RouterLink
    v-if="origin === 'production'"
    data-part="order-link"
    :to="{ name: ORDER_ROUTE_NAME, params: { orderId: reference.id } }"
    :class="linkClass"
  >
    {{ reference.code }}
  </RouterLink>
  <RouterLink
    v-else-if="origin === 'stock_count' && linksCount"
    data-part="count-link"
    :to="{ name: COUNT_RESULT_ROUTE_NAME, params: { executionId: reference.id } }"
    :class="linkClass"
  >
    {{ reference.code }}
  </RouterLink>
  <RouterLink
    v-else-if="origin === 'sales' && linksPosting"
    data-part="posting-link"
    :to="{ name: POSTING_ROUTE_NAME, params: { postingId: reference.id } }"
    :class="linkClass"
  >
    {{ reference.code }}
  </RouterLink>
  <RouterLink
    v-else-if="origin === 'purchasing' && linksPurchase"
    data-part="purchase-link"
    :to="{ name: PURCHASE_ROUTE_NAME, params: { purchaseId: reference.id } }"
    :class="linkClass"
  >
    {{ reference.code }}
  </RouterLink>
  <span v-else data-part="posting-code" class="font-mono text-primary">{{ reference.code }}</span>
</template>
