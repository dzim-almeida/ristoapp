<script setup lang="ts">
import { CalendarX } from '@lucide/vue'
import { computed, watch } from 'vue'

import { BaseButton, BaseEmptyState } from '@/shared/components'

import BlockCard from '../components/BlockCard.vue'
import BlockError from '../components/BlockError.vue'
import DashboardHeader from '../components/DashboardHeader.vue'
import DishesBlock from '../components/DishesBlock.vue'
import GroupsBlock from '../components/GroupsBlock.vue'
import LossesBlock from '../components/LossesBlock.vue'
import PathBlock from '../components/PathBlock.vue'
import PeriodAlerts from '../components/PeriodAlerts.vue'
import PricesBlock from '../components/PricesBlock.vue'
import ResultsBlock from '../components/ResultsBlock.vue'
import SectionTitle from '../components/SectionTitle.vue'
import StockBlock from '../components/StockBlock.vue'
import SummaryNumbers from '../components/SummaryNumbers.vue'
import SuppliersBlock from '../components/SuppliersBlock.vue'
import { useCmv } from '../composables/useCmv'
import { usePeriod } from '../composables/usePeriod'
import { usePeriods } from '../composables/usePeriods'
import { usePurchases } from '../composables/usePurchases'
import { periodInSentence } from '../utils'

const { period, select, dropRefused } = usePeriod()
const periods = usePeriods(period)
const cmv = useCmv(period)
const purchases = usePurchases(period)

// Both routes refuse the same period; the first one to answer drops it
watch([periods.error, cmv.error], (errors) => errors.forEach((error) => error && dropRefused(error)))

const selected = computed(() => periods.data.value?.selected)
/** With closed cycles there is a CMV to explain; the page loads as if there were. */
const closed = computed(() => !selected.value || selected.value.stage === 'closed')
/** Data already on screen stays when only asking again fails. */
const periodsFailed = computed(() => periods.isError.value && !periods.data.value)
const cmvFailed = computed(() => cmv.isError.value && !cmv.data.value)
const loading = computed(() => periods.isPending.value || cmv.isPending.value)

function retryAll(): void {
  void periods.refetch()
  void cmv.refetch()
  void purchases.refetch()
}
</script>

<template>
  <div class="flex flex-col gap-7">
    <DashboardHeader :periods="periods.data.value" :hide-field="periodsFailed" @select="select" />

    <BlockError v-if="periodsFailed" as="h2" title="Não foi possível carregar o Painel" :retrying="periods.isFetching.value" @retry="retryAll" />

    <div v-else data-part="content" :aria-busy="loading" class="flex flex-col gap-7">
      <PeriodAlerts v-if="selected" :selected="selected" :sales="cmv.data.value?.sales" />

      <BlockCard v-if="selected?.stage === 'empty'" data-part="empty" class="px-5">
        <BaseEmptyState :icon="CalendarX" :title="`Nenhum ciclo completo ${periodInSentence(selected)}.`" class="py-11! sm:py-11!">
          <template v-if="periods.data.value?.last_cycle" #actions>
            <BaseButton variant="secondary" @click="select({ period: 'last_cycle' })">Ver último ciclo</BaseButton>
          </template>
        </BaseEmptyState>
      </BlockCard>

      <template v-else>
        <!-- /cmv feeds several blocks: one error, in place of the first -->
        <BlockError v-if="cmvFailed" :retrying="cmv.isFetching.value" @retry="cmv.refetch()" />
        <template v-else>
          <SummaryNumbers :summary="cmv.data.value?.summary" />
          <section class="flex flex-col gap-3.5">
            <SectionTitle title="Estoque contado" description="Onde está o dinheiro parado, por grupo de insumos" />
            <StockBlock :stock="cmv.data.value?.stock" />
          </section>
          <section class="flex flex-col gap-3.5">
            <SectionTitle v-if="closed" title="Onde foi gasto" description="Por onde o CMV do período saiu do estoque, e quanto foi perda" />
            <SectionTitle v-else title="Perdas" description="O que foi registrado como perda até agora" />
            <PathBlock v-if="closed && cmv.data.value?.path !== null" :path="cmv.data.value?.path" :sales="cmv.data.value?.sales" />
            <LossesBlock v-if="cmv.data.value?.losses !== null" :losses="cmv.data.value?.losses" :selected="selected" />
          </section>
        </template>

        <section class="flex flex-col gap-3.5">
          <SectionTitle v-if="closed" title="O que pesou" description="Os grupos que concentraram o CMV e o custo de cada prato" />
          <SectionTitle v-else title="Pratos" description="O custo de cada prato e quanto ele pesa no preço" />
          <GroupsBlock v-if="closed && !cmvFailed && cmv.data.value?.groups !== null" :groups="cmv.data.value?.groups" :period="period" />
          <DishesBlock :period="period" />
        </section>

        <section class="flex flex-col gap-3.5">
          <SectionTitle title="Por que encareceu" description="Os insumos que mudaram de preço e de quem o restaurante mais comprou" />
          <BlockError v-if="purchases.isError.value && !purchases.data.value" :retrying="purchases.isFetching.value" @retry="purchases.refetch()" />
          <div v-else class="grid grid-cols-1 gap-3.5 lg:grid-cols-2 lg:gap-4">
            <PricesBlock v-if="purchases.data.value?.prices !== null" :prices="purchases.data.value?.prices" :period="period" />
            <SuppliersBlock v-if="purchases.data.value?.suppliers !== null" :suppliers="purchases.data.value?.suppliers" :period="period" />
          </div>
        </section>

        <section v-if="closed && !cmvFailed && cmv.data.value?.results !== null" class="flex flex-col gap-3.5">
          <SectionTitle title="Como evoluiu" description="O resultado de cada ciclo, de uma contagem completa à outra" />
          <ResultsBlock :results="cmv.data.value?.results" :sales="cmv.data.value?.sales" :selected="selected" />
        </section>
      </template>
    </div>
  </div>
</template>
