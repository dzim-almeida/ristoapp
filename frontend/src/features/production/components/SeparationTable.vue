<script setup lang="ts">
import { CircleCheck } from '@lucide/vue'

import { BaseAvatar, BaseBadge, BaseButton, BaseSkeleton } from '@/shared/components'
import { addDecimal, compareDecimal } from '@/shared/utils/decimal'

import type { SeparationEntry, SeparationGroup } from '../types'
import { expiryText, formatDateTime, formatQuantity } from '../utils'
import { LOT_STATUS_PRESENTATION } from './lot-presentation'
import LotStatusBadge from './LotStatusBadge.vue'

const {
  groups,
  loading = false,
  busy = false,
  now = new Date(),
} = defineProps<{
  groups: SeparationGroup[]
  loading?: boolean
  busy?: boolean
  /** Clock of "Separado há" and of the expiry (tests pass a fixed one). */
  now?: Date
}>()

const emit = defineEmits<{
  return: [group: SeparationGroup, entry: SeparationEntry]
  registerLoss: [group: SeparationGroup, entry: SeparationEntry]
}>()

const HEADERS = ['Lote / Porção', 'Quantidade', 'Validade / Conservação', 'Situação', 'Separado há', 'Responsável', 'Ações']
// One width per column, shared by the header and by the table of each item
const WIDTHS = ['w-[21%]', 'w-[11%]', 'w-[22%]', 'w-[16%]', 'w-[10%]', 'w-[11%]', 'w-[9%]']
const headerClass = (index: number) => [
  'px-5 py-3 text-2xs font-semibold tracking-wider whitespace-nowrap text-text-muted uppercase',
  index === 1 || index === HEADERS.length - 1 ? 'text-right' : 'text-left',
]

/** "35 min", "1 h 10 min", "2 h", "3 dias". */
function separatedFor(iso: string): string {
  const minutes = Math.max(0, Math.floor((now.getTime() - new Date(iso).getTime()) / 60_000))
  if (minutes < 60) return `${minutes} min`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return minutes % 60 ? `${hours} h ${minutes % 60} min` : `${hours} h`
  const days = Math.floor(hours / 24)
  return days === 1 ? '1 dia' : `${days} dias`
}

const covered = (group: SeparationGroup) => compareDecimal(group.missing, '0') <= 0
const quantity = (group: SeparationGroup, value: string) => formatQuantity(value, group.item.unit)
const lotsNoun = (count: number) => (count === 1 ? '1 lote' : `${count} lotes`)
/** What is separated of the item in expired lots: it is not in "Separado válido". */
const expiredOf = (group: SeparationGroup) =>
  group.entries.filter((entry) => entry.status === 'expired').reduce((sum, entry) => addDecimal(sum, entry.quantity, 3), '0')
</script>

<template>
  <div class="@container overflow-x-auto" :aria-busy="loading || busy || undefined">
    <!-- One card per item (production review R13, image 8): the region of each item and of its
         lots is the card. A table of its own inside each card, with the widths of the header -->
    <div class="min-w-[62rem]">
      <table class="w-full table-fixed border-collapse text-sm" aria-hidden="true">
        <colgroup>
          <col v-for="(width, index) in WIDTHS" :key="index" :class="width" />
        </colgroup>
        <thead>
          <tr class="bg-surface-muted">
            <th v-for="(header, index) in HEADERS" :key="header" :class="headerClass(index)">{{ header }}</th>
          </tr>
        </thead>
      </table>

      <div v-if="loading && groups.length === 0" class="flex flex-col gap-3 p-4">
        <div v-for="index in 3" :key="index" class="flex h-16 items-center gap-6 rounded-xl border border-border px-5">
          <BaseSkeleton v-for="cell in 4" :key="cell" width="w-24" />
        </div>
      </div>
      <div v-else-if="groups.length === 0" class="px-6 py-10"><slot name="empty" /></div>

      <div v-else class="flex flex-col gap-4 p-4" :class="busy && 'opacity-60'">
        <section
          v-for="group in groups"
          :key="group.item.id"
          data-part="separation-group"
          :aria-label="group.item.name"
          class="overflow-hidden rounded-xl border border-border bg-surface"
        >
          <header class="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b border-border bg-surface-muted/60 px-5 py-3">
            <p class="flex min-w-0 flex-wrap items-center gap-2.5">
              <span class="text-base font-bold text-text">{{ group.item.name }}</span>
              <BaseBadge size="sm">{{ group.item.category_name }}</BaseBadge>
              <span data-part="lots-count" class="text-xs text-text-muted">{{ lotsNoun(group.entries.length) }}</span>
            </p>
            <!-- The coverage of the pending orders (V2) -->
            <p data-part="coverage" class="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-text-body">
              <template v-if="group.requested_by.length > 0">
                <span>
                  Separado <strong class="text-text">{{ quantity(group, group.separated_valid) }}</strong> · Pedido pelas OPs pendentes
                  <strong class="text-text">{{ quantity(group, group.requested) }}</strong>
                </span>
                <span class="font-mono font-bold text-primary">{{ group.requested_by.join(' ') }}</span>
              </template>
              <span v-else>
                Separado válido <strong class="text-text">{{ quantity(group, group.separated_valid) }}</strong>
              </span>
              <BaseBadge v-if="compareDecimal(expiredOf(group), '0') > 0" data-part="expired-total" tone="danger" shape="pill" size="sm">
                {{ quantity(group, expiredOf(group)) }} vencidos
              </BaseBadge>
              <template v-if="group.requested_by.length > 0">
                <BaseBadge v-if="covered(group)" tone="success" :icon="CircleCheck" shape="pill" size="sm">Coberto</BaseBadge>
                <BaseBadge v-else tone="amber" shape="pill" size="sm">Faltam {{ quantity(group, group.missing) }}</BaseBadge>
              </template>
              <span v-else class="border-l border-border pl-3 text-text-muted">Sem OP pendente</span>
            </p>
          </header>

          <table class="w-full table-fixed border-collapse text-sm">
            <caption class="sr-only">Separado de {{ group.item.name }}</caption>
            <colgroup>
              <col v-for="(width, index) in WIDTHS" :key="index" :class="width" />
            </colgroup>
            <!-- The column names are drawn once, above the cards: here for screen readers -->
            <thead class="sr-only">
              <tr>
                <th v-for="header in HEADERS" :key="header" scope="col">{{ header }}</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="entry in group.entries"
                :key="entry.lot?.id ?? 'unlotted'"
                data-part="separation-entry"
                :class="[
                  'h-16 border-divider not-first:border-t',
                  entry.status === 'expired' ? 'bg-danger-soft/50' : 'bg-surface hover:bg-surface-muted',
                ]"
              >
                <td class="px-5 py-3">
                  <template v-if="entry.lot">
                    <p class="font-mono text-xs font-bold text-primary">{{ entry.lot.code }}</p>
                    <p class="text-xs text-text-body">{{ entry.portions_label ?? 'Lote inteiro' }}</p>
                  </template>
                  <template v-else>
                    <p class="text-sm font-semibold text-text">Sem lote</p>
                    <p class="text-xs text-text-muted">sem etiqueta do sistema</p>
                  </template>
                </td>
                <td class="px-5 py-3 text-right font-bold whitespace-nowrap text-text tabular-nums">{{ quantity(group, entry.quantity) }}</td>
                <td class="px-5 py-3">
                  <template v-if="entry.lot">
                    <p class="whitespace-nowrap" :class="entry.status === 'expired' ? 'font-semibold text-danger' : 'text-text'">
                      {{ formatDateTime(entry.lot.expires_at) }}
                    </p>
                    <p v-if="entry.status" class="text-xs" :class="LOT_STATUS_PRESENTATION[entry.status].text">
                      {{ expiryText({ status: entry.status, expires_at: entry.lot.expires_at }, now) }}
                    </p>
                  </template>
                  <template v-else>
                    <p class="text-text-muted">Validade desconhecida</p>
                    <p class="text-xs text-text-muted">o lote gerado leva a marca "Origem sem lote"</p>
                  </template>
                </td>
                <td class="px-5 py-3">
                  <!-- "Use primeiro" on the line of the status while it fits (review R13) -->
                  <div class="flex flex-wrap items-center gap-1.5">
                    <LotStatusBadge v-if="entry.status" :status="entry.status" />
                    <BaseBadge v-else shape="pill">Sem lote</BaseBadge>
                    <BaseBadge v-if="entry.use_first" data-part="use-first" tone="violet" shape="pill" size="sm">Use primeiro</BaseBadge>
                  </div>
                </td>
                <td class="px-5 py-3 whitespace-nowrap text-text-body">{{ separatedFor(entry.separated_at) }}</td>
                <td class="px-5 py-3">
                  <span class="flex items-center gap-2">
                    <BaseAvatar :name="entry.created_by_name" size="sm" />
                    <span class="truncate text-text-body" :title="entry.created_by_name">{{ entry.created_by_name }}</span>
                  </span>
                </td>
                <td class="px-5 py-3 text-right">
                  <!-- An expired separated does not go back: its loss is registered (decision 64) -->
                  <BaseButton
                    v-if="entry.status === 'expired'"
                    variant="secondary"
                    size="sm"
                    class="whitespace-nowrap border-danger-border! text-danger-text! hover:bg-danger-soft!"
                    @click="emit('registerLoss', group, entry)"
                  >
                    Registrar perda
                  </BaseButton>
                  <BaseButton v-else variant="secondary" size="sm" @click="emit('return', group, entry)">Devolver</BaseButton>
                </td>
              </tr>
            </tbody>
          </table>
        </section>
      </div>
    </div>
  </div>
</template>
