<script setup lang="ts">
import { ArrowLeftRight, Ban, ChefHat, CircleAlert, Package, Search, Sparkles, TrendingUp, Undo2, X, type LucideIcon } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import {
  BaseBadge,
  BaseButton,
  BaseCheckbox,
  BaseEmptyState,
  BaseFilterBar,
  BaseIconTile,
  BaseInput,
  BasePagination,
  BaseSegmentedControl,
  BaseTable,
  BaseTooltip,
  type IconTileTone,
  type TableColumn,
} from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { PAIRING_PAGE_SIZE } from '../constants'
import type { LinkTarget } from '../composables/usePairing'
import type { PairingProduct, PairingTab } from '../types'
import { groupProducts, matchesSearch, productGroup, type ProductGroup } from '../utils'
import SuggestionCell from './SuggestionCell.vue'
import TargetPicker from './TargetPicker.vue'

const {
  products,
  busyKeys = [],
  rowErrors = {},
  accepting = false,
  ignoring = false,
} = defineProps<{
  products: PairingProduct[]
  /** The rows being saved: each one stays disabled until its own request ends. */
  busyKeys?: string[]
  rowErrors?: Record<string, string>
  accepting?: boolean
  /** A batch of "Ignorar" is being saved (Sales 17). */
  ignoring?: boolean
}>()

// The page saves (usePairing) and confirms the batches: the table only says what the admin chose
const emit = defineEmits<{
  link: [product: PairingProduct, target: LinkTarget]
  unlink: [product: PairingProduct]
  accept: [product: PairingProduct]
  acceptAll: []
  ignore: [product: PairingProduct]
  /** rest: "Ignorar restantes" (every pending row), not the selection. */
  ignoreMany: [products: PairingProduct[], rest: boolean]
}>()

/** The tab; a story or a page may open another one. */
const tab = defineModel<PairingTab>('tab', { default: 'pending' })
const search = ref('')
const page = ref(1)
/** A paired row reopened by "Trocar". */
const editing = ref<string | null>(null)
/** The keys of the pending rows chosen for "Ignorar selecionados" (Sales 17 D4). */
const selected = ref<string[]>([])
watch([tab, search], () => {
  page.value = 1
  editing.value = null
  selected.value = []
})

const TAB_OF: Record<PairingProduct['status'], PairingTab> = { pending: 'pending', suggested: 'pending', linked: 'paired', ignored: 'ignored' }
const count = (wanted: PairingTab) => products.filter((product) => TAB_OF[product.status] === wanted).length
const tabs = computed(() => [
  { value: 'pending', label: `Pendentes (${count('pending')})` },
  { value: 'paired', label: `Pareados (${count('paired')})` },
  { value: 'ignored', label: `Ignorados (${count('ignored')})` },
])
const isPending = computed(() => tab.value === 'pending')
const pendingProducts = computed(() => products.filter((product) => TAB_OF[product.status] === 'pending'))

/** Pending products with a high-confidence suggestion: what "Aceitar todas" applies (Sales 12 D5). */
const acceptable = computed(
  () => products.filter((product) => product.status === 'suggested' && product.suggestion?.confidence === 'high').length,
)

const visible = computed(() =>
  groupProducts(
    products.filter((product) => TAB_OF[product.status] === tab.value && matchesSearch(product, search.value)),
    { suggestedFirst: isPending.value },
  ).map((item) => item.product),
)
// A linked row leaves the tab: the page past the end goes back to the last one with rows
watch(
  () => visible.value.length,
  (length) => {
    const last = Math.max(1, Math.ceil(length / PAIRING_PAGE_SIZE))
    if (page.value > last) page.value = last
  },
)
// A row that left the pending tab (saved, ignored, accepted) leaves the selection too
watch(pendingProducts, (pending) => {
  const keys = new Set(pending.map((product) => product.key))
  if (selected.value.some((key) => !keys.has(key))) selected.value = selected.value.filter((key) => keys.has(key))
})

const kindOf = (product: PairingProduct): ProductGroup => productGroup(product, isPending.value)
const pageRows = computed(() => visible.value.slice((page.value - 1) * PAIRING_PAGE_SIZE, page.value * PAIRING_PAGE_SIZE))
/** The group a row opens on this page: its own start, or the first row of the page. */
function groupOf(row: PairingProduct, index: number): ProductGroup | null {
  const previous = pageRows.value[index - 1]
  return !previous || kindOf(previous) !== kindOf(row) ? kindOf(row) : null
}
const rowsOfGroup = (group: ProductGroup) => visible.value.filter((product) => kindOf(product) === group)

const GROUPS = computed<Record<ProductGroup, { title: string; text: string; icon: LucideIcon; tone: IconTileTone; band: string }>>(() => ({
  suggested: {
    title: 'Com sugestão',
    text: 'Confira e aceite. As de confiança alta entram em "Aceitar todas".',
    icon: Sparkles,
    tone: 'success',
    band: 'bg-success-soft',
  },
  'no-value': {
    title: 'Sem valor de venda',
    text: 'Pode ser brinde ou item de combo. Confira antes de ligar.',
    icon: CircleAlert,
    tone: 'amber',
    band: 'bg-amber-soft',
  },
  'top-sellers': {
    title: isPending.value ? 'Sem sugestão · mais vendidos' : 'Mais vendidos',
    text: 'Ordenados pela receita, para a cobertura subir mais rápido.',
    icon: TrendingUp,
    tone: 'neutral',
    band: 'bg-surface-subtle',
  },
}))

const columns = computed<TableColumn[]>(() => [
  ...(isPending.value ? [{ key: 'select', label: 'Selecionar', hideLabel: true, width: 'w-12' }] : []),
  { key: 'product', label: 'Produto do caixa' },
  { key: 'sold', label: 'Vendido', align: 'end' },
  { key: 'target', label: isPending.value ? 'Ligar a' : tab.value === 'paired' ? 'Ligado a' : 'Situação' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
])

const WARNINGS = {
  RECIPE_INACTIVE: 'Ficha inativa',
  ITEM_INACTIVE: 'Insumo inativo',
  ITEM_NOT_RESALE: 'Deixou de ser de revenda',
}

/** The tag of a paired row: its kind and its destination (Sales 17, the resolved rows). */
function targetTag(product: PairingProduct): { kind: string; label: string; icon: LucideIcon } {
  const link = product.link
  if (link?.recipe) return { kind: 'Ficha', label: `${link.recipe.code} · ${link.recipe.name}`, icon: ChefHat }
  return { kind: 'Revenda', label: link?.item?.name ?? '', icon: Package }
}

function choose(product: PairingProduct, target: LinkTarget): void {
  editing.value = null
  emit('link', product, target)
}

// --- selection (Sales 17 D4) -----------------------------------------------------------------------

const isSelected = (key: string) => selected.value.includes(key)
function setSelected(keys: string[], on: boolean): void {
  const others = selected.value.filter((key) => !keys.includes(key))
  selected.value = on ? [...others, ...keys] : others
}
const allOn = (rows: PairingProduct[]) => rows.length > 0 && rows.every((row) => isSelected(row.key))
const pageSelected = computed(() => allOn(pageRows.value))
const chosen = computed(() => pendingProducts.value.filter((product) => isSelected(product.key)))
const selectionText = computed(() =>
  chosen.value.length === 1 ? '1 produto selecionado' : `${chosen.value.length} produtos selecionados`,
)
</script>

<template>
  <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <!-- The same bar as the other lists (UI 15 D3): the tabs are the filter, the batch actions the end -->
    <BaseFilterBar data-part="toolbar" class="border-b border-divider bg-surface-muted/40 p-5">
      <template #search>
        <BaseInput v-model="search" type="search" :leading-icon="Search" placeholder="Buscar produto..." aria-label="Buscar produto" />
      </template>
      <BaseSegmentedControl v-model="tab" :options="tabs" legend="Produtos por situação" />
      <template v-if="isPending && pendingProducts.length > 0" #end>
        <div class="flex flex-wrap gap-2">
          <BaseButton variant="secondary" :leading-icon="Ban" :disabled="ignoring || accepting" @click="emit('ignoreMany', pendingProducts, true)">
            Ignorar restantes ({{ pendingProducts.length }})
          </BaseButton>
          <BaseButton v-if="acceptable > 0" :leading-icon="Sparkles" :loading="accepting" :disabled="ignoring" @click="emit('acceptAll')">
            Aceitar todas as sugestões ({{ acceptable }})
          </BaseButton>
        </div>
      </template>
    </BaseFilterBar>
    <!-- With rows chosen, the selection bar shows under the filter bar (mockup, note 1) -->
    <div
      v-if="isPending && chosen.length > 0"
      data-part="selection-bar"
      class="flex flex-wrap items-center gap-3 border-b border-divider bg-text px-5 py-4 text-sm text-white"
      role="region"
      aria-label="Produtos selecionados"
    >
      <span aria-live="polite" class="font-semibold">{{ selectionText }}</span>
      <div class="ml-auto flex flex-wrap gap-2">
        <BaseButton variant="ghost" size="sm" class="text-white hover:bg-white/10" :disabled="ignoring" @click="selected = []">
          Limpar seleção
        </BaseButton>
        <BaseButton variant="secondary" size="sm" :leading-icon="Ban" :loading="ignoring" @click="emit('ignoreMany', chosen, false)">
          Ignorar selecionados
        </BaseButton>
      </div>
    </div>
    <div class="[&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="columns" :rows="pageRows" :row-key="(product: PairingProduct) => product.key" caption="Produtos do caixa" :group-of="groupOf">
        <template #header-select>
          <BaseCheckbox
            :model-value="pageSelected"
            :disabled="pageRows.length === 0"
            @update:model-value="setSelected(pageRows.map((row) => row.key), $event)"
          >
            <span class="sr-only">Selecionar todos os produtos da página</span>
          </BaseCheckbox>
        </template>
        <template #group="{ group }">
          <!-- A band of its own: borders, a solid icon and a dark title, apart from the hover of the rows (mockup, note 2) -->
          <div :class="['flex flex-wrap items-center gap-x-3 gap-y-1 border-y border-border px-5 py-1.5', GROUPS[group as ProductGroup].band]">
            <BaseIconTile :icon="GROUPS[group as ProductGroup].icon" :tone="GROUPS[group as ProductGroup].tone" look="solid" size="sm" />
            <span data-part="group-title" class="text-xs font-bold tracking-wider text-text uppercase">{{ GROUPS[group as ProductGroup].title }}</span>
            <span data-part="group-count" class="rounded-full border border-border bg-surface px-2 text-2xs font-semibold text-text-body tabular-nums">
              {{ rowsOfGroup(group as ProductGroup).length }}
            </span>
            <span class="text-xs text-text-body">{{ GROUPS[group as ProductGroup].text }}</span>
            <BaseCheckbox
              v-if="isPending"
              class="ml-auto"
              :model-value="allOn(rowsOfGroup(group as ProductGroup))"
              @update:model-value="setSelected(rowsOfGroup(group as ProductGroup).map((row) => row.key), $event)"
            >
              <span class="text-xs">Selecionar grupo</span>
            </BaseCheckbox>
          </div>
        </template>
        <template #cell-select="{ row }">
          <BaseCheckbox :model-value="isSelected(row.key)" :disabled="busyKeys.includes(row.key)" @update:model-value="setSelected([row.key], $event)">
            <span class="sr-only">Selecionar {{ row.name }}</span>
          </BaseCheckbox>
        </template>
        <template #cell-product="{ row }">
          <span class="flex max-w-56 flex-col gap-0.5">
            <span data-part="product-name" class="font-semibold text-text">{{ row.name }}</span>
            <span class="text-2xs text-text-muted">Código {{ row.code }}</span>
          </span>
        </template>
        <template #cell-sold="{ row }">
          <span data-part="sold" class="flex flex-col items-end gap-0.5 whitespace-nowrap">
            <span class="font-semibold text-text tabular-nums">{{ formatDecimal(row.quantity) }} un</span>
            <span v-if="row.no_value" class="text-2xs text-amber uppercase">sem valor</span>
            <span v-else class="text-2xs text-text-muted tabular-nums">{{ formatMoney(row.revenue) }}</span>
          </span>
        </template>
        <template #cell-target="{ row }">
          <div class="flex w-96 flex-col gap-2">
            <TargetPicker
              v-if="isPending || editing === row.key"
              :product="row"
              :disabled="busyKeys.includes(row.key)"
              :invalid="Boolean(rowErrors[row.key])"
              @choose="choose(row, $event)"
            />
            <!-- The suggestion sits under the field it would fill, with its "Aceitar" -->
            <SuggestionCell v-if="isPending" :product="row" :disabled="busyKeys.includes(row.key)" @accept="emit('accept', $event)" />
            <!-- The destination is a tag, never a control: the actions live in their own column (mockup, note 4) -->
            <div v-else class="flex flex-wrap items-center gap-2">
              <span
                v-if="tab === 'paired'"
                data-part="target"
                class="inline-flex max-w-full items-center gap-2 rounded-lg border border-border bg-surface-muted px-2.5 py-1.5"
              >
                <component :is="targetTag(row).icon" class="size-3.5 shrink-0 text-text-body" aria-hidden="true" />
                <span class="text-2xs font-semibold tracking-wider text-text-muted uppercase">{{ targetTag(row).kind }}</span> <span class="truncate text-sm font-medium text-text">{{ targetTag(row).label }}</span>
              </span>
              <span v-else data-part="target" class="inline-flex items-center gap-2 rounded-lg bg-surface-subtle px-2.5 py-1.5">
                <Ban class="size-3.5 shrink-0 text-text-body" aria-hidden="true" />
                <span class="text-sm font-medium text-text">Ignorado</span> <span class="text-2xs font-semibold tracking-wider text-text-muted uppercase">não baixa estoque</span>
              </span>
              <BaseTooltip v-if="row.link?.warning" text="A venda ainda baixa o estoque por esta ficha.">
                <BaseBadge tone="amber" size="sm" tabindex="0">{{ WARNINGS[row.link.warning] }}</BaseBadge>
              </BaseTooltip>
            </div>
            <p v-if="rowErrors[row.key]" data-part="row-error" role="alert" class="text-xs text-danger">{{ rowErrors[row.key] }}</p>
          </div>
        </template>
        <template #cell-actions="{ row }">
          <!-- Its own column at the right, as "Ações" in the stock tables (mockup, note 3) -->
          <div data-part="row-actions" class="flex justify-end gap-1">
            <BaseButton v-if="isPending" variant="secondary" size="sm" :leading-icon="Ban" :disabled="busyKeys.includes(row.key)" @click="emit('ignore', row)">
              Ignorar
            </BaseButton>
            <template v-else>
              <BaseButton v-if="editing === row.key" variant="ghost" size="sm" :leading-icon="X" @click="editing = null">Cancelar</BaseButton>
              <BaseButton
                v-else-if="tab === 'paired'"
                variant="ghost"
                size="sm"
                :leading-icon="ArrowLeftRight"
                :disabled="busyKeys.includes(row.key)"
                @click="editing = row.key"
              >
                Trocar
              </BaseButton>
              <BaseButton variant="ghost" size="sm" :leading-icon="Undo2" :disabled="busyKeys.includes(row.key)" @click="emit('unlink', row)">
                Desfazer
              </BaseButton>
            </template>
          </div>
        </template>
        <template #empty>
          <BaseEmptyState v-if="search" title="Nenhum produto encontrado." as="h3" />
          <BaseEmptyState v-else-if="isPending" title="Nenhum produto pendente." as="h3" />
          <BaseEmptyState v-else :title="tab === 'paired' ? 'Nenhum produto pareado.' : 'Nenhum produto ignorado.'" as="h3" />
        </template>
      </BaseTable>
    </div>
    <BasePagination v-if="visible.length > PAIRING_PAGE_SIZE" v-model:page="page" :page-size="PAIRING_PAGE_SIZE" :total="visible.length" class="border-t border-divider px-5 py-3" />
  </div>
</template>
