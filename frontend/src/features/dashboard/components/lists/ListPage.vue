<script setup lang="ts">
// The frame of every "Ver todos" page (Dashboard 15 D1): back, title, period, filters, the table of the page and its pages
import { ArrowLeft, Search, SearchX } from '@lucide/vue'
import { computed, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import { BaseButton, BaseEmptyState, BaseFilterBar, BaseInput, BaseSelect, BaseTableFooter } from '@/shared/components'

import type { ListState } from '../../composables/useListFilters'
import type { ListPageState } from '../../composables/useListPage'
import { usePeriod } from '../../composables/usePeriod'
import { usePeriods } from '../../composables/usePeriods'
import { useRouteTarget } from '../../composables/useRouteTarget'
import { LIST_PAGE_SIZE, ROUTES, SEARCH_MAX_LENGTH } from '../../constants'
import type { ListSort } from '../../schemas/list-filters.schema'
import { toPeriodQuery } from '../../schemas/period-query.schema'
import { nothingToShow } from '../../utils'
import BlockError from '../BlockError.vue'
import DashboardHeader from '../DashboardHeader.vue'
import EmptyPeriod from '../EmptyPeriod.vue'

const { list, state, sorts, needsCycle = false, whole = false } = defineProps<{
  title: string
  description: string | undefined
  /** What a row is: ['insumo', 'insumos']. */
  noun: [one: string, many: string]
  /** Of the period, without a filter. */
  none: string
  list: ListState
  state: ListPageState
  sorts: ListSort[]
  /** The list comes from the CMV: nothing to show before a cycle closes. */
  needsCycle?: boolean
  /** Every row on one page, without search, order or pages. */
  whole?: boolean
}>()
const emit = defineEmits<{ retry: [] }>()
defineSlots<{
  /** Before the search. */
  lead?(): unknown
  /** Between the search and the order. */
  filters?(): unknown
  /** The table. */
  default(): unknown
}>()

const { period, select, dropRefused } = usePeriod()
const periods = usePeriods(period)
watch([periods.error, () => state.error], (errors) => errors.forEach((error) => error && dropRefused(error)))
const failed = computed(() => periods.isError.value && !periods.data.value)
const nothing = computed(() => periods.data.value && nothingToShow(periods.data.value.selected, needsCycle))

const target = useRouteTarget()
const route = useRoute()
/** The Painel opens at the block this list belongs to. */
const back = computed(() => target(ROUTES.overview, { query: toPeriodQuery(period.value), state: { block: String(route.name) } }))
const { filters, searchText, narrowed, change, applySearch, clear, setPage } = list
const sortOptions = computed(() => sorts.map(({ key, label }) => ({ value: key, label })))

// A page past the end: the list got shorter, or the address is old
watch(
  () => state.pages,
  (pages) => {
    if (pages > 0 && filters.value.page > pages) void setPage(pages)
  },
  { immediate: true },
)

function retryAll(): void {
  void periods.refetch()
  emit('retry')
}
</script>

<template>
  <div class="flex flex-col gap-5">
    <div v-if="back">
      <RouterLink v-slot="{ navigate }" :to="back" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para o Painel</BaseButton>
      </RouterLink>
    </div>
    <DashboardHeader :title="title" :description="description" :periods="periods.data.value" :hide-field="failed" @select="select" />

    <BlockError v-if="failed" as="h2" :title="`Não foi possível carregar ${title}`" :retrying="periods.isFetching.value" @retry="retryAll" />
    <EmptyPeriod v-else-if="nothing" v-bind="nothing" :last-cycle="!!periods.data.value?.last_cycle" @select="select" />
    <template v-else>
      <div v-if="$slots.lead || !whole" class="flex flex-col gap-3 md:flex-row md:items-start">
        <slot name="lead" />
        <BaseFilterBar v-if="!whole" class="min-w-0 md:flex-1">
          <template #search>
            <BaseInput
              v-model="searchText"
              type="search"
              :leading-icon="Search"
              :maxlength="SEARCH_MAX_LENGTH"
              :placeholder="`Buscar ${noun[0]}`"
              :aria-label="`Buscar ${noun[0]}`"
              clearable
              clear-label="Limpar busca"
              @keydown.enter.prevent="applySearch()"
              @clear="applySearch()"
            />
          </template>
          <!-- One part of the bar: on a phone its two fields share a line, each with the room its text asks for -->
          <div data-part="fields" :class="['grid gap-3 md:flex', $slots.filters && 'min-[380px]:grid-cols-[minmax(0,auto)_minmax(0,auto)]']">
            <slot name="filters" />
            <BaseSelect :model-value="filters.sort" :options="sortOptions" label="Ordenar por" class="md:w-49" @update:model-value="(sort) => sort && change({ sort })" />
          </div>
        </BaseFilterBar>
      </div>

      <BlockError v-if="state.error" :retrying="state.retrying" title="Não foi possível carregar esta lista" @retry="$emit('retry')" />
      <div v-else class="overflow-hidden rounded-2xl border border-border bg-surface shadow-field">
        <h2 class="sr-only">Lista de {{ noun[1] }}</h2>
        <BaseEmptyState v-if="!state.loading && !state.count && !state.pages" as="h3" :icon="SearchX" :title="narrowed ? `Nenhum ${noun[0]} encontrado.` : none">
          <template v-if="narrowed" #actions><BaseButton variant="secondary" @click="clear()">Limpar filtros</BaseButton></template>
        </BaseEmptyState>
        <template v-else>
          <slot />
          <BaseTableFooter
            v-if="!whole && !state.loading"
            :page="filters.page"
            :page-size="LIST_PAGE_SIZE"
            :count="state.count"
            :total="state.total"
            :noun="(total) => (total === 1 ? noun[0] : noun[1])"
            @update:page="setPage"
          />
        </template>
      </div>
    </template>
  </div>
</template>
