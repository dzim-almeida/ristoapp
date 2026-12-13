<script setup lang="ts">
import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'

import { RECIPE_GROUP_LABELS } from '../constants'
import type { RecipeCategory, RecipeCategoryAction, RecipeGroup } from '../types'
import { formatDate } from '../utils'
import RecipeCategoryActionsMenu from './RecipeCategoryActionsMenu.vue'

const {
  group,
  categories,
  loading = false,
  busy = false,
  actionsDisabled = false,
  error = null,
  hasFilters = false,
  suggesting = false,
  canSuggest = false,
  limitReached = false,
} = defineProps<{
  /** The tab: the group whose categories are listed. */
  group: RecipeGroup
  categories: RecipeCategory[]
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Another action is running. */
  actionsDisabled?: boolean
  /** Message of the failed load. */
  error?: string | null
  hasFilters?: boolean
  /** "Usar categorias sugeridas" is running. */
  suggesting?: boolean
  /** The company has no recipe category in any group: "Usar categorias sugeridas" is offered. */
  canSuggest?: boolean
  /** The group is full: "Nova Categoria" has no place in the empty state. */
  limitReached?: boolean
}>()

const emit = defineEmits<{
  request: [action: RecipeCategoryAction, category: RecipeCategory]
  clearFilters: []
  retry: []
  suggest: []
  create: []
}>()

const OTHER_GROUP: Record<RecipeGroup, RecipeGroup> = { dish: 'production', production: 'dish' }

const COLUMNS: TableColumn[] = [
  { key: 'name', label: 'Categoria' },
  { key: 'recipes', label: 'Fichas', align: 'end' },
  { key: 'createdAt', label: 'Criada em' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="COLUMNS"
      :rows="categories"
      :row-key="(category: RecipeCategory) => category.id"
      caption="Categorias de ficha"
      :loading="loading || busy"
      :row-muted="(category: RecipeCategory) => !category.is_active"
    >
      <template #cell-name="{ row }">
        <p class="flex max-w-80 min-w-0 items-center gap-2">
          <span class="truncate font-semibold" :class="row.is_active ? 'text-text' : 'text-text-body'" :title="row.name">
            {{ row.name }}
          </span>
          <BaseBadge v-if="!row.is_active" size="sm">Inativa</BaseBadge>
        </p>
        <!-- The link is the information of this screen: a category of the two groups says so -->
        <p v-if="row.groups.includes(OTHER_GROUP[group])" class="text-xs text-text-muted">
          Também em {{ RECIPE_GROUP_LABELS[OTHER_GROUP[group]] }}
        </p>
      </template>
      <template #cell-recipes="{ row }">
        <span class="text-text tabular-nums">{{ row.recipe_count }}</span>
      </template>
      <template #cell-createdAt="{ row }">
        <time :datetime="row.created_at" class="text-xs text-text-muted">{{ formatDate(row.created_at) }}</time>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <RecipeCategoryActionsMenu
            :category="row"
            :disabled="actionsDisabled"
            @request="(action, category) => emit('request', action, category)"
          />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar as categorias" :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else-if="hasFilters" title="Nenhuma categoria encontrada" description="Ajuste a busca ou o filtro." as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <!-- A new restaurant starts from the suggested categories (decision 25), which fill both groups -->
        <BaseEmptyState
          v-else-if="canSuggest"
          title="Nenhuma categoria cadastrada."
          description="Comece pelas categorias mais comuns em cardápios ou crie as suas."
          as="h3"
        >
          <template #actions>
            <BaseButton :loading="suggesting" @click="emit('suggest')">Usar categorias sugeridas</BaseButton>
            <BaseButton variant="secondary" @click="emit('create')">Nova Categoria</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else
          :title="`Nenhuma categoria em ${RECIPE_GROUP_LABELS[group]}`"
          description="Crie uma categoria ou vincule uma existente."
          as="h3"
        >
          <template v-if="!limitReached" #actions>
            <BaseButton @click="emit('create')">Nova Categoria</BaseButton>
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
  </div>
</template>
