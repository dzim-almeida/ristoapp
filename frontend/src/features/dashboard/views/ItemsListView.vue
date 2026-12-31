<script setup lang="ts">
import { computed, watch } from 'vue'

import { BaseSegmentedControl, BaseSelect } from '@/shared/components'

import GroupsTable from '../components/lists/GroupsTable.vue'
import ItemsTable from '../components/lists/ItemsTable.vue'
import ListPage from '../components/lists/ListPage.vue'
import { useCmv } from '../composables/useCmv'
import { useItems } from '../composables/useItems'
import { useListFilters } from '../composables/useListFilters'
import type { ListPageState } from '../composables/useListPage'
import { usePeriod } from '../composables/usePeriod'
import { apiSort, LIST_SORTS } from '../schemas/list-filters.schema'
import { groupName } from '../utils'

const VIEWS = [
  { value: 'items', label: 'Por insumo' },
  { value: 'groups', label: 'Por grupo' },
]

const { period } = usePeriod()
const list = useListFilters('items')
const { filters, searchText, change } = list
const items = useItems(period, filters)
/** "Por grupo" is all here already, and so are the names of the filter (D2). */
const cmv = useCmv(period)

const groups = computed(() => cmv.data.value?.groups?.rows ?? [])
const groupsState = computed<ListPageState>(() => ({
  total: groups.value.length,
  pages: groups.value.length ? 1 : 0,
  count: groups.value.length,
  loading: !cmv.data.value,
  busy: false,
  error: cmv.data.value ? null : cmv.error.value,
  retrying: cmv.isFetching.value,
}))
const state = computed(() => (filters.value.byGroup ? groupsState.value : items.state.value))
const groupOptions = computed(() => [{ value: null, label: 'Todos os grupos' }, ...groups.value.map(({ group }) => ({ value: group.id, label: groupName(group) }))])

// An old address may ask for a group this period does not have
watch(
  () => cmv.data.value?.groups,
  (known) => {
    const { groupId } = filters.value
    if (known && groupId && !known.rows.some(({ group }) => group.id === groupId)) void change({ groupId: null })
  },
  { immediate: true },
)

function show(view: string): void {
  // The groups have no search: it would come back by itself later
  searchText.value = ''
  void change({ byGroup: view === 'groups', search: '', groupId: null })
}
function retry(): void {
  if (filters.value.byGroup) void cmv.refetch()
  else items.retry()
}
</script>

<template>
  <ListPage
    title="Grupos e insumos"
    description="Quanto saiu do estoque no período"
    :noun="['insumo', 'insumos']"
    none="Nenhum insumo no período."
    :list="list"
    :state="state"
    :sorts="LIST_SORTS.items"
    needs-cycle
    :whole="filters.byGroup"
    @retry="retry"
  >
    <template #lead>
      <BaseSegmentedControl :model-value="filters.byGroup ? 'groups' : 'items'" :options="VIEWS" legend="Ver por" class="shrink-0 self-start" @update:model-value="show" />
    </template>
    <template #filters>
      <BaseSelect
        :model-value="filters.groupId"
        :options="groupOptions"
        label="Filtrar por grupo"
        :highlighted="filters.groupId !== null"
        class="md:w-45"
        @update:model-value="change({ groupId: $event })"
      />
    </template>
    <GroupsTable v-if="filters.byGroup" :rows="groups" :state="state" :period="period" />
    <ItemsTable v-else :rows="items.rows.value" :state="state" :sort="apiSort('items', filters.sort)" />
  </ListPage>
</template>
