<script setup lang="ts">
import { Pencil, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseEmptyState, BaseIconButton, BaseTable, type TableColumn } from '@/shared/components'

import type { PendingLink, SupplierItem } from '../types'
import { formatUnitPrice, itemMeta, priceUpdateText } from '../utils'

const {
  rows,
  newLinks = [],
  priceChanges = {},
  unlinks = [],
  errors = {},
  loading = false,
  busy = false,
  phone = false,
  limited = false,
} = defineProps<{
  /** The page of the server. */
  rows: SupplierItem[]
  /** Items waiting to be linked: shown before the rows of the server, on page 1 only (the section passes []). */
  newLinks?: PendingLink[]
  /** Pending new prices of saved rows, by item id (null: the price will be cleared). */
  priceChanges?: Record<string, string | null>
  /** Ids of the rows that will be unlinked on save. */
  unlinks?: string[]
  /** Error of the save by item id. */
  errors?: Record<string, string>
  loading?: boolean
  busy?: boolean
  phone?: boolean
  /** 100 pending operations: what would create a new one is off. */
  limited?: boolean
}>()

type Line =
  | { key: string; kind: 'new'; link: PendingLink }
  | { key: string; kind: 'saved'; row: SupplierItem }

const lines = computed<Line[]>(() => [
  ...newLinks.map((link): Line => ({ key: `new-${link.item.id}`, kind: 'new', link })),
  ...rows.map((row): Line => ({ key: row.item.id, kind: 'saved', row })),
])

const emit = defineEmits<{
  editPrice: [target: { kind: 'new'; link: PendingLink } | { kind: 'saved'; row: SupplierItem }]
  unlink: [row: SupplierItem]
  undoUnlink: [row: SupplierItem]
  removeLink: [link: PendingLink]
}>()

const columns: TableColumn[] = [
  { key: 'item', label: 'Insumo' },
  { key: 'price', label: 'Preço', align: 'end' },
  { key: 'updated', label: 'Última atualização' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]

const idOf = (line: Line) => (line.kind === 'new' ? line.link.item.id : line.row.item.id)
const itemOf = (line: Line) => (line.kind === 'new' ? line.link.item : line.row.item)
const isUnlinked = (line: Line) => line.kind === 'saved' && unlinks.includes(line.row.item.id)
const hasChangedPrice = (line: Line) => line.kind === 'saved' && line.row.item.id in priceChanges

/** The price to show: the pending one when there is, otherwise the saved one. */
function priceOf(line: Line): string | null {
  if (line.kind === 'new') return line.link.price
  return hasChangedPrice(line) ? (priceChanges[line.row.item.id] ?? null) : line.row.price
}

/** A new operation needs room; a row that already has one can always be edited (§8.5). */
function hasOperation(line: Line): boolean {
  return line.kind === 'new' || hasChangedPrice(line) || isUnlinked(line)
}
const blocked = (line: Line) => limited && !hasOperation(line)

function edit(line: Line): void {
  emit('editPrice', line.kind === 'new' ? { kind: 'new', link: line.link } : { kind: 'saved', row: line.row })
}

function remove(line: Line): void {
  if (line.kind === 'new') emit('removeLink', line.link)
  else emit('unlink', line.row)
}
</script>

<template>
  <div class="[&>div]:rounded-none [&>div]:border-0">
    <!-- The table sits inside the card of the section: its own border and radius go away -->
    <BaseTable
      :columns="columns"
      :rows="lines"
      :row-key="(line: Line) => line.key"
      :row-muted="(line: Line) => isUnlinked(line)"
      :loading="loading || busy"
      :stacked="phone"
      caption="Insumos e preços do fornecedor"
    >
      <template #cell-item="{ row: line }">
        <div class="min-w-0 max-w-80">
          <p class="flex min-w-0 items-center gap-2">
            <span class="truncate font-semibold" :title="itemOf(line).name" :class="isUnlinked(line) ? 'text-text-muted' : 'text-text'">{{ itemOf(line).name }}</span>
            <BaseBadge v-if="!itemOf(line).is_active" size="sm">Inativo</BaseBadge>
            <BaseBadge v-if="line.kind === 'new'" size="sm" tone="brand">Novo</BaseBadge>
          </p>
          <p class="mt-0.5 text-xs text-text-muted">{{ itemMeta(itemOf(line)) }}</p>
          <p v-if="errors[idOf(line)]" role="alert" class="mt-1 text-xs text-danger">{{ errors[idOf(line)] }}</p>
          <p v-if="isUnlinked(line)" class="mt-1 text-xs text-text-muted">Será desvinculado ao salvar. O histórico de preço continua.</p>
        </div>
      </template>
      <template #cell-price="{ row: line }">
        <div class="flex flex-col items-end gap-0.5">
          <template v-if="priceOf(line) !== null">
            <span class="tabular-nums" :class="isUnlinked(line) ? 'text-text-muted' : 'font-semibold text-text'">{{ formatUnitPrice(priceOf(line)!, itemOf(line).unit) }}</span>
            <BaseBadge v-if="hasChangedPrice(line)" size="sm" tone="amber">Alterado</BaseBadge>
          </template>
          <template v-else>
            <span class="text-text-muted">Sem preço</span>
            <BaseBadge v-if="hasChangedPrice(line)" size="sm" tone="amber">Alterado</BaseBadge>
            <button
              v-if="!isUnlinked(line)"
              type="button"
              :disabled="blocked(line)"
              class="rounded text-xs font-semibold text-primary hover:underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-60"
              @click="edit(line)"
            >
              Informar preço
            </button>
          </template>
        </div>
      </template>
      <template #cell-updated="{ row: line }">
        <span v-if="line.kind === 'new' || hasChangedPrice(line)" class="text-xs text-text-muted">Ao salvar</span>
        <div v-else-if="line.kind === 'saved' && priceUpdateText(line.row)" class="text-xs">
          <p class="text-text-body">{{ priceUpdateText(line.row)!.date }}</p>
          <p class="text-text-muted">{{ priceUpdateText(line.row)!.source }}</p>
        </div>
        <span v-else class="text-text-muted">—</span>
      </template>
      <template #cell-actions="{ row: line }">
        <div class="flex justify-end gap-1">
          <BaseButton v-if="isUnlinked(line)" variant="secondary" size="sm" @click="line.kind === 'saved' && emit('undoUnlink', line.row)">Desfazer</BaseButton>
          <template v-else>
            <BaseIconButton :icon="Pencil" :label="`Editar preço de ${itemOf(line).name}`" @click="edit(line)" />
            <BaseIconButton
              :icon="Trash2"
              :label="`Desvincular ${itemOf(line).name}`"
              :disabled="blocked(line)"
              @click="!blocked(line) && remove(line)"
            />
          </template>
        </div>
      </template>

      <!-- Phone: one card per line, the same data and buttons (Purchasing 04 §9.2) -->
      <template #card="{ row: line }">
        <div class="flex flex-col gap-2 p-4" :class="isUnlinked(line) ? 'opacity-60' : ''">
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0">
              <p class="flex flex-wrap items-center gap-2">
                <span class="font-semibold text-text">{{ itemOf(line).name }}</span>
                <BaseBadge v-if="!itemOf(line).is_active" size="sm">Inativo</BaseBadge>
                <BaseBadge v-if="line.kind === 'new'" size="sm" tone="brand">Novo</BaseBadge>
              </p>
              <p class="text-xs text-text-muted">{{ itemMeta(itemOf(line)) }}</p>
            </div>
            <div v-if="!isUnlinked(line)" class="flex shrink-0 gap-1">
              <BaseIconButton :icon="Pencil" :label="`Editar preço de ${itemOf(line).name}`" @click="edit(line)" />
              <BaseIconButton :icon="Trash2" :label="`Desvincular ${itemOf(line).name}`" :disabled="blocked(line)" @click="!blocked(line) && remove(line)" />
            </div>
            <BaseButton v-else variant="secondary" size="sm" @click="line.kind === 'saved' && emit('undoUnlink', line.row)">Desfazer</BaseButton>
          </div>
          <p class="text-sm tabular-nums text-text">
            {{ priceOf(line) !== null ? formatUnitPrice(priceOf(line)!, itemOf(line).unit) : 'Sem preço' }}
            <BaseBadge v-if="hasChangedPrice(line)" size="sm" tone="amber">Alterado</BaseBadge>
          </p>
          <p class="text-xs text-text-muted">
            {{ line.kind === 'new' || hasChangedPrice(line) ? 'Ao salvar' : line.kind === 'saved' && priceUpdateText(line.row) ? `${priceUpdateText(line.row)!.date} · ${priceUpdateText(line.row)!.source}` : '—' }}
          </p>
          <p v-if="errors[idOf(line)]" role="alert" class="text-xs text-danger">{{ errors[idOf(line)] }}</p>
          <p v-if="isUnlinked(line)" class="text-xs text-text-muted">Será desvinculado ao salvar. O histórico de preço continua.</p>
        </div>
      </template>

      <template #empty>
        <BaseEmptyState title="Nenhum insumo vinculado." description="Use a busca acima para vincular o primeiro insumo." as="h3" />
      </template>
    </BaseTable>
  </div>
</template>
