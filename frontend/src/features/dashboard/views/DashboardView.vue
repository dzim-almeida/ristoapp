<script setup lang="ts">
// The admin's dashboard (Dashboard 07). The context and the six sections load in parallel, and each
// section fails alone. The content of each section comes with its own spec (Dashboard 08 to 12 and 14).
import { computed, ref, type Ref } from 'vue'
import { z } from 'zod'

import { toApiError } from '@/shared/api/errors'

import DashboardForbidden from '../components/DashboardForbidden.vue'
import DashboardHeader from '../components/DashboardHeader.vue'
import DashboardSection from '../components/DashboardSection.vue'
import DashboardSkeleton from '../components/DashboardSkeleton.vue'
import { useDashboardContext } from '../composables/useDashboardContext'
import { useDashboardSection } from '../composables/useDashboardSection'
import type { SectionState } from '../types'

// Placeholder until each section's spec brings its schema (Dashboard 02 to 06 and 13).
const sectionSchema = z.unknown()
const noFilter: Ref<Record<string, string | undefined>> = ref({})

const context = useDashboardContext()
const financial = useDashboardSection('financial', sectionSchema, noFilter, { keepPrevious: true })
const countHistory = useDashboardSection('count-history', sectionSchema, noFilter)
const stock = useDashboardSection('stock', sectionSchema, noFilter)
const salesMenu = useDashboardSection('sales-menu', sectionSchema, noFilter, { keepPrevious: true })
const productionCount = useDashboardSection('production-count', sectionSchema, noFilter)
const purchasesPending = useDashboardSection('purchases-pending', sectionSchema, noFilter, { keepPrevious: true })

const sections = [financial, countHistory, stock, salesMenu, productionCount, purchasesPending]
const all = [context, ...sections]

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

      <!-- The four cards of the top (Dashboard 08) come from the financial answer, so they hide with its error -->
      <div v-if="financial.isSuccess.value" data-slot="top-cards" />

      <DashboardSection
        label="VISÃO FINANCEIRA"
        error-title="o financeiro do ciclo"
        :state="stateOf(financial)"
        :retrying="financial.isFetching.value"
        @retry="financial.refetch()"
      >
        <div data-slot="financial" />
      </DashboardSection>

      <DashboardSection
        label="EVOLUÇÃO POR CONTAGEM"
        error-title="a evolução por contagem"
        :state="stateOf(countHistory)"
        :retrying="countHistory.isFetching.value"
        @retry="countHistory.refetch()"
      >
        <div data-slot="count-history" />
      </DashboardSection>

      <DashboardSection
        label="VALOR E SAÚDE DO ESTOQUE"
        error-title="o estoque"
        :state="stateOf(stock)"
        :retrying="stock.isFetching.value"
        @retry="stock.refetch()"
      >
        <div data-slot="stock" />
      </DashboardSection>

      <DashboardSection
        label="VENDAS E CARDÁPIO"
        error-title="vendas e cardápio"
        :state="stateOf(salesMenu)"
        :retrying="salesMenu.isFetching.value"
        @retry="salesMenu.refetch()"
      >
        <div data-slot="sales-menu" />
      </DashboardSection>

      <DashboardSection
        label="PRODUÇÃO E CONTAGENS"
        error-title="produção e contagens"
        :state="stateOf(productionCount)"
        :retrying="productionCount.isFetching.value"
        @retry="productionCount.refetch()"
      >
        <div data-slot="production-count" />
      </DashboardSection>

      <DashboardSection
        label="COMPRAS E PENDÊNCIAS"
        error-title="compras e pendências"
        :state="stateOf(purchasesPending)"
        :retrying="purchasesPending.isFetching.value"
        @retry="purchasesPending.refetch()"
      >
        <div data-slot="purchases-pending" />
      </DashboardSection>
    </template>
  </div>
</template>
