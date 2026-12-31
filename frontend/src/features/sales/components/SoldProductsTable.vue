<script setup lang="ts">
import { Search } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, ref, watch } from 'vue'

import { BaseEmptyState, BaseFilterBar, BaseInput, BaseSelect, BaseTable, BaseTableFooter, type TableColumn } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { DESTINATION_OPTIONS, SEARCH_MAX, SOLD_PAGE_SIZE } from '../constants'
import type { PostingDetail, PostingProduct } from '../types'
import { averagePrice, formatQuantity, matchesSold, shortShare, soldDestination, sortSold, sumRevenues } from '../utils'
import WholeText from './WholeText.vue'

/** The products of a stored posting: a record, nothing to link or undo here (Sales 42 D3). */
const { products, items, manual } = defineProps<{
  products: PostingProduct[]
  /** The expected items: the names of the resale ones. */
  items: PostingDetail['items']
  /** A manual entry has no value per product. */
  manual: boolean
}>()

const phone = useMediaQuery('(max-width: 639px)')
const columns = computed<TableColumn[]>(() => [
  { key: 'product', label: 'Produto' },
  { key: 'quantity', label: 'Quantidade', align: 'end' },
  ...(manual
    ? []
    : [
        { key: 'price', label: 'Preço médio', align: 'end' as const },
        { key: 'revenue', label: 'Faturamento', align: 'end' as const },
      ]),
  { key: 'destination', label: 'Ligado a' },
])

const search = ref('')
const destination = ref<PostingProduct['target_kind'] | null>(null)
const page = ref(1)

const itemNames = computed(() => new Map(items.map((item) => [item.item_id, item.name])))
const sorted = computed(() => sortSold(products))
const visible = computed(() =>
  sorted.value.filter(
    (product) => matchesSold(product, search.value) && (destination.value === null || product.target_kind === destination.value),
  ),
)
// Over every product, not the filtered ones: the column adds up to the revenue card
const total = computed(() => sumRevenues(products))
watch([search, destination, () => products], () => (page.value = 1))
const pageRows = computed(() => visible.value.slice((page.value - 1) * SOLD_PAGE_SIZE, page.value * SOLD_PAGE_SIZE))

const price = (product: PostingProduct) =>
  product.revenue === null ? '—' : `${formatMoney(averagePrice(product.revenue, product.quantity))} / un`
</script>

<template>
  <section aria-label="Produtos do lançamento" class="overflow-hidden rounded-2xl border border-border bg-surface shadow-field">
    <BaseFilterBar class="border-b border-divider bg-surface-muted/40 p-5">
      <template #search>
        <BaseInput
          v-model="search"
          type="search"
          :leading-icon="Search"
          :maxlength="SEARCH_MAX"
          placeholder="Buscar produto..."
          aria-label="Buscar produto"
          clearable
          clear-label="Limpar busca"
        />
      </template>
      <BaseSelect
        :model-value="destination"
        :options="DESTINATION_OPTIONS"
        label="Filtrar por destino"
        :highlighted="destination !== null"
        class="md:w-52"
        @update:model-value="destination = $event as PostingProduct['target_kind'] | null"
      />
    </BaseFilterBar>
    <div class="[&>div]:rounded-none [&>div]:border-0">
      <BaseTable :columns="columns" :rows="pageRows" :row-key="(row: PostingProduct) => String(row.position)" caption="Produtos vendidos" :stacked="phone">
        <template #cell-product="{ row }">
          <div class="flex min-w-32 flex-col gap-0.5">
            <span data-part="name" class="font-semibold break-words text-text">{{ row.name }}</span>
            <span v-if="row.code" data-part="code" class="text-2xs text-text-muted">Código {{ row.code }}</span>
          </div>
        </template>
        <template #cell-quantity="{ row }">
          <span data-part="quantity" class="font-semibold whitespace-nowrap text-text tabular-nums">{{ formatQuantity(row.quantity, 'un') }}</span>
        </template>
        <template #cell-price="{ row }">
          <span data-part="price" class="whitespace-nowrap text-text-body tabular-nums">{{ price(row) }}</span>
        </template>
        <template #cell-revenue="{ row }">
          <div class="flex flex-col items-end gap-0.5 whitespace-nowrap">
            <span data-part="revenue" class="font-semibold text-text tabular-nums">{{ formatMoney(row.revenue) }}</span>
            <span v-if="row.revenue !== null" data-part="share" class="text-2xs text-text-muted">{{ shortShare(row.revenue, total) }}</span>
          </div>
        </template>
        <template #cell-destination="{ row }">
          <span data-part="destination" class="text-text-body"><WholeText :text="soldDestination(row, itemNames)" /></span>
        </template>

        <template #card="{ row }">
          <p data-part="name" class="font-semibold break-words text-text">{{ row.name }}</p>
          <p v-if="row.code" data-part="code" class="text-2xs text-text-muted">Código {{ row.code }}</p>
          <dl class="mt-3 grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1.5 text-sm">
            <dt class="text-text-muted">Quantidade</dt>
            <dd data-part="quantity" class="text-right font-semibold text-text">{{ formatQuantity(row.quantity, 'un') }}</dd>
            <template v-if="!manual">
              <dt class="text-text-muted">Preço médio</dt>
              <dd data-part="price" class="text-right text-text-body">{{ price(row) }}</dd>
              <dt class="text-text-muted">Faturamento</dt>
              <dd class="flex flex-col items-end gap-0.5">
                <span data-part="revenue" class="font-semibold text-text tabular-nums">{{ formatMoney(row.revenue) }}</span>
                <span v-if="row.revenue !== null" data-part="share" class="text-2xs text-text-muted">{{ shortShare(row.revenue, total) }}</span>
              </dd>
            </template>
            <dt class="text-text-muted">Ligado a</dt>
            <dd data-part="destination" class="text-right break-words text-text-body"><WholeText :text="soldDestination(row, itemNames)" /></dd>
          </dl>
        </template>

        <template #empty>
          <BaseEmptyState title="Nenhum produto encontrado." as="h3" />
        </template>
      </BaseTable>
    </div>
    <BaseTableFooter
      v-model:page="page"
      :page-size="SOLD_PAGE_SIZE"
      :count="pageRows.length"
      :total="visible.length"
      :noun="(n: number) => (n === 1 ? 'produto' : 'produtos')"
    />
  </section>
</template>
