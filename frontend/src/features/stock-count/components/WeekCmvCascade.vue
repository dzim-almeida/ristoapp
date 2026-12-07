<script setup lang="ts">
// "CMV do ciclo" (G01i-1; Stock-Count 32 §10.7; the file keeps its old name): the closed cycle as the
// equation saldo inicial + compras − saldo final = CMV fechado, the bar of the stock value and the
// composition of the CMV in three sections (Consumo, Perdas e ajustes, Abatimentos), bars in CSS (D5).
// Red raises the CMV and green lowers it. A count that closes no cycle shows only why, without a value.
import { Check, ChartColumn, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseBadge } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import type { Cycle } from '../schemas/cmv.schema'
import type { CycleStatus } from '../schemas/report.schema'
import { dayTime, sumMoney } from '../utils'

const { cycle, status, rawItems } = defineProps<{
  cycle: Cycle | null
  status: CycleStatus
  /** The raw items of the report, for "{n} insumos" under "Bruto contado". */
  rawItems: number
}>()

/** §10.7: the three counts that close no cycle. */
const STATUS_TEXT: Record<Exclude<CycleStatus, 'closed'>, string> = {
  not_a_closing: 'Contagem parcial: não fecha ciclo. O CMV só fecha com uma contagem completa.',
  first_closing: 'Primeiro fechamento: o CMV começa no próximo.',
  incomplete: 'Ciclo incompleto: faltam insumos sem medição.',
}

interface Line {
  key: string
  label: string
  caption: string
  /** The value as the API sends it. */
  value: string
  /** 1 raises the CMV, −1 lowers it. */
  sign: 1 | -1
}
interface Section {
  key: string
  title: string
  sign: 1 | -1
  lines: Line[]
}

const negate = (value: string) => (value.startsWith('-') ? value.slice(1) : compareDecimal(value, '0') === 0 ? value : `-${value}`)
/** What the line adds to the CMV: with the sign of the line, in R$. */
const effective = (line: Pick<Line, 'value' | 'sign'>) => (line.sign === -1 ? negate(line.value) : line.value)
const isMinus = (value: string, sign: 1 | -1) => compareDecimal(value, '0') < 0 || (compareDecimal(value, '0') === 0 && sign === -1)
const magnitude = (value: string) => (value.startsWith('-') ? value.slice(1) : value)
const signedText = (value: string, sign: 1 | -1) => `${isMinus(value, sign) ? '−' : '+'} ${formatMoney(magnitude(value))}`

const sections = computed<Section[]>(() => {
  if (!cycle) return []
  const parts = cycle.parts
  const losses: Line[] = [
    { key: 'losses', label: 'Descartes e perdas', caption: 'descartes e perdas do ciclo', value: parts.losses, sign: 1 },
    { key: 'adjustments', label: 'Ajustes', caption: 'ajustes manuais', value: parts.adjustments, sign: 1 },
  ]
  if (compareDecimal(parts.others, '0') !== 0) losses.push({ key: 'others', label: 'Outros', caption: 'outras saídas e entradas', value: parts.others, sign: 1 })
  return [
    {
      key: 'consume',
      title: 'Consumo',
      sign: 1,
      lines: [
        { key: 'raw_counted', label: 'Bruto contado', caption: `${rawItems} ${rawItems === 1 ? 'insumo' : 'insumos'}`, value: parts.raw_counted, sign: 1 },
        { key: 'semi_out', label: 'Semi que saiu', caption: 'lido e sem leitura', value: parts.semi_out, sign: 1 },
      ],
    },
    { key: 'losses', title: 'Perdas e ajustes', sign: 1, lines: losses },
    {
      key: 'offsets',
      title: 'Abatimentos',
      sign: -1,
      lines: [
        { key: 'semi_produced', label: 'Semi produzido', caption: 'produção do ciclo', value: parts.semi_produced, sign: -1 },
        { key: 'surpluses', label: 'Sobras', caption: 'sobras da contagem', value: parts.surpluses, sign: -1 },
      ],
    },
  ]
})
const subtotal = (section: Section) => sumMoney(section.lines.map(effective))

const largest = computed(() => Math.max(...sections.value.flatMap((section) => section.lines.map((line) => Math.abs(Number(line.value)))), cycle ? Math.abs(Number(cycle.total)) : 0, 0.01))
const width = (value: string) => `${Math.max((Math.abs(Number(value)) / largest.value) * 100, Math.abs(Number(value)) > 0 ? 1 : 0.5)}%`

/** The bar: the stock value of the cycle (saldo inicial + compras) split in what was spent and what stayed. */
const available = computed(() => (cycle ? sumMoney([cycle.opening_value, cycle.entries_value]) : '0'))
const showBar = computed(() => cycle !== null && compareDecimal(available.value, '0') > 0)
const spentShare = computed(() => (showBar.value ? Math.min(Math.max((Number(cycle!.total) / Number(available.value)) * 100, 0), 100) : 0))
const share = (value: number) => `${formatDecimal(value.toFixed(1), { minPlaces: 1, maxPlaces: 1 })}%`

const period = computed(() => (cycle ? `De ${dayTime(cycle.start.cut_at)} a ${dayTime(cycle.end.cut_at)}, entre duas contagens completas.` : ''))
const closed = computed(() => status === 'closed' && cycle !== null)

const EQUATION = computed(() =>
  cycle
    ? [
        { key: 'opening', label: 'Saldo inicial', value: cycle.opening_value, operator: '+' },
        { key: 'entries', label: 'Compras', value: cycle.entries_value, operator: '−' },
        { key: 'closing', label: 'Saldo final', value: cycle.closing_value, operator: '=' },
        { key: 'total', label: 'CMV fechado', value: cycle.total, operator: '' },
      ]
    : [],
)
</script>

<template>
  <section data-part="week-cmv" aria-labelledby="week-cmv-title" class="flex flex-col overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
    <header class="flex items-start justify-between gap-3 px-5 py-4.5">
      <div class="flex flex-col gap-0.5">
        <h2 id="week-cmv-title" class="font-semibold text-text">CMV do ciclo</h2>
        <p v-if="closed" data-part="cycle-period" class="text-xs text-text-muted">{{ period }}</p>
      </div>
      <BaseBadge v-if="closed" data-part="cycle-seal" tone="success" shape="pill" :icon="Check">CMV fechado</BaseBadge>
    </header>

    <div v-if="!closed" class="border-t border-divider p-5">
      <BaseAlert v-if="status === 'closed'" data-part="cycle-status" tone="neutral" :icon="ChartColumn">O ciclo desta contagem não está disponível.</BaseAlert>
      <BaseAlert v-else data-part="cycle-status" tone="warning" :icon="TriangleAlert">{{ STATUS_TEXT[status] }}</BaseAlert>
    </div>

    <template v-else-if="cycle">
      <div class="flex flex-col gap-3.5 border-t border-divider px-5 pt-4 pb-5">
        <p class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Saldo e gastos do ciclo</p>
        <div data-part="cycle-equation" class="flex flex-col items-stretch gap-2 md:flex-row md:items-center">
          <template v-for="block in EQUATION" :key="block.key">
            <div
              class="flex min-w-0 flex-1 flex-col gap-0.5 rounded-xl border px-4 py-3.5"
              :class="block.key === 'total' ? 'border-danger-border bg-danger-soft' : 'border-border bg-surface-subtle'"
            >
              <span class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ block.label }}</span>
              <span data-part="eq-value" class="text-xl font-bold tabular-nums" :class="block.key === 'total' ? 'text-primary-active' : 'text-text'">{{ formatMoney(block.value) }}</span>
            </div>
            <span v-if="block.operator" class="self-center text-xl font-bold text-text-muted" aria-hidden="true">{{ block.operator }}</span>
          </template>
        </div>

        <div v-if="showBar" class="flex flex-col gap-1.5">
          <div class="flex items-center gap-2 text-xs">
            <span class="flex-1 font-semibold text-text">Valor de estoque</span>
            <span data-part="stock-total" class="text-text-muted">{{ formatMoney(available) }} = saldo inicial + compras</span>
          </div>
          <div class="flex h-11.5 overflow-hidden rounded-lg bg-border">
            <div data-part="bar-spent" class="flex flex-col justify-center bg-primary px-3 text-white" :style="{ width: `${spentShare}%` }">
              <span class="text-xs font-semibold">Gasto no ciclo (CMV)</span>
              <span class="text-2xs font-medium">{{ formatMoney(cycle.total) }} · {{ share(spentShare) }}</span>
            </div>
            <div data-part="bar-stock" class="flex flex-col justify-center px-3 text-text" :style="{ width: `${100 - spentShare}%` }">
              <span class="text-xs font-semibold">Em estoque (saldo final)</span>
              <span class="text-2xs font-medium">{{ formatMoney(cycle.closing_value) }} · {{ share(100 - spentShare) }}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="flex flex-col gap-3 border-t border-divider px-5 pt-4 pb-2">
        <h3 class="pb-1.5 text-sm font-semibold text-text">Composição do CMV</h3>
        <section
          v-for="section in sections"
          :key="section.key"
          data-part="cascade-section"
          :aria-label="section.title"
          class="overflow-hidden rounded-xl border border-border bg-surface"
        >
          <header class="flex items-center gap-2 bg-surface-subtle px-4 py-2.5">
            <span class="size-2 rounded-full" :class="section.sign === 1 ? 'bg-primary' : 'bg-success'" aria-hidden="true" />
            <span class="text-[13px] font-semibold text-text">{{ section.title }}</span>
            <span data-part="section-subtotal" class="text-xs font-semibold tabular-nums" :class="isMinus(subtotal(section), section.sign) ? 'text-success-text' : 'text-danger-text'">
              {{ signedText(subtotal(section), section.sign) }}
            </span>
          </header>
          <ol class="flex flex-col gap-1 px-4 py-2.5">
            <li v-for="line in section.lines" :key="line.key" data-part="cascade-line" :data-line="line.key" class="grid grid-cols-[9rem_1fr_7rem] items-center gap-4 sm:grid-cols-[12.5rem_1fr_7rem]">
              <span class="flex flex-col">
                <span class="text-sm font-semibold text-text">{{ line.label }}</span>
                <span class="text-2xs text-text-muted">{{ line.caption }}</span>
              </span>
              <span class="flex h-7 items-center" aria-hidden="true">
                <span class="block h-4.5 rounded-sm" :class="isMinus(effective(line), line.sign) ? 'bg-success' : 'bg-primary'" :style="{ width: width(line.value) }" />
              </span>
              <span
                data-part="cascade-value"
                class="text-end text-xs font-medium tabular-nums"
                :class="isMinus(effective(line), line.sign) ? 'text-success-text' : 'text-danger-text'"
              >
                {{ signedText(effective(line), line.sign) }}
              </span>
            </li>
          </ol>
        </section>
        <div data-part="cascade-total" class="grid grid-cols-[9rem_1fr_7rem] items-center gap-4 rounded-xl border border-danger-border bg-danger-soft px-4 py-3 sm:grid-cols-[12.5rem_1fr_7rem]">
          <span class="flex flex-col">
            <span class="text-sm font-bold text-text">CMV fechado</span>
            <span class="text-2xs text-text-muted">soma do ciclo</span>
          </span>
          <span class="flex h-7 items-center" aria-hidden="true">
            <span class="block h-6 rounded-sm bg-primary-active" :style="{ width: width(cycle.total) }" />
          </span>
          <span data-part="week-total" class="text-end text-[13px] font-semibold text-danger-text tabular-nums">{{ formatMoney(cycle.total) }}</span>
        </div>
      </div>

      <footer class="flex flex-wrap items-center gap-x-5 gap-y-2 border-t border-divider px-5 py-3.5 text-xs text-text-body">
        <span class="flex items-center gap-2"><span class="size-3 rounded-xs bg-primary" aria-hidden="true" />Aumenta o CMV (gasto)</span>
        <span class="flex items-center gap-2"><span class="size-3 rounded-xs bg-success" aria-hidden="true" />Reduz o CMV (ganho)</span>
        <span v-if="cycle.partial_counts > 0" data-part="cycle-partial-note" class="min-w-0 flex-1 text-end text-text-muted">
          Valores pelo custo médio. Uma contagem parcial no meio do ciclo pode mudar o custo médio e, com ele, o valor do CMV.
        </span>
      </footer>
    </template>
  </section>
</template>
