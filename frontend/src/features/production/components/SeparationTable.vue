<script setup lang="ts">
import { CircleCheck } from '@lucide/vue'

import { BaseAvatar, BaseBadge, BaseButton, BaseSkeleton } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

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
</script>

<template>
  <div class="@container overflow-x-auto">
    <!-- Grouped by item (V2): BaseTable has no group rows, so the same markup and measures by hand -->
    <table class="w-full border-collapse text-sm" :aria-busy="loading || busy || undefined">
      <caption class="sr-only">Separação por insumo</caption>
      <thead>
        <tr class="bg-surface-muted">
          <th
            v-for="(header, index) in HEADERS"
            :key="header"
            scope="col"
            :class="[
              'px-6 py-3 text-2xs font-semibold tracking-wider whitespace-nowrap text-text-muted uppercase',
              index === HEADERS.length - 1 ? 'text-right' : 'text-left',
            ]"
          >
            <span v-if="index === HEADERS.length - 1" class="sr-only">{{ header }}</span>
            <template v-else>{{ header }}</template>
          </th>
        </tr>
      </thead>
      <tbody v-if="loading && groups.length === 0">
        <tr v-for="index in 3" :key="index" class="h-16 border-t border-divider">
          <td v-for="header in HEADERS" :key="header" class="px-6"><BaseSkeleton width="w-20" /></td>
        </tr>
      </tbody>
      <tbody v-else-if="groups.length === 0">
        <tr class="border-t border-divider">
          <td :colspan="HEADERS.length" class="px-6 py-10"><slot name="empty" /></td>
        </tr>
      </tbody>
      <tbody v-for="group in groups" v-else :key="group.item.id" data-part="separation-group" :class="busy && 'opacity-60'">
        <tr class="border-t border-divider bg-surface-muted/60">
          <th scope="rowgroup" :colspan="HEADERS.length" class="px-6 py-3 text-left font-normal">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <p class="flex items-center gap-2">
                <span class="font-semibold text-text">{{ group.item.name }}</span>
                <span class="text-xs text-text-muted">{{ group.item.category_name }}</span>
              </p>
              <!-- The coverage of the pending orders (V2) -->
              <p data-part="coverage" class="flex flex-wrap items-center gap-2 text-xs text-text-body">
                <template v-if="group.requested_by.length > 0">
                  <span>
                    Separado <strong class="text-text">{{ quantity(group, group.separated_valid) }}</strong> · Pedido pelas OPs pendentes
                    <strong class="text-text">{{ quantity(group, group.requested) }}</strong>
                  </span>
                  <span class="font-mono font-bold text-primary">{{ group.requested_by.join(' ') }}</span>
                  <BaseBadge v-if="covered(group)" tone="success" :icon="CircleCheck" shape="pill" size="sm">Coberto</BaseBadge>
                  <BaseBadge v-else tone="amber" shape="pill" size="sm">Faltam {{ quantity(group, group.missing) }}</BaseBadge>
                </template>
                <span v-else>
                  Separado válido <strong class="text-text">{{ quantity(group, group.separated_valid) }}</strong> · Sem OP pendente
                </span>
              </p>
            </div>
          </th>
        </tr>
        <tr
          v-for="entry in group.entries"
          :key="entry.lot?.id ?? 'unlotted'"
          data-part="separation-entry"
          :class="['h-16 border-t border-divider', entry.status === 'expired' ? 'bg-danger-soft/40' : 'bg-surface hover:bg-surface-muted']"
        >
          <td class="px-6 py-3">
            <template v-if="entry.lot">
              <p class="font-mono text-xs font-bold text-primary">{{ entry.lot.code }}</p>
              <p class="text-xs text-text-body">{{ entry.portions_label ?? 'Lote inteiro' }}</p>
            </template>
            <template v-else>
              <p class="text-sm font-semibold text-text">Sem lote</p>
              <p class="text-xs text-text-muted">sem etiqueta do sistema</p>
            </template>
          </td>
          <td class="px-6 py-3 font-bold whitespace-nowrap text-text tabular-nums">{{ quantity(group, entry.quantity) }}</td>
          <td class="px-6 py-3">
            <template v-if="entry.lot">
              <p class="whitespace-nowrap" :class="entry.status === 'expired' ? 'font-semibold text-danger' : 'text-text'">
                {{ formatDateTime(entry.lot.expires_at) }}
              </p>
            </template>
            <template v-else>
              <p class="text-text-muted">Validade desconhecida</p>
              <p class="text-xs text-text-muted">o lote gerado leva a marca "Origem sem lote"</p>
            </template>
          </td>
          <td class="px-6 py-3">
            <div class="flex flex-col items-start gap-1">
              <LotStatusBadge v-if="entry.status" :status="entry.status" />
              <BaseBadge v-else shape="pill">Sem lote</BaseBadge>
              <BaseBadge v-if="entry.use_first" data-part="use-first" tone="violet" shape="pill" size="sm">Use primeiro</BaseBadge>
              <span v-if="entry.lot && entry.status" class="text-xs" :class="LOT_STATUS_PRESENTATION[entry.status].text">
                {{ expiryText({ status: entry.status, expires_at: entry.lot.expires_at }, now) }}
              </span>
            </div>
          </td>
          <td class="px-6 py-3 whitespace-nowrap text-text-body">{{ separatedFor(entry.separated_at) }}</td>
          <td class="px-6 py-3">
            <span class="flex items-center gap-2">
              <BaseAvatar :name="entry.created_by_name" size="sm" />
              <span class="max-w-32 truncate text-text-body" :title="entry.created_by_name">{{ entry.created_by_name }}</span>
            </span>
          </td>
          <td class="px-6 py-3 text-right">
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
  </div>
</template>
