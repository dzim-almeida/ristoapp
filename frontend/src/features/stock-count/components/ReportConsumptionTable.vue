<script setup lang="ts">
// "Consumo por insumo" (G01i-1; Stock-Count 32 §10.7) of a closed cycle: what left each item, its value
// (quantity × average cost) and its share of the CMV of the cycle, with the line that ties the items to the
// cascade. Without a cycle it is "Consumo dos itens contados" (G02n): the same rows, with no share and no
// bridge, because a partial count closes no CMV. Search, type and order filter on the client. No column of
// sales (decision 147).
import { Search, SearchX } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseEmptyState, BaseInput, BaseSelect, BaseTable, type SelectOption, type TableColumn } from '@/shared/components'
import { compareDecimal, formatMoney } from '@/shared/utils/decimal'

import { usePhone } from '../composables/useScreen'
import type { Cycle } from '../schemas/cmv.schema'
import type { ReportItem } from '../schemas/report.schema'
import { cmvShare, percentText, quantityText, REPORT_USE_LABELS, sumMoney } from '../utils'

const { items, cycle } = defineProps<{
  items: ReportItem[]
  /** The closed cycle of the report: the CMV the shares are of, and the parts of the bridge. Null: a partial count. */
  cycle: Cycle | null
}>()

const closed = computed(() => cycle !== null)
const title = computed(() => (closed.value ? 'Consumo por insumo' : 'Consumo dos itens contados'))
const subtitle = computed(() =>
  closed.value
    ? 'Quanto cada insumo pesa no CMV fechado do ciclo. Valor = quantidade que saiu × custo médio.'
    : 'Quanto saiu de cada item contado desde a medição anterior. Valor = quantidade que saiu × custo médio. Não é o CMV do ciclo.',
)

const search = ref('')
const kind = ref<string | null>(null)
const order = ref<string | null>('value')

const KIND_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todos tipos' },
  { value: 'raw', label: 'Comprados' },
  { value: 'semi_prepared', label: 'Produzido' },
]
const ORDER_OPTIONS: SelectOption[] = [
  { value: 'value', label: 'Maior valor primeiro' },
  { value: 'name', label: 'Nome' },
]

const byName = (a: ReportItem, b: ReportItem) => a.item.name.localeCompare(b.item.name, 'pt-BR')
const rows = computed(() => {
  const text = search.value.trim().toLocaleLowerCase('pt-BR')
  const kept = items.filter((item) => (!text || item.item.name.toLocaleLowerCase('pt-BR').includes(text)) && (kind.value === null || item.kind === kind.value))
  return order.value === 'name' ? [...kept].sort(byName) : [...kept].sort((a, b) => Number(b.real_value) - Number(a.real_value) || byName(a, b))
})
const filtered = computed(() => search.value.trim() !== '' || kind.value !== null)

const columns = computed<TableColumn[]>(() => [
  { key: 'item', label: 'Insumo', sticky: true },
  { key: 'real', label: 'Saída', align: 'end' },
  { key: 'value', label: 'Valor', align: 'end' },
  ...(closed.value ? [{ key: 'share', label: '% do CMV', width: 'w-56' }] : []),
])

// One card per item on a phone: the "% do CMV" column was cut off and the value broke into two lines
// (responsive review 2026-12-14)
const phone = usePhone()

const share = (item: ReportItem) => (cycle === null || item.cost_missing ? 0 : cmvShare(item.real_value, cycle.total))

/** "Soma dos insumos R$ 837,30 − semi produzido R$ 76,80 + ... = CMV fechado R$ 775,70": what is zero stays out, but the three terms of the frame. */
const bridge = computed(() => {
  if (cycle === null) return ''
  const parts = cycle.parts
  const terms: { label: string; value: string; sign: 1 | -1; always: boolean }[] = [
    { label: 'semi produzido', value: parts.semi_produced, sign: -1, always: true },
    { label: 'descartes e perdas', value: parts.losses, sign: 1, always: true },
    { label: 'ajustes', value: parts.adjustments, sign: 1, always: true },
    { label: 'sobras', value: parts.surpluses, sign: -1, always: false },
    { label: 'outros', value: parts.others, sign: 1, always: false },
  ]
  const text = terms
    .filter((term) => term.always || compareDecimal(term.value, '0') !== 0)
    .map((term) => {
      const minus = (term.sign === -1) !== term.value.startsWith('-')
      return `${minus ? '−' : '+'} ${term.label} ${formatMoney(term.value.startsWith('-') ? term.value.slice(1) : term.value)}`
    })
    .join(' ')
  return `Soma dos insumos ${formatMoney(sumMoney([parts.raw_counted, parts.semi_out]))} ${text} = CMV fechado ${formatMoney(cycle.total)}`
})
</script>

<template>
  <section data-part="report-consumption" aria-labelledby="report-consumption-title" class="flex flex-col overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <header class="flex flex-col gap-4 p-5">
      <div class="flex flex-col gap-0.5">
        <h2 id="report-consumption-title" class="font-semibold text-text">{{ title }}</h2>
        <p class="text-xs text-text-muted">{{ subtitle }}</p>
      </div>
      <div class="flex flex-col gap-3 md:flex-row">
        <BaseInput v-model="search" type="search" :leading-icon="Search" placeholder="Buscar insumo…" aria-label="Buscar insumo" class="md:flex-1" />
        <BaseSelect v-model="kind" data-part="filter-kind" :options="KIND_OPTIONS" label="Tipo" :highlighted="kind !== null" />
        <BaseSelect v-model="order" data-part="filter-order" :options="ORDER_OPTIONS" label="Ordem" />
      </div>
    </header>

    <BaseTable :columns="columns" :rows="rows" :row-key="(row) => row.item.id" caption="Consumo de cada insumo no ciclo" :stacked="phone">
      <template #card="{ row }">
        <div data-part="consumption-card" class="flex flex-col gap-2">
          <div class="flex items-start justify-between gap-3">
            <span class="flex min-w-0 flex-col">
              <span class="flex flex-wrap items-center gap-2">
                <span data-part="item-name" class="font-semibold break-words text-text">{{ row.item.name }}</span>
                <span v-if="row.kind === 'semi_prepared'" data-part="semi-tag" class="rounded-full border border-border bg-surface-subtle px-2 py-0.5 text-2xs font-semibold text-text-body">Semi</span>
              </span>
              <span class="text-xs text-text-muted">{{ row.use ? REPORT_USE_LABELS[row.use] : '—' }}</span>
            </span>
            <span data-part="value" class="shrink-0 font-semibold text-text tabular-nums">{{ row.cost_missing ? 'sem custo' : formatMoney(row.real_value) }}</span>
          </div>
          <div class="flex items-center gap-3 text-sm">
            <span class="shrink-0 text-text-muted">Saída <span data-part="real" class="font-medium text-text tabular-nums">{{ quantityText(row.real, row.unit) }}</span></span>
            <template v-if="closed">
              <span class="h-2 min-w-0 flex-1 overflow-hidden rounded-sm bg-surface-muted" aria-hidden="true">
                <span class="block h-full rounded-sm bg-primary" :style="{ width: `${share(row)}%` }" />
              </span>
              <span data-part="share" class="shrink-0 text-[13px] font-medium text-text tabular-nums">{{ percentText(String(Math.round(share(row) * 10) / 10)) }}</span>
            </template>
          </div>
        </div>
      </template>
      <template #cell-item="{ row }">
        <span class="flex flex-col">
          <span class="flex flex-wrap items-center gap-2">
            <span data-part="item-name" class="font-semibold text-text">{{ row.item.name }}</span>
            <span v-if="row.kind === 'semi_prepared'" data-part="semi-tag" class="rounded-full border border-border bg-surface-subtle px-2 py-0.5 text-2xs font-semibold text-text-body">Semi</span>
          </span>
          <span class="text-xs text-text-muted">{{ row.use ? REPORT_USE_LABELS[row.use] : '—' }}</span>
        </span>
      </template>
      <template #cell-real="{ row }">
        <span data-part="real" class="font-medium text-text tabular-nums">{{ quantityText(row.real, row.unit) }}</span>
      </template>
      <template #cell-value="{ row }">
        <span data-part="value" class="font-semibold text-text tabular-nums">{{ row.cost_missing ? 'sem custo' : formatMoney(row.real_value) }}</span>
      </template>
      <template #cell-share="{ row }">
        <span class="flex items-center gap-2.5">
          <span class="h-2 w-35 shrink-0 overflow-hidden rounded-sm bg-surface-muted" aria-hidden="true">
            <span class="block h-full rounded-sm bg-primary" :style="{ width: `${share(row)}%` }" />
          </span>
          <span data-part="share" class="text-[13px] font-medium text-text tabular-nums">{{ percentText(String(Math.round(share(row) * 10) / 10)) }}</span>
        </span>
      </template>
      <template #empty>
        <BaseEmptyState
          :title="filtered ? 'Nenhum insumo encontrado' : 'Nenhum insumo nesta contagem'"
          :description="filtered ? 'Tente outra busca ou outro tipo.' : 'O consumo aparece quando a contagem tem insumos.'"
          :icon="SearchX"
          as="h3"
        />
      </template>
    </BaseTable>

    <p v-if="closed" data-part="bridge" class="border-t border-divider bg-surface-subtle px-5 py-3.5 text-xs text-text-body">{{ bridge }}</p>
    <p v-else data-part="partial-footer" class="border-t border-divider bg-surface-subtle px-5 py-3.5 text-xs text-text-muted">
      Itens que não foram contados nesta contagem não aparecem aqui.
    </p>
  </section>
</template>
