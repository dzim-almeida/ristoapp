<script setup lang="ts">
import { ChevronDown, ChevronUp, Link2 } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'

import {
  BaseBadge, BaseButton, BaseCheckbox, BaseIconButton, BaseSegmentedControl, BaseSelect, BaseTable, BaseTableFooter,
  type BadgeTone, type SelectOption, type TableColumn,
} from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { IMPORT_PAGE_SIZE, UNIT_LABELS } from '../constants'
import { canEnter } from '../import-selection'
import { RECIPE_ROUTE_NAME } from '../route'
import { formatShelfLife } from '../schemas/conservation-mode.schema'
import type { ImportDish, ImportProduction, ImportRecipe, ImportStatus, RecipeImportPreview } from '../types'
import { dishesCount, productionsCount } from '../utils'
import NewTabLink from './NewTabLink.vue'
import RecipeImportDetail from './RecipeImportDetail.vue'

type Tab = 'productions' | 'dishes'

const { preview, selected, allSelected, disabled = false, isAdmin = false } = defineProps<{
  preview: RecipeImportPreview
  selected: ReadonlySet<number>
  /** Every recipe that can enter is marked, in both tabs. */
  allSelected: boolean
  disabled?: boolean
  isAdmin?: boolean
}>()
const emit = defineEmits<{ toggle: [id: number, marked: boolean]; toggleAll: [] }>()
defineSlots<{
  /** Between the toolbar and the table: what went along when a production was unmarked. */
  notice?(): unknown
}>()

const root = useTemplateRef<HTMLElement>('root')
// One card per recipe on a phone (§6.8)
const phone = useMediaQuery('(max-width: 639px)')

const tab = ref<Tab>(preview.productions.length > 0 ? 'productions' : 'dishes')
const status = ref<ImportStatus | null>(null)
const page = ref(1)
const open = ref(new Set<number>())
watch([tab, status], () => (page.value = 1))

const tabs = computed(() => [
  { value: 'productions', label: `Produções (${preview.productions.length})` },
  { value: 'dishes', label: `Pratos (${preview.dishes.length})` },
])
const statusOptions: SelectOption[] = [
  { value: null, label: 'Todas as situações' },
  { value: 'ready', label: 'Prontas' },
  { value: 'warning', label: 'Com aviso' },
  { value: 'error', label: 'Com erro' },
  { value: 'existing', label: 'Já cadastradas' },
]

const all = computed<ImportRecipe[]>(() => (tab.value === 'productions' ? preview.productions : preview.dishes))
const rows = computed(() => (status.value ? all.value.filter((recipe) => recipe.status === status.value) : all.value))
const pageRows = computed(() => rows.value.slice((page.value - 1) * IMPORT_PAGE_SIZE, page.value * IMPORT_PAGE_SIZE))
// Checking the file again can leave the page past the end
watch(rows, (current) => {
  page.value = Math.min(page.value, Math.max(1, Math.ceil(current.length / IMPORT_PAGE_SIZE)))
})
const showToggleAll = computed(() => rows.value.some(canEnter))

const columns = computed<TableColumn[]>(() => [
  { key: 'select', label: 'Marcar', hideLabel: true, width: 'w-12' },
  { key: 'name', label: tab.value === 'productions' ? 'Produção' : 'Prato', sticky: true },
  { key: 'yield', label: 'Rende' },
  { key: 'items', label: 'Insumos' },
  tab.value === 'productions'
    ? { key: 'conservation', label: 'Conservação' }
    : { key: 'price', label: 'Preço no cardápio', align: 'end' },
  { key: 'status', label: 'Situação' },
  { key: 'open', label: 'Detalhes', hideLabel: true, align: 'end', width: 'w-16' },
])

const production = (recipe: ImportRecipe): ImportProduction | null => ('shelf_lives' in recipe ? recipe : null)
const dish = (recipe: ImportRecipe): ImportDish | null => ('batch_dishes' in recipe ? recipe : null)

function yields(recipe: ImportRecipe): { main: string; note?: string } {
  const made = production(recipe)
  if (made) {
    const { yield_quantity: quantity, control_unit: unit, portions } = made
    const main = quantity === null ? '—' : `${formatDecimal(quantity)}${unit ? ` ${UNIT_LABELS[unit]}` : ''}`
    return { main, note: portions === null ? undefined : portions === 1 ? '1 porção' : `${portions} porções` }
  }
  const batch = dish(recipe)!.batch_dishes
  if (batch === null) return { main: '—' }
  return { main: dishesCount(batch), note: batch > 1 ? `dividido por ${batch}` : undefined }
}
const itemsText = (recipe: ImportRecipe): string => `${recipe.items_count} ${recipe.items_count === 1 ? 'insumo' : 'insumos'}`
const usesText = (recipe: ImportRecipe): string => `${productionsCount(recipe.uses.length)} do arquivo`
const conservation = (recipe: ImportRecipe): string[] =>
  production(recipe)!.shelf_lives.map((life) => `${life.mode}, ${formatShelfLife(life.shelf_life)}`)

const tones: Record<ImportStatus, BadgeTone> = { ready: 'success', warning: 'amber', error: 'danger', existing: 'neutral' }
/** The badge agrees with the noun: "Pronta" for a production, "Pronto" for a dish. */
function statusLabel(recipe: ImportRecipe): string {
  const ending = production(recipe) ? 'a' : 'o'
  const labels: Record<ImportStatus, string> = {
    ready: `Pront${ending}`, warning: 'Com aviso', error: 'Com erro', existing: `Já cadastrad${ending}`,
  }
  return labels[recipe.status]
}
function statusNote(recipe: ImportRecipe): string {
  if (recipe.status === 'warning') return `${recipe.warnings.length} ${recipe.warnings.length === 1 ? 'aviso' : 'avisos'}`
  if (recipe.status !== 'error') return ''
  const count = recipe.errors.length
  if (count > 0) return `${count} ${count === 1 ? 'erro' : 'erros'} para corrigir`
  return recipe.blocked_by.length === 1
    ? `Usa ${recipe.blocked_by[0]!.name}, que tem erro`
    : `Usa ${recipe.blocked_by.length} produções com erro`
}

/** "produções", "pratos com erro", "prato pronto": what the footer and the empty state count. */
function noun(total: number): string {
  const plural = total !== 1
  const isProduction = tab.value === 'productions'
  const name = isProduction ? (plural ? 'produções' : 'produção') : plural ? 'pratos' : 'prato'
  const ending = `${isProduction ? 'a' : 'o'}${plural ? 's' : ''}`
  const states: Record<ImportStatus, string> = {
    ready: ` pront${ending}`, warning: ' com aviso', error: ' com erro', existing: ` já cadastrad${ending}`,
  }
  return name + (status.value ? states[status.value] : '')
}
const emptyText = computed(() => `${tab.value === 'productions' ? 'Nenhuma' : 'Nenhum'} ${noun(1)}${status.value ? '' : ' no arquivo'}.`)

function toggleOpen(id: number): void {
  const next = new Set(open.value)
  if (!next.delete(id)) next.add(id)
  open.value = next
}

/** From a blocked recipe to the production that blocks it: tab, page, open and with the focus. */
async function showProduction(id: number): Promise<void> {
  tab.value = 'productions'
  status.value = null
  await nextTick()
  page.value = Math.floor(preview.productions.findIndex((recipe) => recipe.id === id) / IMPORT_PAGE_SIZE) + 1
  open.value = new Set([...open.value, id])
  await nextTick()
  const button = root.value?.querySelector<HTMLElement>(`[data-open="${id}"]`)
  button?.focus({ preventScroll: true })
  button?.scrollIntoView?.({ block: 'center' })
}
</script>

<template>
  <section ref="root" aria-labelledby="import-review-title" class="min-w-0 overflow-hidden rounded-2xl border border-border bg-surface">
    <div class="flex flex-col gap-4 p-4 sm:p-5">
      <div>
        <h2 id="import-review-title" tabindex="-1" class="text-sm font-bold text-text outline-none">Conferência das fichas</h2>
        <p class="mt-1 text-xs text-text-muted">
          Os números já são os que vão para o RistoApp. Para mudar algo, corrija no Excel e envie de novo.
        </p>
      </div>
      <div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <BaseSegmentedControl v-model="tab" :options="tabs" legend="Tipo de ficha" tone="brand" :disabled="disabled" :block="phone" />
        <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
          <BaseSelect v-model="status" :options="statusOptions" label="Situação" :highlighted="status !== null" :disabled="disabled" class="sm:w-52" />
          <BaseButton v-if="showToggleAll" variant="secondary" :disabled="disabled" @click="emit('toggleAll')">
            {{ allSelected ? 'Desmarcar todas' : 'Marcar todas' }}
          </BaseButton>
        </div>
      </div>
      <slot name="notice" />
    </div>

    <BaseTable
      class="rounded-none! border-x-0! border-b-0!"
      :columns="columns"
      :rows="pageRows"
      :row-key="(row) => String(row.id)"
      :caption="tab === 'productions' ? 'Produções do arquivo' : 'Pratos do arquivo'"
      :row-muted="(row) => row.status === 'existing'"
      :row-expanded="(row) => open.has(row.id)"
      :stacked="phone"
    >
      <template #cell-select="{ row }">
        <BaseCheckbox v-if="canEnter(row)" :model-value="selected.has(row.id)" :disabled="disabled" @update:model-value="emit('toggle', row.id, $event)">
          <span class="sr-only">Marcar {{ row.name }}</span>
        </BaseCheckbox>
        <span v-else class="text-text-muted" aria-label="Não pode ser marcada" role="img">—</span>
      </template>
      <template #cell-name="{ row }">
        <p :class="['min-w-40 font-semibold break-words', row.status !== 'existing' && 'text-text']">{{ row.name }}</p>
        <p v-if="row.category" class="text-xs text-text-muted">{{ row.category }}</p>
      </template>
      <template #cell-yield="{ row }">
        <p :class="['whitespace-nowrap', row.status !== 'existing' && 'text-text']">{{ yields(row).main }}</p>
        <p v-if="yields(row).note" class="text-xs whitespace-nowrap text-text-muted">{{ yields(row).note }}</p>
      </template>
      <template #cell-items="{ row }">
        <p :class="['whitespace-nowrap', row.status !== 'existing' && 'text-text']">{{ itemsText(row) }}</p>
        <p v-if="row.uses.length" class="flex items-center gap-1 text-xs whitespace-nowrap text-violet">
          <Link2 class="size-3" aria-hidden="true" />{{ usesText(row) }}
        </p>
      </template>
      <template #cell-conservation="{ row }">
        <p v-for="(life, index) in conservation(row)" :key="index" :class="['whitespace-nowrap', index === 0 ? row.status !== 'existing' && 'text-text' : 'text-xs text-text-muted']">
          {{ life }}
        </p>
        <span v-if="conservation(row).length === 0">—</span>
      </template>
      <template #cell-price="{ row }">
        <span :class="['font-semibold whitespace-nowrap tabular-nums', row.status !== 'existing' && 'text-text']">{{ formatMoney(dish(row)!.menu_price) }}</span>
      </template>
      <template #cell-status="{ row }">
        <div class="min-w-32">
          <BaseBadge :tone="tones[row.status]" dot>{{ statusLabel(row) }}</BaseBadge>
          <p v-if="statusNote(row)" class="mt-1 text-xs text-text-muted">{{ statusNote(row) }}</p>
          <template v-if="row.existing">
            <p v-if="!row.existing.is_active" class="mt-1 text-xs text-text-muted">Está inativa</p>
            <NewTabLink :to="{ name: RECIPE_ROUTE_NAME, params: { recipeId: row.existing.id } }" class="mt-1">Abrir ficha</NewTabLink>
          </template>
        </div>
      </template>
      <template #cell-open="{ row }">
        <BaseIconButton
          :label="`Ver detalhes de ${row.name}`"
          :icon="open.has(row.id) ? ChevronUp : ChevronDown"
          :tooltip="false"
          :aria-expanded="open.has(row.id)"
          :data-open="row.id"
          :class="open.has(row.id) && 'bg-surface-subtle'"
          @click="toggleOpen(row.id)"
        />
      </template>
      <template #expanded="{ row }">
        <!-- The visible width, still while the table scrolls sideways (as the empty state of BaseTable);
             from 1280 px on under the name, past the column of the box, as the frame -->
        <div class="sticky left-0 w-[calc(100cqw-3rem)] xl:pl-13">
          <RecipeImportDetail :recipe="row" :is-admin="isAdmin" @show-production="showProduction" />
        </div>
      </template>

      <template #card="{ row }">
        <div class="flex items-start">
          <BaseCheckbox v-if="canEnter(row)" class="-mt-2.5" :model-value="selected.has(row.id)" :disabled="disabled" @update:model-value="emit('toggle', row.id, $event)">
            <span class="sr-only">Marcar {{ row.name }}</span>
          </BaseCheckbox>
          <div class="min-w-0 flex-1">
            <p :class="['font-semibold break-words', row.status !== 'existing' && 'text-text']">{{ row.name }}</p>
            <p v-if="row.category" class="text-xs text-text-muted">{{ row.category }}</p>
          </div>
        </div>
        <dl class="mt-3 grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1.5 text-sm">
          <dt class="text-text-muted">Rende</dt>
          <dd class="text-right">{{ yields(row).main }}<span v-if="yields(row).note" class="text-text-muted"> · {{ yields(row).note }}</span></dd>
          <dt class="text-text-muted">Insumos</dt>
          <dd class="text-right">{{ itemsText(row) }}<span v-if="row.uses.length" class="block text-xs text-violet">{{ usesText(row) }}</span></dd>
          <template v-if="production(row)">
            <dt class="text-text-muted">Conservação</dt>
            <dd class="text-right">
              <span v-for="(life, index) in conservation(row)" :key="index" class="block">{{ life }}</span>
              <span v-if="conservation(row).length === 0">—</span>
            </dd>
          </template>
          <template v-else>
            <dt class="text-text-muted">Preço no cardápio</dt>
            <dd class="text-right font-semibold tabular-nums">{{ formatMoney(dish(row)!.menu_price) }}</dd>
          </template>
        </dl>
        <div class="mt-3 flex flex-wrap items-center justify-between gap-3">
          <div>
            <BaseBadge :tone="tones[row.status]" dot>{{ statusLabel(row) }}</BaseBadge>
            <p v-if="statusNote(row)" class="mt-1 text-xs text-text-muted">{{ statusNote(row) }}</p>
            <template v-if="row.existing">
              <p v-if="!row.existing.is_active" class="mt-1 text-xs text-text-muted">Está inativa</p>
              <NewTabLink :to="{ name: RECIPE_ROUTE_NAME, params: { recipeId: row.existing.id } }" class="mt-1">Abrir ficha</NewTabLink>
            </template>
          </div>
          <BaseButton
            variant="secondary"
            size="sm"
            :trailing-icon="open.has(row.id) ? ChevronUp : ChevronDown"
            :aria-label="`${open.has(row.id) ? 'Fechar' : 'Ver'} detalhes de ${row.name}`"
            :aria-expanded="open.has(row.id)"
            :data-open="row.id"
            @click="toggleOpen(row.id)"
          >
            {{ open.has(row.id) ? 'Fechar detalhes' : 'Ver detalhes' }}
          </BaseButton>
        </div>
        <div v-if="open.has(row.id)" data-part="card-detail" class="mt-4 border-t border-divider pt-4">
          <RecipeImportDetail :recipe="row" :is-admin="isAdmin" stacked @show-production="showProduction" />
        </div>
      </template>

      <template #empty>
        <p class="text-center text-sm text-text-muted">{{ emptyText }}</p>
      </template>
    </BaseTable>
    <BaseTableFooter
      v-model:page="page"
      :page-size="IMPORT_PAGE_SIZE"
      :count="pageRows.length"
      :total="rows.length"
      :noun="noun"
      label="Paginação da conferência"
    />
  </section>
</template>
