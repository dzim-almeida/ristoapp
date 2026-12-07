<script setup lang="ts">
// The admin's dashboard (Dashboard 07). The context and the sections load in parallel, and each
// section fails alone. Each section lives in its own component, which runs its own query.
import { computed, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import CountHistorySection from '../components/CountHistorySection.vue'
import DashboardForbidden from '../components/DashboardForbidden.vue'
import DashboardHeader from '../components/DashboardHeader.vue'
import DashboardSkeleton from '../components/DashboardSkeleton.vue'
import FinancialSection from '../components/FinancialSection.vue'
import ProductionCountSection from '../components/ProductionCountSection.vue'
import PurchasesPendingSection from '../components/PurchasesPendingSection.vue'
import SalesMenuSection from '../components/SalesMenuSection.vue'
import StockSection from '../components/StockSection.vue'
import { useCountHistory } from '../composables/useCountHistory'
import { useDashboardContext } from '../composables/useDashboardContext'
import { useFinancial } from '../composables/useFinancial'
import { useProductionCount } from '../composables/useProductionCount'
import { usePurchasesPending } from '../composables/usePurchasesPending'
import { useSalesMenu } from '../composables/useSalesMenu'
import { useStock } from '../composables/useStock'
import type { SectionState } from '../types'

// The same queries the sections run (one cache entry each): they decide the access denied and the first load
const context = useDashboardContext()
const all = [context, useFinancial(), useCountHistory(), useStock(), useSalesMenu(), useProductionCount(), usePurchasesPending()]

const isForbidden = (error: unknown) => toApiError(error).code === 'FORBIDDEN_ROLE'
const forbidden = computed(() => all.some((query) => isForbidden(query.error.value)))
const firstLoad = computed(() => all.every((query) => query.isPending.value))

const stateOf = (query: { isPending: Ref<boolean>; isError: Ref<boolean> }): SectionState =>
  query.isPending.value ? 'pending' : query.isError.value ? 'error' : 'ready'

const headerStatus = computed(() => stateOf(context))
</script>

<template>
  <div class="mx-auto flex w-full max-w-[1280px] flex-col gap-6 px-4 py-6 sm:px-6 lg:px-8" :aria-busy="firstLoad ? 'true' : undefined">
    <DashboardForbidden v-if="forbidden" />
    <DashboardSkeleton v-else-if="firstLoad" />
    <template v-else>
      <DashboardHeader :context="context.data.value" :status="headerStatus" />

      <!-- Reserved for the alert strip "Pede ação hoje" (Dashboard 15) -->
      <div data-slot="alert-strip" />

      <FinancialSection />

      <CountHistorySection />

      <StockSection />

      <SalesMenuSection />

      <ProductionCountSection />

      <PurchasesPendingSection />
    </template>
  </div>
</template>
