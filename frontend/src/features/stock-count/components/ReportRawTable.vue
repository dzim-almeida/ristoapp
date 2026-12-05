<script setup lang="ts">
// "Bruto e revenda" (G01; Stock-Count 21 §9.3): what left each raw item and what explains it, with the
// band of the unexplained. Class, band and order filter on the client.
import { CircleAlert, Search, SearchX } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseEmptyState, BaseInput, BaseSelect, BaseTable, BaseTooltip, type SelectOption, type TableColumn } from '@/shared/components'
import { compareDecimal, formatMoney } from '@/shared/utils/decimal'

import type { ReportBand, ReportItem } from '../schemas/report.schema'
import { REPORT_USE_LABELS, quantityText } from '../utils'
import ReportBandBadge from './ReportBandBadge.vue'
import ReportItemMenu from './ReportItemMenu.vue'

const { items } = defineProps<{ items: ReportItem[] }>()

const search = ref('')
const use = ref<string | null>(null)
const band = ref<string | null>(null)
const order = ref<string | null>('value')

const USE_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as classes' },
  { value: 'direct', label: REPORT_USE_LABELS.direct },
  { value: 'sub_recipe_only', label: REPORT_USE_LABELS.sub_recipe_only },
]
const BAND_OPTIONS: SelectOption[] = [
  { value: null, label: 'Todas as faixas' },
  { value: 'green', label: 'Até 5%' },
  { value: 'amber', label: 'Até 15%' },
  { value: 'red', label: 'Acima de 15%' },
]
const ORDER_OPTIONS: SelectOption[] = [
  { value: 'value', label: 'Maior valor primeiro' },
  { value: 'name', label: 'Nome' },
]

const absolute = (value: string | null) => (value === null ? 0 : Math.abs(Number(value)))
const rows = computed(() => {
  const text = search.value.trim().toLocaleLowerCase('pt-BR')
  const kept = items.filter(
    (item) =>
      (!text || item.item.name.toLocaleLowerCase('pt-BR').includes(text)) &&
      (use.value === null || item.use === use.value) &&
      (band.value === null || item.band === (band.value as ReportBand)),
  )
  return order.value === 'name'
    ? [...kept].sort((a, b) => a.item.name.localeCompare(b.item.name, 'pt-BR'))
    : [...kept].sort((a, b) => absolute(b.unexplained_value) - absolute(a.unexplained_value) || a.item.name.localeCompare(b.item.name, 'pt-BR'))
})
const filtered = computed(() => search.value.trim() !== '' || use.value !== null || band.value !== null)

const columns: TableColumn[] = [
  { key: 'item', label: 'Insumo', sticky: true },
  { key: 'real', label: 'Saiu', align: 'end' },
  { key: 'estimated', label: 'Estimado OPs', align: 'end' },
  { key: 'expected', label: 'Esperado vendas', align: 'end' },
  { key: 'losses', label: 'Perda decl.', align: 'end' },
  { key: 'unexplained', label: 'Não explicado', align: 'end' },
  { key: 'actions', label: 'Ações', hideLabel: true, width: 'w-12' },
]

const lossesAbove = (item: ReportItem) => compareDecimal(item.losses, item.real) > 0
const value = (amount: string, item: ReportItem) => (item.cost_missing ? 'sem custo' : formatMoney(amount))
</script>

<template>
  <section data-part="report-raw" aria-labelledby="report-raw-title" class="flex flex-col overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <header class="flex flex-col gap-4 p-5">
      <div class="flex flex-col gap-0.5">
        <h2 id="report-raw-title" class="font-semibold text-text">Bruto e revenda</h2>
        <p class="text-xs text-text-muted">
          Não explicado = saiu − estimado das OPs − esperado das vendas − perda declarada. É uma pista para conferir, não uma acusação.
        </p>
      </div>
      <div class="flex flex-col gap-3 md:flex-row">
        <BaseInput v-model="search" type="search" :leading-icon="Search" placeholder="Buscar insumo..." aria-label="Buscar insumo" class="md:flex-1" />
        <BaseSelect v-model="use" data-part="filter-use" :options="USE_OPTIONS" label="Classe" :highlighted="use !== null" />
        <BaseSelect v-model="band" data-part="filter-band" :options="BAND_OPTIONS" label="Faixa" :highlighted="band !== null" />
        <BaseSelect v-model="order" data-part="filter-order" :options="ORDER_OPTIONS" label="Ordem" />
      </div>
    </header>

    <BaseTable :columns="columns" :rows="rows" :row-key="(row) => row.item.id" caption="Consumo do bruto e da revenda">
      <template #cell-item="{ row }">
        <span class="flex flex-col">
          <span data-part="item-name" class="font-semibold text-text">{{ row.item.name }}</span>
          <span v-if="lossesAbove(row)" data-part="losses-above" class="text-xs text-amber">Perda declarada maior que a saída</span>
          <span v-else data-part="item-use" class="text-xs text-text-muted">{{ row.use ? REPORT_USE_LABELS[row.use] : '—' }}</span>
          <BaseTooltip v-if="row.window_start === null" text="Primeira medição deste insumo: o consumo parte do saldo inicial.">
            <span data-part="first-measure" class="inline-flex w-fit items-center gap-1 text-2xs text-text-muted">
              <CircleAlert class="size-3" aria-hidden="true" /> primeira medição
            </span>
          </BaseTooltip>
        </span>
      </template>
      <template #cell-real="{ row }">
        <span class="flex flex-col items-end">
          <span data-part="real" class="font-medium text-text tabular-nums">{{ quantityText(row.real, row.unit) }}</span>
          <span data-part="real-value" class="text-2xs text-text-muted tabular-nums">{{ value(row.real_value, row) }}</span>
        </span>
      </template>
      <template #cell-estimated="{ row }">
        <span data-part="estimated" class="tabular-nums">{{ quantityText(row.estimated, compareDecimal(row.estimated, '0') === 0 ? null : row.unit) }}</span>
      </template>
      <template #cell-expected="{ row }">
        <span v-if="row.expected === null" data-part="expected" class="text-xs text-text-muted">sem vendas para comparar</span>
        <span v-else data-part="expected" class="tabular-nums">{{ quantityText(row.expected, row.unit) }}</span>
      </template>
      <template #cell-losses="{ row }">
        <span data-part="losses" class="tabular-nums">{{ quantityText(row.losses, compareDecimal(row.losses, '0') === 0 ? null : row.unit) }}</span>
      </template>
      <template #cell-unexplained="{ row }">
        <span v-if="!row.judged || row.unexplained === null" data-part="unexplained" class="text-text-muted">—</span>
        <span v-else class="flex flex-col items-end gap-0.5">
          <span data-part="unexplained" class="font-semibold text-text tabular-nums">{{ quantityText(row.unexplained, row.unit) }}</span>
          <span data-part="unexplained-value" class="text-2xs text-text-muted tabular-nums">{{ value(row.unexplained_value ?? '0', row) }}</span>
          <ReportBandBadge v-if="row.band" :band="row.band" :percent="row.unexplained_percent" />
        </span>
      </template>
      <template #cell-actions="{ row }">
        <ReportItemMenu :name="row.item.name" />
      </template>
      <template #empty>
        <BaseEmptyState
          :title="filtered ? 'Nenhum insumo encontrado' : 'Nenhum insumo bruto nesta contagem'"
          :description="filtered ? 'Tente outra busca ou outros filtros.' : 'Os semi-preparados aparecem no bloco de baixo.'"
          :icon="SearchX"
          as="h3"
        />
      </template>
    </BaseTable>

    <footer data-part="band-legend" class="flex flex-wrap items-center gap-2 border-t border-divider px-5 py-3 text-xs text-text-muted">
      <ReportBandBadge band="green" />
      <ReportBandBadge band="amber" />
      <ReportBandBadge band="red" />
      <span>do que saiu</span>
    </footer>
  </section>
</template>
