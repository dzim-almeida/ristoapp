<script setup lang="ts">
import { CircleAlert, Search, Sparkles, TrendingUp } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import {
  BaseBadge,
  BaseButton,
  BaseEmptyState,
  BaseFilterBar,
  BaseInput,
  BasePagination,
  BaseSegmentedControl,
  BaseTable,
  BaseTooltip,
  type TableColumn,
} from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { PAIRING_PAGE_SIZE } from '../constants'
import type { LinkTarget } from '../composables/usePairing'
import type { PairingProduct, PairingTab } from '../types'
import { groupProducts, matchesSearch, type ProductGroup } from '../utils'
import SuggestionCell from './SuggestionCell.vue'
import TargetPicker from './TargetPicker.vue'

const {
  products,
  busyKeys = [],
  rowErrors = {},
  accepting = false,
} = defineProps<{
  products: PairingProduct[]
  /** The rows being saved: each one stays disabled until its own request ends. */
  busyKeys?: string[]
  rowErrors?: Record<string, string>
  accepting?: boolean
}>()

// The page saves (usePairing): the table only says what the admin chose
const emit = defineEmits<{
  link: [product: PairingProduct, target: LinkTarget]
  unlink: [product: PairingProduct]
  accept: [product: PairingProduct]
  acceptAll: []
}>()

/** The tab; a story or a page may open another one. */
const tab = defineModel<PairingTab>('tab', { default: 'pending' })
const search = ref('')
const page = ref(1)
/** A paired row reopened by "Trocar". */
const editing = ref<string | null>(null)
watch([tab, search], () => {
  page.value = 1
  editing.value = null
})

const TAB_OF: Record<PairingProduct['status'], PairingTab> = { pending: 'pending', suggested: 'pending', linked: 'paired', ignored: 'ignored' }
const count = (wanted: PairingTab) => products.filter((product) => TAB_OF[product.status] === wanted).length
const tabs = computed(() => [
  { value: 'pending', label: `Pendentes (${count('pending')})` },
  { value: 'paired', label: `Pareados (${count('paired')})` },
  { value: 'ignored', label: `Ignorados (${count('ignored')})` },
])

/** Pending products with a high-confidence suggestion: what "Aceitar todas" applies (D5). */
const acceptable = computed(
  () => products.filter((product) => product.status === 'suggested' && product.suggestion?.confidence === 'high').length,
)

const visible = computed(() =>
  groupProducts(products.filter((product) => TAB_OF[product.status] === tab.value && matchesSearch(product, search.value))),
)
// A linked row leaves the tab: the page past the end goes back to the last one with rows
watch(
  () => visible.value.length,
  (length) => {
    const last = Math.max(1, Math.ceil(length / PAIRING_PAGE_SIZE))
    if (page.value > last) page.value = last
  },
)
const kindOf = (product: PairingProduct): ProductGroup => (product.no_value ? 'no-value' : 'top-sellers')
const pageRows = computed(() => visible.value.slice((page.value - 1) * PAIRING_PAGE_SIZE, page.value * PAIRING_PAGE_SIZE).map((item) => item.product))
/** The group a row opens on this page: its own start, or the first row of the page. */
function groupOf(row: PairingProduct, index: number): ProductGroup | null {
  const previous = pageRows.value[index - 1]
  return !previous || kindOf(previous) !== kindOf(row) ? kindOf(row) : null
}

const GROUPS: Record<ProductGroup, { title: string; text: string }> = {
  'no-value': { title: 'Sem valor de venda', text: 'Pode ser brinde ou item de combo. Confira antes de ligar.' },
  'top-sellers': { title: 'Mais vendidos', text: 'Ordenados pela receita, para a cobertura subir mais rápido.' },
}

const columns = computed<TableColumn[]>(() => [
  { key: 'product', label: 'Produto do caixa' },
  { key: 'sold', label: 'Vendido', align: 'end' },
  { key: 'target', label: 'Ligar a' },
  ...(tab.value === 'pending' ? [{ key: 'suggestion', label: 'Sugestão' }] : []),
])

const WARNINGS = {
  RECIPE_INACTIVE: 'Ficha inativa',
  ITEM_INACTIVE: 'Insumo inativo',
  ITEM_NOT_RESALE: 'Deixou de ser de revenda',
}

function targetLabel(product: PairingProduct): string {
  const link = product.link
  if (!link || link.target_kind === 'ignore') return 'Ignorar'
  if (link.recipe) return `${link.recipe.code} · ${link.recipe.name}`
  return `Insumo: ${link.item?.name ?? ''}`
}

function choose(product: PairingProduct, target: LinkTarget): void {
  editing.value = null
  emit('link', product, target)
}
</script>

<template>
  <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <!-- The same bar as the other lists (UI 15 D3): the tabs are the filter, "Aceitar todas" the end -->
    <BaseFilterBar data-part="toolbar" class="border-b border-divider bg-surface-muted/40 p-5">
      <template #search>
        <BaseInput v-model="search" type="search" :leading-icon="Search" placeholder="Buscar produto..." aria-label="Buscar produto" />
      </template>
      <BaseSegmentedControl v-model="tab" :options="tabs" legend="Produtos por situação" />
      <template v-if="acceptable > 0" #end>
        <BaseButton :leading-icon="Sparkles" :loading="accepting" @click="emit('acceptAll')">
          Aceitar todas as sugestões ({{ acceptable }})
        </BaseButton>
      </template>
    </BaseFilterBar>
    <div class="[&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="columns" :rows="pageRows" :row-key="(product: PairingProduct) => product.key" caption="Produtos do caixa" :group-of="groupOf">
        <template #group="{ group }">
          <div
            :class="[
              'flex flex-wrap items-center gap-x-2.5 gap-y-1 px-4 py-2.5',
              group === 'no-value' ? 'bg-amber-soft text-amber' : 'bg-surface-muted text-text-muted',
            ]"
          >
            <component :is="group === 'no-value' ? CircleAlert : TrendingUp" class="size-3.5 shrink-0" aria-hidden="true" />
            <span class="text-2xs font-semibold tracking-wider uppercase">{{ GROUPS[group as ProductGroup].title }}</span>
            <span class="text-xs">{{ GROUPS[group as ProductGroup].text }}</span>
          </div>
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
          <div class="flex w-68 flex-col gap-1">
            <TargetPicker
              v-if="tab === 'pending' || editing === row.key"
              :product="row"
              :disabled="busyKeys.includes(row.key)"
              :invalid="Boolean(rowErrors[row.key])"
              @choose="choose(row, $event)"
            />
            <div v-else class="flex flex-wrap items-center gap-2">
              <span data-part="target" class="text-sm font-medium text-text-body">{{ targetLabel(row) }}</span>
              <BaseTooltip v-if="row.link?.warning" text="A venda ainda baixa o estoque por esta ficha.">
                <BaseBadge tone="amber" size="sm" tabindex="0">{{ WARNINGS[row.link.warning] }}</BaseBadge>
              </BaseTooltip>
              <BaseButton v-if="tab === 'paired'" variant="ghost" size="sm" :disabled="busyKeys.includes(row.key)" @click="editing = row.key">Trocar</BaseButton>
              <BaseButton variant="ghost" size="sm" :disabled="busyKeys.includes(row.key)" @click="emit('unlink', row)">Desfazer</BaseButton>
            </div>
            <p v-if="rowErrors[row.key]" data-part="row-error" role="alert" class="text-xs text-danger">{{ rowErrors[row.key] }}</p>
          </div>
        </template>
        <template #cell-suggestion="{ row }">
          <SuggestionCell :product="row" :disabled="busyKeys.includes(row.key)" class="w-80" @accept="emit('accept', $event)" />
        </template>
        <template #empty>
          <BaseEmptyState v-if="search" title="Nenhum produto encontrado." as="h3" />
          <BaseEmptyState v-else-if="tab === 'pending'" title="Nenhum produto pendente." as="h3" />
          <BaseEmptyState v-else :title="tab === 'paired' ? 'Nenhum produto pareado.' : 'Nenhum produto ignorado.'" as="h3" />
        </template>
      </BaseTable>
    </div>
    <BasePagination v-if="visible.length > PAIRING_PAGE_SIZE" v-model:page="page" :page-size="PAIRING_PAGE_SIZE" :total="visible.length" class="border-t border-divider px-5 py-3" />
  </div>
</template>
