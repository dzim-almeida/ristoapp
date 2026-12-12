<script setup lang="ts">
import { Search } from '@lucide/vue'
import { computed } from 'vue'

import { BaseFilterBar, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { RESALE_OPTIONS, SEARCH_MAX } from '../constants'
import type { CategorySection } from '../composables/useGroupedCategoryOptions'
import type { ItemKind, ItemStatusFilter, ResaleFilter, StockLevelFilter } from '../types'
import GroupFilterSelect from './GroupFilterSelect.vue'
import { LEVEL_OPTIONS, STATUS_OPTIONS } from './stock-level-presentation'

const {
  categoryId,
  groupIds = [],
  groups = [],
  groupsReady = true,
  status,
  level,
  resale = null,
  kind = null,
  categories,
  showLevel = true,
} = defineProps<{
  categoryId: string | null
  /** Ids of the chosen groups; [] = every group (Inventory 49 §7.1). */
  groupIds?: string[]
  /** The groups with their item count; the filter is not shown to the semi-prepared view. */
  groups?: { id: string; name: string; itemCount: number }[]
  /** False while the groups load or fail. */
  groupsReady?: boolean
  status: ItemStatusFilter
  level: StockLevelFilter | null
  /** null = resale and the others (Inventory 25). */
  resale?: ResaleFilter | null
  /** The view of the page: the semi-prepared items are all in the system group (Inventory 49 D4). */
  kind?: ItemKind | null
  /** Active categories: the flat list, or those of each chosen group, under its name (§7.2). Null while loading. */
  categories: CategorySection[] | null
  /** The cook sees no level, so no level filter (Inventory 41 §10.1). */
  showLevel?: boolean
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:categoryId': [categoryId: string | null]
  'update:groupIds': [groupIds: string[]]
  'update:status': [status: ItemStatusFilter]
  'update:level': [level: StockLevelFilter | null]
  'update:resale': [resale: ResaleFilter | null]
}>()

// The same category under two groups is one category with one id (D11); the select needs a
// distinct value per entry, so the group goes in front of the id and comes off on the way out
const ENTRY = '|'
const entry = (groupId: string | null, id: string) => `${groupId ?? ''}${ENTRY}${id}`

const categoryOptions = computed<SelectOption[]>(() => {
  const sections = categories ?? []
  return [
    { value: null, label: 'Todas as categorias' },
    ...sections.flatMap((section) => [
      // The group name over its categories (Figma 2039:1190): a heading, never a choice
      ...(section.groupName !== null && section.categories.length > 0
        ? [{ value: `heading${ENTRY}${section.groupId}`, label: section.groupName.toLocaleUpperCase('pt-BR'), disabled: true }]
        : []),
      ...section.categories.map((category) => ({ value: entry(section.groupId, category.id), label: category.name })),
    ]),
  ]
})

const selectedEntry = computed(() => {
  if (categoryId === null) return null
  return categoryOptions.value.find((option) => option.value?.endsWith(`${ENTRY}${categoryId}`) && !option.disabled)?.value ?? null
})

function onCategory(value: string | null): void {
  emit('update:categoryId', value === null ? null : value.slice(value.indexOf(ENTRY) + 1))
}
</script>

<template>
  <BaseFilterBar>
    <!-- Same toolbar as the team list (decision 26): search with its X, selects that apply at
         once and stand out while in use (revision 3); the count is in the table footer (UI 15) -->
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        :maxlength="SEARCH_MAX"
        placeholder="Buscar por nome ou SKU..."
        aria-label="Buscar insumo"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <!-- No group filter in the semi-prepared view: every one of them is in the system group (D4) -->
    <GroupFilterSelect
      v-if="kind !== 'semi_prepared'"
      :model-value="groupIds"
      :options="groups"
      :disabled="!groupsReady"
      class="md:w-48"
      @update:model-value="emit('update:groupIds', $event)"
    />
    <BaseSelect
      :model-value="selectedEntry"
      :options="categoryOptions"
      label="Filtrar por categoria"
      :highlighted="categoryId !== null"
      class="md:w-48"
      @update:model-value="onCategory"
    />
    <!-- The level before the status (review R2): it is what the stock is read by -->
    <BaseSelect
      v-if="showLevel"
      :model-value="level"
      :options="LEVEL_OPTIONS"
      label="Filtrar por nível"
      :highlighted="level !== null"
      class="md:w-48"
      @update:model-value="emit('update:level', $event as StockLevelFilter | null)"
    />
    <!-- After the level; a semi-prepared item is never resale (Inventory 25 §3) -->
    <BaseSelect
      v-if="kind !== 'semi_prepared'"
      :model-value="resale"
      :options="RESALE_OPTIONS"
      label="Filtrar por revenda"
      :highlighted="resale !== null"
      class="md:w-48"
      @update:model-value="emit('update:resale', $event as ResaleFilter | null)"
    />
    <BaseSelect
      :model-value="status"
      :options="STATUS_OPTIONS"
      label="Filtrar por status"
      :highlighted="status !== 'all'"
      class="md:w-44"
      @update:model-value="emit('update:status', ($event ?? 'all') as ItemStatusFilter)"
    />
  </BaseFilterBar>
</template>
