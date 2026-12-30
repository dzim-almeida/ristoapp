<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseButton, BaseEmptyState, BaseTable, type TableColumn } from '@/shared/components'

import { RECIPE_ROUTE_NAME } from '../route'
import type { RecipeAction, RecipeListItem, RecipeListValueKey, RecipeRef, RecipeType } from '../types'
import RecipeActionsMenu from './RecipeActionsMenu.vue'
import RecipeHealthBadge from './RecipeHealthBadge.vue'
import RecipeListValue from './RecipeListValue.vue'
import RecipeStatusBadge from './RecipeStatusBadge.vue'

const {
  recipes,
  showValues,
  canEdit,
  canDelete = false,
  loading = false,
  busy = false,
  error = null,
  actionsDisabled = false,
  hasFilters = false,
  phone = false,
  detailRouteName = RECIPE_ROUTE_NAME,
  type = null,
} = defineProps<{
  recipes: RecipeListItem[]
  /** Costs, price, CMV and health: hidden from cooks (decision 31). */
  showValues: boolean
  /** Edit and status actions in the row menu; the cook sees "Ver ficha" only. */
  canEdit: boolean
  /** Admin only (review R11). */
  canDelete?: boolean
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Message of the failed load. */
  error?: string | null
  /** Another action is running. */
  actionsDisabled?: boolean
  hasFilters?: boolean
  /** Phone: rows as cards, without sideways scrolling. */
  phone?: boolean
  /** The detail of the app, or of the device (Tech-spec 16). */
  detailRouteName?: string
  /** The tab; null on the shared device, which lists every type with its own columns. */
  type?: RecipeType | null
}>()

const emit = defineEmits<{
  request: [action: RecipeAction, recipe: RecipeRef]
  clearFilters: []
  retry: []
}>()

type ValueColumn = TableColumn & { key: RecipeListValueKey }

const DISH_VALUES: ValueColumn[] = [
  { key: 'cost', label: 'Custo do prato (CMV)', align: 'end' },
  { key: 'price', label: 'Preço de venda', align: 'end' },
  { key: 'cmv', label: 'CMV %', align: 'end' },
]
const YIELD: ValueColumn = { key: 'yield', label: 'Rendimento', align: 'end' }
const SHELF_LIFE: ValueColumn = { key: 'shelfLife', label: 'Validade' }

/** The values of the tab, in the order of the columns and of the phone card (Tech-spec 36 §6.1). */
const valueColumns = computed<ValueColumn[]>(() => {
  if (type === null) return [{ key: 'type', label: 'Tipo' }, YIELD, SHELF_LIFE]
  if (type === 'final_dish') return showValues ? DISH_VALUES : []
  return showValues
    ? [{ key: 'total', label: 'Custo total', align: 'end' }, YIELD, { key: 'unitCost', label: 'Custo por unidade', align: 'end' }, SHELF_LIFE]
    : [YIELD, SHELF_LIFE]
})
/** Titles longer than their values: two lines, so the actions stay on a 1280 px screen (Tech-spec 36 D1). */
const WRAPPED_TITLES: RecipeListValueKey[] = ['cost', 'price', 'unitCost']
const showHealth = computed(() => showValues && type === 'final_dish')

const columns = computed<TableColumn[]>(() => [
  // The name stays while the table scrolls sideways (audit ENH-005); the code is under it (D1)
  { key: 'name', label: 'Ficha técnica', sticky: true },
  { key: 'category', label: 'Categoria' },
  ...valueColumns.value,
  ...(showHealth.value ? [{ key: 'health', label: 'Saúde' }] : []),
  { key: 'status', label: 'Situação' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
])

const categoryTitle = ({ category }: RecipeListItem) =>
  category.is_active ? category.name : `${category.name} (categoria inativa)`
// Each tab has its own empty state (Tech-spec 21 §7.4); the device keeps the text of every type
const emptyTitle = computed(() =>
  type ? `Nenhum ${type === 'final_dish' ? 'prato' : 'preparo'} cadastrado` : 'Nenhuma ficha técnica cadastrada.',
)
const emptyDescription = computed(() =>
  type === 'final_dish'
    ? 'Os pratos cadastrados aparecem aqui com custo, preço de venda e CMV.'
    : type === 'sub_recipe'
      ? 'Os preparos cadastrados aparecem aqui com custo, rendimento e validade.'
      : 'As fichas cadastradas aparecem aqui com rendimento e validade.',
)
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the screen: its own border and radius go away -->
    <BaseTable
      :columns="columns"
      :rows="recipes"
      :row-key="(recipe: RecipeListItem) => recipe.id"
      caption="Fichas técnicas"
      :loading="loading || busy"
      :row-muted="(recipe: RecipeListItem) => !recipe.is_active"
      :stacked="phone"
    >
      <template v-for="key in WRAPPED_TITLES" :key="key" #[`header-${key}`]="{ column }">
        <span class="block min-w-20 whitespace-normal">{{ column.label }}</span>
      </template>
      <template #cell-name="{ row }">
        <!-- minmax: the column gives way to the values before the table scrolls, down to 160 px -->
        <div class="grid grid-cols-[minmax(--spacing(40),--spacing(72))]">
          <RouterLink
            :to="{ name: detailRouteName, params: { recipeId: row.id } }"
            class="block truncate rounded font-semibold hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            :class="row.is_active ? 'text-text' : 'text-text-muted'"
            :title="row.name"
          >
            {{ row.name }}
          </RouterLink>
          <p data-part="code" class="mt-0.5 font-mono text-xs text-text-muted">{{ row.code }}</p>
        </div>
      </template>
      <template #cell-category="{ row }">
        <div class="grid grid-cols-[minmax(--spacing(20),--spacing(40))]">
          <p
            data-part="category"
            class="truncate"
            :class="row.is_active && row.category.is_active ? 'text-text' : 'text-text-muted'"
            :title="categoryTitle(row)"
          >
            {{ row.category.name }}
          </p>
        </div>
      </template>
      <template v-for="column in valueColumns" :key="column.key" #[`cell-${column.key}`]="{ row }">
        <RecipeListValue :recipe="row" :value="column.key" />
      </template>
      <template #cell-health="{ row }">
        <span data-part="health"><RecipeHealthBadge :recipe="row" /></span>
      </template>
      <template #cell-status="{ row }">
        <span data-part="status"><RecipeStatusBadge :active="row.is_active" /></span>
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <RecipeActionsMenu
            :recipe="row"
            :can-edit="canEdit"
            :can-delete="canDelete"
            :disabled="actionsDisabled"
            :detail-route-name="detailRouteName"
            @request="(action, recipe) => emit('request', action, recipe)"
          />
        </div>
      </template>

      <!-- Phone: one card per recipe, the menu in the corner (Tech-spec 36 §6.3) -->
      <template #card="{ row }">
        <div class="flex flex-col gap-3" :class="row.is_active ? '' : 'opacity-60'">
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0">
              <RouterLink
                :to="{ name: detailRouteName, params: { recipeId: row.id } }"
                class="block truncate rounded text-sm font-semibold text-text hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                :title="row.name"
              >
                {{ row.name }}
              </RouterLink>
              <p class="mt-0.5 truncate text-xs text-text-muted" :title="categoryTitle(row)">
                <span class="font-mono">{{ row.code }}</span> · {{ row.category.name }}
              </p>
            </div>
            <RecipeActionsMenu
              :recipe="row"
              :can-edit="canEdit"
              :can-delete="canDelete"
              :disabled="actionsDisabled"
              :detail-route-name="detailRouteName"
              @request="(action, recipe) => emit('request', action, recipe)"
            />
          </div>
          <div class="flex flex-wrap gap-2">
            <RecipeHealthBadge v-if="showHealth" :recipe="row" />
            <RecipeStatusBadge :active="row.is_active" />
          </div>
          <dl v-if="valueColumns.length > 0" class="grid grid-cols-2 gap-x-4 gap-y-2">
            <div v-for="column in valueColumns" :key="column.key" class="min-w-0">
              <dt class="text-xs text-text-muted">{{ column.label }}</dt>
              <dd class="text-sm"><RecipeListValue :recipe="row" :value="column.key" /></dd>
            </div>
          </dl>
        </div>
      </template>

      <template #empty>
        <BaseEmptyState v-if="error" title="Não foi possível carregar as fichas técnicas" :description="error" as="h3">
          <template #actions>
            <BaseButton variant="secondary" @click="emit('retry')">Tentar novamente</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState
          v-else-if="hasFilters"
          title="Nenhuma ficha encontrada com os filtros atuais."
          description="Ajuste a busca ou os filtros."
          as="h3"
        >
          <template #actions>
            <BaseButton variant="secondary" @click="emit('clearFilters')">Limpar filtros</BaseButton>
          </template>
        </BaseEmptyState>
        <BaseEmptyState v-else :title="emptyTitle" :description="emptyDescription" as="h3">
          <template #actions>
            <slot name="empty-actions" />
          </template>
        </BaseEmptyState>
      </template>
    </BaseTable>
  </div>
</template>
