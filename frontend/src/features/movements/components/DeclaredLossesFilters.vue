<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseFilterBar, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { LOSS_CAUSE_OPTIONS, LOSS_PERIOD_OPTIONS, PANEL_PERIOD_OPTION, SEARCH_MAX } from '../constants'
import { LOSSES_DEFAULTS } from '../schemas/losses-filters.schema'
import type { LossCause, LossPeriod } from '../types'
import PanelPeriodNotice from './PanelPeriodNotice.vue'

/** Filters of the losses tab (H01): search, person, cause and period, applied at once. */
const { actorId, cause, period, from = null, to = null, actors } = defineProps<{
  actorId: string | null
  cause: LossCause | null
  period: LossPeriod
  /** Instants of the dashboard period (Transactions 21), only with "painel". */
  from?: string | null
  to?: string | null
  /** Who declared in the company, from the summary (Stock-Count 27 D6). */
  actors: { id: string; name: string }[]
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:actorId': [actorId: string | null]
  'update:cause': [cause: LossCause | null]
  'update:period': [period: LossPeriod]
}>()

const actorOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todas as pessoas' },
  ...actors.map((actor) => ({ value: actor.id, label: actor.name })),
])
// "Período do painel" only while the URL holds it (Transactions 21 D2)
const periodOptions = computed<SelectOption[]>(() => (period === 'painel' ? [...LOSS_PERIOD_OPTIONS, PANEL_PERIOD_OPTION] : LOSS_PERIOD_OPTIONS))
</script>

<template>
  <div class="flex flex-col gap-4">
    <BaseFilterBar>
      <template #search>
        <BaseInput
          v-model="searchText"
          type="search"
          :leading-icon="Search"
          :maxlength="SEARCH_MAX"
          placeholder="Buscar insumo..."
          aria-label="Pesquisar perdas declaradas"
          clearable
          clear-label="Limpar busca"
          @keydown.enter.prevent="emit('applySearch')"
          @clear="emit('applySearch')"
        />
      </template>
      <BaseSelect
        :model-value="actorId"
        :options="actorOptions"
        label="Filtrar por pessoa"
        :highlighted="actorId !== null"
        class="md:w-48"
        @update:model-value="emit('update:actorId', $event)"
      />
      <BaseSelect
        :model-value="cause"
        :options="LOSS_CAUSE_OPTIONS"
        label="Filtrar por causa"
        :highlighted="cause !== null"
        class="md:w-44"
        @update:model-value="emit('update:cause', $event as LossCause | null)"
      />
      <BaseSelect
        :model-value="period"
        :options="periodOptions"
        label="Filtrar por período"
        :highlighted="period !== LOSSES_DEFAULTS.period"
        class="md:w-44"
        @update:model-value="emit('update:period', ($event ?? LOSSES_DEFAULTS.period) as LossPeriod)"
      />
    </BaseFilterBar>
    <PanelPeriodNotice v-if="period === 'painel' && from && to" :from="from" :to="to" @clear="emit('update:period', LOSSES_DEFAULTS.period)" />
  </div>
</template>
