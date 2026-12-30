<script setup lang="ts">
import { Tag, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseBadge, BaseButton, BaseEmptyState, BaseTable, BaseTooltip, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { RECIPE_ROUTE_NAME } from '../route'
import { RECIPE_TYPE_LABELS } from '../constants'
import type { RecipeAction, RecipeListItem, RecipeType } from '../types'
import { formatPercent } from '../utils'
import { HEALTH_CMV_CLASSES } from './health-presentation'
import RecipeActionsMenu from './RecipeActionsMenu.vue'
import RecipeStatusBadge from './RecipeStatusBadge.vue'

const {
  recipes,
  showValues,
  canEdit,
  loading = false,
  busy = false,
  actionsDisabled = false,
  hasFilters = false,
  detailRouteName = RECIPE_ROUTE_NAME,
  type = null,
} = defineProps<{
  recipes: RecipeListItem[]
  /** Cost, price and CMV columns: hidden from cooks (decision 31). */
  showValues: boolean
  /** Edit and status actions in the row menu; the cook sees "Ver ficha" only. */
  canEdit: boolean
  /** First load: skeleton rows. */
  loading?: boolean
  /** A new page or filter is loading: the current rows stay, busy. */
  busy?: boolean
  /** Another action is running. */
  actionsDisabled?: boolean
  hasFilters?: boolean
  /** The detail of the app, or of the device (Tech-spec 16). */
  detailRouteName?: string
  /** The tab; null on the shared device, which lists every type with the columns of the dishes. */
  type?: RecipeType | null
}>()

const emit = defineEmits<{
  request: [action: RecipeAction, recipe: RecipeListItem]
  clearFilters: []
}>()

const columns = computed<TableColumn[]>(() => [
  // Phone: the code and the category leave the row; the name stays while the table scrolls (audit ENH-005)
  { key: 'code', label: 'Código', class: 'hidden sm:table-cell' },
  { key: 'name', label: 'Ficha técnica', sticky: true },
  { key: 'category', label: 'Categoria', class: 'hidden sm:table-cell' },
  ...(showValues && type === 'sub_recipe'
    ? ([{ key: 'cost', label: 'Custo por porção', align: 'end' }] satisfies TableColumn[])
    : showValues
      ? ([
          { key: 'cost', label: 'Custo do prato (CMV)', align: 'end' },
          { key: 'price', label: 'Preço de venda', align: 'end' },
          { key: 'cmv', label: 'CMV %', align: 'center' },
        ] satisfies TableColumn[])
      : []),
  { key: 'status', label: 'Situação', align: 'center' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
])

// An inactive recipe keeps no color, as an inactive item (Inventory 05 revision 3)
const isAlert = (recipe: RecipeListItem) => recipe.is_active && recipe.health === 'alert'
const cmvClass = (recipe: RecipeListItem) =>
  recipe.is_active && recipe.health ? HEALTH_CMV_CLASSES[recipe.health] : 'text-text-body'
// Each tab has its own empty state (Tech-spec 21 §7.4); the device keeps the text of every type
const emptyTitle = computed(() =>
  type ? `Nenhum ${type === 'final_dish' ? 'prato' : 'preparo'} cadastrado` : 'Nenhuma ficha técnica cadastrada.',
)
const emptyDescription = computed(() =>
  type === 'final_dish'
    ? `Os ${RECIPE_TYPE_LABELS.final_dish.noun} cadastrados aparecem aqui com custo, preço de venda e CMV.`
    : type === 'sub_recipe'
      ? 'Os preparos cadastrados aparecem aqui com custo, rendimento e validade.'
      : 'As fichas cadastradas aparecem aqui com custo, preço de venda e CMV.',
)
const strongText = (recipe: RecipeListItem) => (recipe.is_active ? 'text-text' : 'text-text-body')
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
    >
      <template #cell-code="{ row }">
        <span class="font-mono text-xs whitespace-nowrap text-text-muted">{{ row.code }}</span>
      </template>
      <template #cell-name="{ row }">
        <p class="flex max-w-56 min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
          <RouterLink
            :to="{ name: detailRouteName, params: { recipeId: row.id } }"
            class="font-bold hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            :class="strongText(row)"
          >
            {{ row.name }}
          </RouterLink>
          <!-- Some ingredient without cost: the costs of the row are lower than real -->
          <BaseTooltip v-if="row.missing_cost" text="Algum insumo está sem custo.">
            <span data-part="missing-cost" tabindex="0" class="inline-flex shrink-0 rounded-sm text-amber focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none">
              <TriangleAlert class="size-4" aria-hidden="true" />
              <span class="sr-only">Algum insumo está sem custo.</span>
            </span>
          </BaseTooltip>
          <!-- A sub-recipe without shelf life cannot be produced (production decision 56) -->
          <BaseBadge v-if="row.has_shelf_life === false" data-part="no-shelf-life" tone="amber" size="sm" shape="pill" class="whitespace-nowrap">
            Sem validade
          </BaseBadge>
        </p>
      </template>
      <template #cell-category="{ row }">
        <!-- One icon for every category: they are the user's own (D2) -->
        <span
          class="flex max-w-36 items-center gap-1.5 text-xs font-medium"
          :class="row.category.is_active ? 'text-text-body' : 'text-text-muted'"
          :title="row.category.is_active ? undefined : 'Categoria inativa'"
        >
          <Tag class="size-3.5 shrink-0" aria-hidden="true" />
          <span>{{ row.category.name }}</span>
        </span>
      </template>
      <template #cell-cost="{ row }">
        <span data-part="cost" class="font-bold whitespace-nowrap tabular-nums" :class="isAlert(row) ? 'text-danger' : strongText(row)">
          {{ formatMoney(row.cost_per_portion) }}
        </span>
      </template>
      <template #cell-price="{ row }">
        <span class="text-xs font-semibold whitespace-nowrap tabular-nums" :class="strongText(row)">
          {{ formatMoney(row.menu_price) }}
        </span>
      </template>
      <template #cell-cmv="{ row }">
        <span data-part="cmv" class="text-xs font-bold whitespace-nowrap tabular-nums" :class="cmvClass(row)">
          {{ formatPercent(row.cmv_percent) }}
        </span>
      </template>
      <template #cell-status="{ row }">
        <RecipeStatusBadge :recipe="row" />
      </template>
      <template #cell-actions="{ row }">
        <div class="flex justify-end">
          <RecipeActionsMenu
            :recipe="row"
            :can-edit="canEdit"
            :disabled="actionsDisabled"
            :detail-route-name="detailRouteName"
            @request="(action, recipe) => emit('request', action, recipe)"
          />
        </div>
      </template>
      <template #empty>
        <BaseEmptyState
          v-if="hasFilters"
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
