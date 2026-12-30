<script setup lang="ts">
import { Info, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseTable, type TableColumn } from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { canEnter } from '../import-selection'
import { RECIPE_CATEGORIES_ROUTE_NAME } from '../route'
import { UNIT_LABELS } from '../constants'
import type { ImportDish, ImportProduction, ImportRecipe } from '../types'
import { formatSavedQuantity, formatTypedQuantity, sheetLines } from '../utils'
import NewTabLink from './NewTabLink.vue'

/** What an open recipe of the preview shows (Tech-spec 29 §6.4). Nothing is calculated here. */
const { recipe, isAdmin = false, stacked = false } = defineProps<{
  recipe: ImportRecipe
  isAdmin?: boolean
  /** One block per ingredient instead of the table, on a phone. */
  stacked?: boolean
}>()
const emit = defineEmits<{ showProduction: [id: number] }>()

const isDish = (value: ImportRecipe): value is ImportDish => 'batch_dishes' in value
const dish = computed(() => (isDish(recipe) ? recipe : null))
const production = computed<ImportProduction | null>(() => (isDish(recipe) ? null : recipe))
/** 1 dish: nothing was divided. */
const batch = computed(() => dish.value?.batch_dishes ?? 1)
const divided = computed(() => batch.value > 1)

const columns = computed<TableColumn[]>(() => [
  { key: 'name', label: 'Insumo' },
  ...(divided.value ? [{ key: 'sheet', label: 'Na planilha', align: 'end' as const }] : []),
  { key: 'gross', label: divided.value ? 'Bruta por prato' : 'Bruta', align: 'end' },
  { key: 'net', label: divided.value ? 'Líquida por prato' : 'Líquida', align: 'end' },
  { key: 'factor', label: 'Fator', align: 'end' },
])

interface Tile {
  label: string
  value: string
  caption?: string
}
const tiles = computed<Tile[]>(() => {
  if (dish.value) {
    const { labor_cost: labor, additional_costs: extras, markup, is_default_markup: byDefault, menu_price: price } = dish.value
    const inSheet = (value: string | undefined) => (divided.value && value ? `${formatMoney(value)} na planilha` : undefined)
    return [
      { label: 'Mão de obra', value: formatMoney(labor?.value ?? null), caption: inSheet(labor?.sheet) },
      { label: 'Gastos adicionais', value: formatMoney(extras?.value ?? null), caption: inSheet(extras?.sheet) },
      { label: 'Markup', value: formatDecimal(markup, { minPlaces: 2 }), caption: byDefault ? 'padrão do sistema' : undefined },
      { label: 'Preço no cardápio', value: formatMoney(price), caption: divided.value ? 'de 1 prato, não é dividido' : undefined },
    ]
  }
  const { labor_cost: labor, losses_cost: losses, min_stock: min, max_stock: max, control_unit: unit } = production.value!
  const limit = (value: string | null) => (value === null || unit === null ? 'Definir depois' : `${formatDecimal(value)} ${UNIT_LABELS[unit]}`)
  return [
    { label: 'Mão de obra do lote', value: formatMoney(labor) },
    { label: 'Perdas do lote', value: formatMoney(losses) },
    { label: 'Estoque mínimo', value: limit(min) },
    { label: 'Estoque máximo', value: limit(max) },
  ]
})

function blockText(errorCount: number): string {
  if (errorCount === 0) return 'Esta produção usa outra que tem erro. Corrija a outra primeiro.'
  const start = `Esta produção tem ${errorCount} ${errorCount === 1 ? 'erro' : 'erros'}.`
  if (recipe.errors.length > 0) return `${start} Corrija a produção também.`
  return `${start} Corrija a produção e ${dish.value ? 'o prato fica pronto junto' : 'esta fica pronta junto'}.`
}
</script>

<template>
  <div class="flex flex-col gap-4 text-sm text-text-body">
    <p v-if="recipe.status === 'existing'">Esta ficha já está no RistoApp e será ignorada.</p>

    <div v-if="recipe.errors.length" data-part="errors" class="flex flex-col gap-3">
      <h3 class="font-semibold text-text">O que corrigir na planilha</h3>
      <ul class="divide-y divide-divider rounded-xl border border-border bg-surface">
        <li v-for="(issue, index) in recipe.errors" :key="index" class="grid gap-x-4 gap-y-1 px-4 py-3 md:grid-cols-[14rem_minmax(0,1fr)]">
          <div>
            <p class="font-semibold text-text">{{ sheetLines(issue.sheet, issue.lines) }}</p>
            <p v-if="issue.field" class="text-xs text-text-muted">{{ issue.field }}</p>
          </div>
          <div class="min-w-0 break-words">
            <p>{{ issue.message }}</p>
            <NewTabLink
              v-if="isAdmin && issue.field === 'Categoria'"
              :to="{ name: RECIPE_CATEGORIES_ROUTE_NAME, query: { grupo: dish ? 'pratos' : 'producao' } }"
              class="mt-1.5"
            >
              Abrir Categorias de Ficha
            </NewTabLink>
          </div>
        </li>
      </ul>
    </div>

    <div v-if="recipe.blocked_by.length" data-part="blocks" class="flex flex-col gap-3">
      <h3 class="font-semibold text-text">Por que não pode entrar</h3>
      <ul class="divide-y divide-divider rounded-xl border border-border bg-surface">
        <li v-for="block in recipe.blocked_by" :key="block.id" class="grid gap-x-4 gap-y-1 px-4 py-3 md:grid-cols-[14rem_minmax(0,1fr)]">
          <div>
            <p class="font-semibold text-text">Produção {{ block.name }}</p>
            <p class="text-xs text-text-muted">Usada na linha {{ block.line }} de Ingredientes</p>
          </div>
          <p>{{ blockText(block.error_count) }}</p>
        </li>
      </ul>
      <button
        v-for="block in recipe.blocked_by"
        :key="block.id"
        type="button"
        class="w-fit rounded-sm text-left text-xs font-semibold text-primary underline underline-offset-2 hover:text-primary-hover focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
        @click="emit('showProduction', block.id)"
      >
        Ver {{ block.name }} na aba Produções
      </button>
    </div>

    <ul v-if="recipe.warnings.length" data-part="warnings" class="flex flex-col gap-2 text-amber">
      <li v-for="(issue, index) in recipe.warnings" :key="index" class="flex items-start gap-2">
        <TriangleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <span>{{ sheetLines(issue.sheet, issue.lines) }} · {{ issue.message }}</span>
      </li>
    </ul>

    <template v-if="canEnter(recipe)">
      <p v-if="divided" data-part="divided" class="flex items-start gap-2">
        <Info class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <span>
          A receita rende {{ batch }} pratos. O RistoApp dividiu quantidades e custos por {{ batch }} para cadastrar a ficha de 1
          prato.
        </span>
      </p>

      <BaseTable
        :columns="columns"
        :rows="recipe.items"
        :row-key="(row) => row.name"
        :caption="`Insumos de ${recipe.name}`"
        :sticky-first-column="false"
        :stacked="stacked"
      >
        <template #cell-name="{ row }">
          <span class="flex flex-wrap items-center gap-2 font-medium text-text">
            {{ row.name }}
            <BaseBadge v-if="row.from_file" tone="violet" dot>Do arquivo</BaseBadge>
          </span>
        </template>
        <template #cell-sheet="{ row }">
          <span class="whitespace-nowrap text-text-muted tabular-nums">{{ formatTypedQuantity(row.sheet_quantity, row.sheet_unit) }}</span>
        </template>
        <template #cell-gross="{ row }">
          <span class="font-semibold whitespace-nowrap text-text tabular-nums">{{ formatSavedQuantity(row.gross_quantity, row.unit) }}</span>
        </template>
        <template #cell-net="{ row }">
          <span class="whitespace-nowrap text-text tabular-nums">{{ formatSavedQuantity(row.net_quantity, row.unit) }}</span>
        </template>
        <template #cell-factor="{ row }">
          <span class="text-text tabular-nums">{{ formatDecimal(row.correction_factor, { minPlaces: 2 }) }}</span>
        </template>
        <template #card="{ row }">
          <p class="flex flex-wrap items-center gap-2 font-medium text-text">
            {{ row.name }}
            <BaseBadge v-if="row.from_file" tone="violet" dot>Do arquivo</BaseBadge>
          </p>
          <dl class="mt-2 grid grid-cols-2 gap-x-4 gap-y-1 text-xs tabular-nums">
            <template v-if="divided">
              <dt class="text-text-muted">Na planilha</dt>
              <dd class="text-right text-text">{{ formatTypedQuantity(row.sheet_quantity, row.sheet_unit) }}</dd>
            </template>
            <dt class="text-text-muted">{{ divided ? 'Bruta por prato' : 'Bruta' }}</dt>
            <dd class="text-right font-semibold text-text">{{ formatSavedQuantity(row.gross_quantity, row.unit) }}</dd>
            <dt class="text-text-muted">{{ divided ? 'Líquida por prato' : 'Líquida' }}</dt>
            <dd class="text-right text-text">{{ formatSavedQuantity(row.net_quantity, row.unit) }}</dd>
            <dt class="text-text-muted">Fator</dt>
            <dd class="text-right text-text">{{ formatDecimal(row.correction_factor, { minPlaces: 2 }) }}</dd>
          </dl>
        </template>
      </BaseTable>

      <dl data-part="tiles" class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div v-for="tile in tiles" :key="tile.label" class="rounded-xl border border-border bg-surface px-3 py-2.5">
          <dt class="text-xs text-text-muted">{{ tile.label }}</dt>
          <dd>
            <span class="font-semibold text-text tabular-nums">{{ tile.value }}</span>
            <span v-if="tile.caption" class="block text-xs text-text-muted">{{ tile.caption }}</span>
          </dd>
        </div>
      </dl>
    </template>
  </div>
</template>
