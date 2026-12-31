<script setup lang="ts">
import { Ban, CircleAlert, Info, Search, Sparkles, TrendingUp, Undo2, type LucideIcon } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'

import {
  BaseBadge,
  BaseButton,
  BaseCheckbox,
  BaseEmptyState,
  BaseFilterBar,
  BaseIconTile,
  BaseInput,
  BaseSelect,
  BaseTable,
  BaseTableFooter,
  BaseTooltip,
  type IconTileTone,
  type SelectOption,
  type TableColumn,
} from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { PAIRING_PAGE_SIZE } from '../constants'
import type { LinkTarget } from '../composables/usePairing'
import type { PairingProduct, PairingStatusFilter } from '../types'
import { focusWhenFree, groupProducts, matchesSearch, productGroup, sortSold, type ProductGroup } from '../utils'
import WholeText from './WholeText.vue'
import ProductActions from './ProductActions.vue'
import SuggestionCell from './SuggestionCell.vue'
import TargetPicker from './TargetPicker.vue'

const {
  products,
  unreadKeys = [],
  initialStatus,
  busyKeys = [],
  rowErrors = {},
  accepting = false,
  ignoring = false,
  undoing = false,
} = defineProps<{
  products: PairingProduct[]
  /** The rows whose value the file has and was not read: the answer of the links can't tell it from a
   *  blank one (Sales 36 §7). */
  unreadKeys?: string[]
  /** The situation shown first; without it, "A ligar" when there is any, else all (Sales 36 §8.1). */
  initialStatus?: PairingStatusFilter | null
  /** The rows being saved: each one stays disabled until its own request ends. */
  busyKeys?: string[]
  rowErrors?: Record<string, string>
  accepting?: boolean
  /** A batch of "Ignorar" is being saved (Sales 17). */
  ignoring?: boolean
  /** A batch of "Desfazer" is being saved (Sales 19). */
  undoing?: boolean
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
  /** "Desfazer selecionados" among the linked and the ignored (Sales 19). */
  undoMany: [products: PairingProduct[]]
}>()

// Cards on a phone; below 1280 px the actions come right after the product, so they never sit at the
// far end of a sideways scroll (Sales 36 §8.2)
const phone = useMediaQuery('(max-width: 639px)')
const wide = useMediaQuery('(min-width: 1280px)')

const STATE_OF: Record<PairingProduct['status'], PairingStatusFilter> = {
  pending: 'pending',
  suggested: 'pending',
  linked: 'linked',
  ignored: 'ignored',
}
const status = ref<PairingStatusFilter | null>(
  initialStatus !== undefined ? initialStatus : products.some((product) => STATE_OF[product.status] === 'pending') ? 'pending' : null,
)
const search = ref('')
const page = ref(1)
/** The row whose search is open under it ("Escolher" or "Trocar"), one at a time (Sales 19 D4). */
const picking = ref<string | null>(null)
/** The keys of the rows chosen (Sales 19 D6). */
const selected = ref<string[]>([])
watch([status, search], () => {
  page.value = 1
  picking.value = null
  selected.value = []
})

const count = (state: PairingStatusFilter) => products.filter((product) => STATE_OF[product.status] === state).length
const statusOptions = computed<SelectOption[]>(() => [
  { value: null, label: 'Todas as situações' },
  { value: 'pending', label: `A ligar (${count('pending')})` },
  { value: 'linked', label: `Ligados (${count('linked')})` },
  { value: 'ignored', label: `Ignorados (${count('ignored')})` },
])
const isPending = computed(() => status.value === 'pending')
const pendingProducts = computed(() => products.filter((product) => STATE_OF[product.status] === 'pending'))
const inFilter = computed(() => (status.value === null ? products : products.filter((product) => STATE_OF[product.status] === status.value)))
const offersBatches = computed(() => (status.value === null || isPending.value) && pendingProducts.value.length > 0)

/** Pending products with a high-confidence suggestion: what "Aceitar todas" applies (Sales 12 D5). */
const acceptable = computed(
  () => products.filter((product) => product.status === 'suggested' && product.suggestion?.confidence === 'high').length,
)

// The groups exist only among the pending ones; elsewhere the best sellers come first, as in the posting
const visible = computed(() => {
  const found = inFilter.value.filter((product) => matchesSearch(product, search.value))
  return isPending.value ? groupProducts(found, { suggestedFirst: true }).map((item) => item.product) : sortSold(found)
})
// A row that left the filter leaves the page past the end: back to the last one with rows
watch(
  () => visible.value.length,
  (length) => {
    const last = Math.max(1, Math.ceil(length / PAIRING_PAGE_SIZE))
    if (page.value > last) page.value = last
  },
)
// A row that left the filter (saved, ignored, undone) leaves the selection too
watch(inFilter, (rows) => {
  const keys = new Set(rows.map((product) => product.key))
  if (selected.value.some((key) => !keys.has(key))) selected.value = selected.value.filter((key) => keys.has(key))
})

const kindOf = (product: PairingProduct): ProductGroup => productGroup(product, true)
const pageRows = computed(() => visible.value.slice((page.value - 1) * PAIRING_PAGE_SIZE, page.value * PAIRING_PAGE_SIZE))
/** The group a row opens on this page: its own start, or the first row of the page. */
function groupOf(row: PairingProduct, index: number): ProductGroup | null {
  if (!isPending.value) return null
  const previous = pageRows.value[index - 1]
  return !previous || kindOf(previous) !== kindOf(row) ? kindOf(row) : null
}
const rowsOfGroup = (group: ProductGroup) => visible.value.filter((product) => kindOf(product) === group)

const GROUPS: Record<ProductGroup, { title: string; text: string; icon: LucideIcon; tone: IconTileTone; band: string }> = {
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
    title: 'Sem sugestão · mais vendidos',
    text: 'Ordenados pelo faturamento, para o mais importante vir primeiro.',
    icon: TrendingUp,
    tone: 'neutral',
    band: 'bg-surface-subtle',
  },
}

const COLUMNS: Record<'select' | 'product' | 'sold' | 'target' | 'actions', TableColumn> = {
  select: { key: 'select', label: 'Selecionar', hideLabel: true, width: 'w-12' },
  product: { key: 'product', label: 'Produto do caixa', sticky: true },
  sold: { key: 'sold', label: 'Vendido', align: 'end' },
  target: { key: 'target', label: 'Ligado a' },
  actions: { key: 'actions', label: 'Ações', align: 'end' },
}
const columns = computed<TableColumn[]>(() => {
  const { select, product, sold, target, actions } = COLUMNS
  return wide.value ? [select, product, sold, target, actions] : [select, product, actions, sold, target]
})

const SUGGESTION_HELP =
  'O sistema compara o nome do produto do caixa com o das fichas ativas e dos itens de revenda. Alta confiança: nome igual ou quase igual, entra em “Aceitar todas”. Revisar: nome parecido, confira antes. Sugere ignorar: preço de R$ 0,01 ou nome entre parênteses, típico de marcadores do caixa.'

const WARNINGS = {
  RECIPE_INACTIVE: 'Ficha inativa',
  ITEM_INACTIVE: 'Insumo inativo',
  ITEM_NOT_RESALE: 'Deixou de ser de revenda',
}

/** "Ficha · Pizza de Calabresa G · REC-014" or "Revenda · Chopp 350 ml" (Sales 36 §8.2). */
function targetText(product: PairingProduct): string {
  const link = product.link
  if (link?.recipe) return `Ficha · ${link.recipe.name} · ${link.recipe.code}`
  return `Revenda · ${link?.item?.name ?? ''}`
}

type Sold = { kind: 'money'; text: string } | { kind: 'tag'; text: string }
function revenueOf(product: PairingProduct): Sold {
  if (unreadKeys.includes(product.key)) return { kind: 'tag', text: 'Valor não lido' }
  if (product.no_value) return { kind: 'tag', text: 'Sem valor' }
  return { kind: 'money', text: formatMoney(product.revenue) }
}

// --- focus after an action (Sales 36 §10) ---------------------------------------------------------------
const root = useTemplateRef<HTMLElement>('root')
/** The row acted on and the one after it: when the first changes, the focus goes to the second. */
let followed: { key: string; status: PairingProduct['status']; next: string | undefined } | null = null

function follow(product: PairingProduct): void {
  const index = pageRows.value.findIndex((row) => row.key === product.key)
  followed = { key: product.key, status: product.status, next: pageRows.value[index + 1]?.key }
}

watch(
  () => products,
  async () => {
    if (!followed) return
    const { key, status: before, next } = followed
    const after = products.find((product) => product.key === key)
    if (after && after.status === before) return
    followed = null
    await nextTick()
    const rows = [...(root.value?.querySelectorAll<HTMLElement>('[data-key]') ?? [])]
    const target = rows.find((row) => row.dataset.key === next)?.querySelector<HTMLElement>('[data-action]')
    ;(target ?? statusFilter())?.focus()
  },
)

function accept(product: PairingProduct): void {
  follow(product)
  emit('accept', product)
}
function ignore(product: PairingProduct): void {
  follow(product)
  emit('ignore', product)
}
function unlink(product: PairingProduct): void {
  follow(product)
  emit('unlink', product)
}
function choose(product: PairingProduct, target: LinkTarget): void {
  picking.value = null
  follow(product)
  emit('link', product, target)
}
const pickButton = (key: string) =>
  [...(root.value?.querySelectorAll<HTMLElement>('[data-action="pick"]') ?? [])].find((node) => node.closest<HTMLElement>('[data-key]')?.dataset.key === key)
/** Opening it is to type: the focus goes to the search, and comes back when it is given up. */
async function pick(product: PairingProduct): Promise<void> {
  picking.value = picking.value === product.key ? null : product.key
  if (!picking.value) return
  await nextTick()
  root.value?.querySelector<HTMLElement>('[data-part="target-search"] input, [data-part="card-picker"] input')?.focus()
}
async function closePicker(): Promise<void> {
  const key = picking.value
  picking.value = null
  await nextTick()
  if (key) pickButton(key)?.focus()
}
/** After a batch the button used may be gone: the filter, with the new counts, takes the focus. */
const statusFilter = () => root.value?.querySelector<HTMLElement>('[data-part="status-filter"] button')
const focusFilter = () => focusWhenFree(statusFilter)
defineExpose({ focusFilter })
function showAll(): void {
  status.value = null
  focusFilter()
}

// --- selection (Sales 19 D6) -----------------------------------------------------------------------

const isSelected = (key: string) => selected.value.includes(key)
function setSelected(keys: string[], on: boolean): void {
  const others = selected.value.filter((key) => !keys.includes(key))
  selected.value = on ? [...others, ...keys] : others
}
const allOn = (rows: PairingProduct[]) => rows.length > 0 && rows.every((row) => isSelected(row.key))
const pageSelected = computed(() => allOn(pageRows.value))
const chosen = computed(() => inFilter.value.filter((product) => isSelected(product.key)))
const chosenPending = computed(() => chosen.value.filter((product) => STATE_OF[product.status] === 'pending'))
const chosenDone = computed(() => chosen.value.filter((product) => STATE_OF[product.status] !== 'pending'))
const selectionText = computed(() =>
  chosen.value.length === 1 ? '1 produto selecionado' : `${chosen.value.length} produtos selecionados`,
)
/** In "Todas" each button says how many of the selection it takes; elsewhere there is only one. */
const ignoreLabel = computed(() => (status.value === null ? `Ignorar ${chosenPending.value.length}` : 'Ignorar selecionados'))
const undoLabel = computed(() => (status.value === null ? `Desfazer ${chosenDone.value.length}` : 'Desfazer selecionados'))

const emptyText = computed(() => {
  if (search.value) return 'Nenhum produto encontrado.'
  if (status.value === 'linked') return 'Nenhum produto ligado.'
  if (status.value === 'ignored') return 'Nenhum produto ignorado.'
  return 'Nenhum produto a ligar.'
})
</script>

<template>
  <div ref="root" class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <BaseFilterBar data-part="toolbar" class="border-b border-divider bg-surface-muted/40 p-5">
      <template #search>
        <BaseInput v-model="search" type="search" :leading-icon="Search" placeholder="Buscar produto..." aria-label="Buscar produto" />
      </template>
      <div data-part="status-filter" class="md:w-56">
        <BaseSelect
          :model-value="status"
          :options="statusOptions"
          label="Situação"
          :highlighted="status !== null"
          @update:model-value="status = $event as PairingStatusFilter | null"
        />
      </div>
      <template v-if="offersBatches" #end>
        <div class="flex flex-wrap gap-2">
          <BaseButton variant="secondary" :leading-icon="Ban" :disabled="ignoring || accepting" @click="emit('ignoreMany', pendingProducts, true)">
            Ignorar restantes ({{ pendingProducts.length }})
          </BaseButton>
          <BaseButton v-if="acceptable > 0" :leading-icon="Sparkles" :loading="accepting" :disabled="ignoring" @click="emit('acceptAll')">
            <span>Aceitar todas<span class="sr-only">{{ ' as sugestões' }}</span> ({{ acceptable }})</span>
          </BaseButton>
        </div>
      </template>
    </BaseFilterBar>
    <!-- With rows chosen, a neutral band under the filter bar, the batch action in primary (mockup v2) -->
    <div
      v-if="chosen.length > 0"
      data-part="selection-bar"
      class="flex flex-wrap items-center gap-3 border-b border-border bg-surface-subtle px-5 py-3 text-sm text-text"
      role="region"
      aria-label="Produtos selecionados"
    >
      <span aria-live="polite" class="font-semibold">{{ selectionText }}</span>
      <div class="ml-auto flex flex-wrap gap-2">
        <BaseButton variant="ghost" size="sm" :disabled="ignoring || undoing" @click="selected = []">Limpar seleção</BaseButton>
        <BaseButton v-if="chosenPending.length > 0" size="sm" :leading-icon="Ban" :loading="ignoring" @click="emit('ignoreMany', chosenPending, false)">
          {{ ignoreLabel }}
        </BaseButton>
        <BaseButton v-if="chosenDone.length > 0" size="sm" :leading-icon="Undo2" :loading="undoing" @click="emit('undoMany', chosenDone)">
          {{ undoLabel }}
        </BaseButton>
      </div>
    </div>
    <div v-if="phone && pageRows.length > 0" data-part="select-page" class="border-b border-divider px-4 py-3">
      <BaseCheckbox :model-value="pageSelected" @update:model-value="setSelected(pageRows.map((row) => row.key), $event)">
        <span class="text-sm text-text">Selecionar todos os produtos da página</span>
      </BaseCheckbox>
    </div>
    <div class="[&>div]:rounded-none [&>div]:border-0">
      <BaseTable
        :columns="columns"
        :rows="pageRows"
        :row-key="(product: PairingProduct) => product.key"
        caption="Produtos do caixa"
        :group-of="groupOf"
        :row-expanded="(product: PairingProduct) => picking === product.key"
        :stacked="phone"
      >
        <template #header-select>
          <BaseCheckbox
            :model-value="pageSelected"
            :disabled="pageRows.length === 0"
            @update:model-value="setSelected(pageRows.map((row) => row.key), $event)"
          >
            <span class="sr-only">Selecionar todos os produtos da página</span>
          </BaseCheckbox>
        </template>
        <template #header-target="{ column }">
          <span class="inline-flex items-center gap-1.5">
            {{ column.label }}
            <!-- How the suggestion is made (Sales 19, point 2) -->
            <BaseTooltip v-if="offersBatches" :text="SUGGESTION_HELP">
              <button
                type="button"
                data-part="suggestion-help"
                aria-label="Como a sugestão é feita"
                class="inline-flex size-5 items-center justify-center rounded-full text-text-muted outline-none hover:text-text focus-visible:ring-4 focus-visible:ring-focus-ring"
              >
                <Info class="size-3.5" aria-hidden="true" />
              </button>
            </BaseTooltip>
          </span>
        </template>
        <template #group="{ group }">
          <!-- A band of its own: borders, a solid icon and a dark title, apart from the hover of the rows -->
          <div :class="['flex flex-wrap items-center gap-x-3 gap-y-1 border-y border-border px-5 py-1.5', GROUPS[group as ProductGroup].band]">
            <BaseIconTile :icon="GROUPS[group as ProductGroup].icon" :tone="GROUPS[group as ProductGroup].tone" look="solid" size="sm" />
            <span data-part="group-title" class="text-xs font-bold tracking-wider text-text uppercase">{{ GROUPS[group as ProductGroup].title }}</span>
            <span data-part="group-count" class="rounded-full border border-border bg-surface px-2 text-2xs font-semibold text-text-body tabular-nums">
              {{ rowsOfGroup(group as ProductGroup).length }}
            </span>
            <span class="text-xs text-text-body max-xl:order-last">{{ GROUPS[group as ProductGroup].text }}</span>
            <BaseCheckbox
              class="xl:ml-auto"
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
          <span class="flex max-w-52 min-w-32 flex-col gap-0.5">
            <span data-part="product-name" class="font-semibold break-words text-text">{{ row.name }}</span>
            <span class="text-2xs text-text-muted">Código {{ row.code }}</span>
          </span>
        </template>
        <template #cell-sold="{ row }">
          <div class="flex flex-col items-end gap-0.5 whitespace-nowrap">
            <span data-part="quantity" class="font-semibold text-text tabular-nums">{{ formatDecimal(row.quantity) }} un</span>
            <span data-part="revenue">
              <BaseBadge v-if="revenueOf(row).kind === 'tag'" tone="amber" shape="pill" size="sm">{{ revenueOf(row).text }}</BaseBadge>
              <span v-else class="text-xs font-medium text-text-body tabular-nums">{{ revenueOf(row).text }}</span>
            </span>
          </div>
        </template>
        <template #cell-target="{ row }">
          <div class="flex max-w-72 min-w-32 flex-col gap-1 xl:min-w-40">
            <SuggestionCell v-if="STATE_OF[row.status] === 'pending'" :product="row" />
            <!-- The destination is a tag, never a control: the actions live in their own column -->
            <div v-else class="flex flex-wrap items-center gap-2">
              <span
                v-if="row.status === 'linked'"
                data-part="target"
                class="inline-flex max-w-full rounded-lg border border-border bg-surface-muted px-2.5 py-1.5 text-sm font-medium text-text"
              >
                <WholeText :text="targetText(row)" />
              </span>
              <span v-else data-part="target" class="inline-flex items-center gap-2 rounded-lg bg-surface-subtle px-2.5 py-1.5">
                <Ban class="size-3.5 shrink-0 text-text-body" aria-hidden="true" />
                <span class="text-sm font-medium text-text">Ignorado</span>
              </span>
              <!-- The sales only compare (Sales 21): no tooltip about the stock -->
              <BaseBadge v-if="row.link?.warning" tone="amber" size="sm">{{ WARNINGS[row.link.warning] }}</BaseBadge>
            </div>
            <p v-if="rowErrors[row.key]" data-part="row-error" role="alert" class="text-xs text-danger">{{ rowErrors[row.key] }}</p>
          </div>
        </template>
        <template #cell-actions="{ row }">
          <ProductActions
            :product="row"
            :layout="wide ? 'row' : 'compact'"
            :busy="busyKeys.includes(row.key)"
            :picking="picking === row.key"
            @accept="accept(row)"
            @pick="pick(row)"
            @ignore="ignore(row)"
            @unlink="unlink(row)"
          />
        </template>
        <template #expanded="{ row }">
          <!-- "Escolher" opens the search under its row (UI 16), so the table stays short -->
          <div data-part="target-search" class="flex max-w-xl flex-col gap-2 pl-12">
            <p class="text-xs font-semibold text-text-body">Ligar {{ row.name }} a uma ficha ou item de revenda</p>
            <TargetPicker :product="row" :disabled="busyKeys.includes(row.key)" :invalid="Boolean(rowErrors[row.key])" @choose="choose(row, $event)" />
            <div class="flex justify-end">
              <BaseButton variant="ghost" size="sm" @click="closePicker">Cancelar</BaseButton>
            </div>
          </div>
        </template>

        <template #card="{ row }">
          <div class="flex items-start gap-1">
            <BaseCheckbox
              class="-mt-2.5"
              :model-value="isSelected(row.key)"
              :disabled="busyKeys.includes(row.key)"
              @update:model-value="setSelected([row.key], $event)"
            >
              <span class="sr-only">Selecionar {{ row.name }}</span>
            </BaseCheckbox>
            <div class="min-w-0 flex-1">
              <p data-part="product-name" class="font-semibold break-words text-text">{{ row.name }}</p>
              <p class="text-2xs text-text-muted">Código {{ row.code }}</p>
            </div>
          </div>
          <dl class="mt-3 grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1.5 text-sm">
            <dt class="text-text-muted">Vendido</dt>
            <dd data-part="quantity" class="text-right font-semibold text-text tabular-nums">{{ formatDecimal(row.quantity) }} un</dd>
            <dt class="text-text-muted">Faturamento</dt>
            <dd data-part="revenue" class="text-right">
              <BaseBadge v-if="revenueOf(row).kind === 'tag'" tone="amber" shape="pill" size="sm">{{ revenueOf(row).text }}</BaseBadge>
              <span v-else class="text-text tabular-nums">{{ revenueOf(row).text }}</span>
            </dd>
          </dl>
          <div class="mt-3 flex flex-col gap-1">
            <p class="text-2xs font-semibold tracking-wider text-text-muted uppercase">Ligado a</p>
            <SuggestionCell v-if="STATE_OF[row.status] === 'pending'" :product="row" />
            <div v-else class="flex flex-wrap items-center gap-2">
              <span data-part="target" class="text-sm font-medium break-words text-text"><WholeText :text="row.status === 'linked' ? targetText(row) : 'Ignorado'" /></span>
              <BaseBadge v-if="row.link?.warning" tone="amber" size="sm">{{ WARNINGS[row.link.warning] }}</BaseBadge>
            </div>
            <p v-if="rowErrors[row.key]" data-part="row-error" role="alert" class="text-xs text-danger">{{ rowErrors[row.key] }}</p>
          </div>
          <ProductActions
            class="mt-3"
            layout="card"
            :product="row"
            :busy="busyKeys.includes(row.key)"
            :picking="picking === row.key"
            @accept="accept(row)"
            @pick="pick(row)"
            @ignore="ignore(row)"
            @unlink="unlink(row)"
          />
          <!-- The table bands and groups don't exist in cards: the search opens inside the card -->
          <div v-if="picking === row.key" data-part="card-picker" class="mt-3 flex flex-col gap-2 border-t border-divider pt-3">
            <p class="text-xs font-semibold text-text-body">Ligar {{ row.name }} a uma ficha ou item de revenda</p>
            <TargetPicker :product="row" :disabled="busyKeys.includes(row.key)" :invalid="Boolean(rowErrors[row.key])" @choose="choose(row, $event)" />
            <BaseButton variant="ghost" size="sm" class="min-h-11 self-end" @click="closePicker">Cancelar</BaseButton>
          </div>
        </template>

        <template #empty>
          <BaseEmptyState :title="emptyText" as="h3">
            <template v-if="!search && status === 'pending'" #actions>
              <BaseButton variant="secondary" size="sm" @click="showAll">Ver todos</BaseButton>
            </template>
          </BaseEmptyState>
        </template>
      </BaseTable>
    </div>
    <BaseTableFooter
      v-model:page="page"
      :page-size="PAIRING_PAGE_SIZE"
      :count="pageRows.length"
      :total="visible.length"
      :noun="(n: number) => (n === 1 ? 'produto' : 'produtos')"
      label="Paginação dos produtos"
    />
  </div>
</template>
