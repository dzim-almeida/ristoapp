<script setup lang="ts">
import { X } from '@lucide/vue'
import { useMediaQuery } from '@vueuse/core'
import { computed, nextTick, useTemplateRef } from 'vue'

import { BaseBadge, BaseDecimalInput, BaseEmptyState, BaseIconButton, BaseTable, type TableColumn } from '@/shared/components'

import { MANUAL_QUANTITY_PLACES } from '../constants'
import { manualQuantitySchema } from '../schemas/manual.schema'
import type { ManualLine } from '../types'
import { typeLabel } from '../utils'

const { lines } = defineProps<{ lines: ManualLine[] }>()

const emit = defineEmits<{
  'update:quantity': [key: string, quantity: string | null]
  remove: [key: string]
}>()

const COLUMNS: TableColumn[] = [
  { key: 'item', label: 'Item' },
  { key: 'type', label: 'Tipo' },
  { key: 'quantity', label: 'Quantidade vendida', align: 'end' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]

const root = useTemplateRef<HTMLElement>('root')
// Cards on a phone (decision 256)
const phone = useMediaQuery('(max-width: 639px)')

/** The error under a quantity: only once something was typed, so a new line is not red (§9.3). */
function quantityErrorOf(line: ManualLine): string | null {
  if (!line.quantity?.trim()) return null
  const result = manualQuantitySchema.safeParse(line.quantity)
  return result.success ? null : (result.error.issues[0]?.message ?? null)
}

// Once per line and render (code review of Sales 13), not once per use in the template
const quantityErrors = computed<Record<string, string | null>>(() =>
  Object.fromEntries(lines.map((line) => [line.key, quantityErrorOf(line)])),
)
const quantityError = (line: ManualLine) => quantityErrors.value[line.key] ?? null

const errorId = (line: ManualLine) => `manual-quantity-error-${line.key.replace(':', '-')}`

/** Puts the cursor in the quantity of a line (a line just added). */
async function focusQuantity(key: string): Promise<void> {
  await nextTick()
  root.value?.querySelector<HTMLInputElement>(`[data-key="${key}"] input`)?.focus()
}

defineExpose({ focusQuantity })
</script>

<template>
  <!-- The panel draws the frame: the table drops its own border, as in the pairing -->
  <div ref="root" class="[&>div]:rounded-none [&>div]:border-0">
    <BaseTable :columns="COLUMNS" :rows="lines" :row-key="(line) => line.key" caption="Itens vendidos" :stacked="phone">
      <template #cell-item="{ row }">
        <div class="flex min-w-0 flex-col gap-0.5">
          <span class="truncate text-sm font-semibold text-text">{{ row.name }}</span>
          <span class="truncate text-2xs text-text-muted">{{ row.subtitle }}</span>
        </div>
      </template>
      <template #cell-type="{ row }">
        <BaseBadge :tone="row.kind === 'recipe' ? 'brand' : 'info'" shape="pill" uppercase dot>{{ typeLabel(row.kind) }}</BaseBadge>
      </template>
      <template #cell-quantity="{ row }">
        <div class="ml-auto flex w-36 flex-col items-end gap-1">
          <BaseDecimalInput
            :model-value="row.quantity"
            :places="MANUAL_QUANTITY_PLACES"
            suffix="un"
            align-end
            :invalid="Boolean(quantityError(row))"
            :aria-label="`Quantidade vendida de ${row.name}`"
            :aria-describedby="quantityError(row) ? errorId(row) : undefined"
            @update:model-value="emit('update:quantity', row.key, $event)"
          />
          <p v-if="quantityError(row)" :id="errorId(row)" data-part="quantity-error" class="text-right text-xs text-danger">
            {{ quantityError(row) }}
          </p>
        </div>
      </template>
      <template #cell-actions="{ row }">
        <BaseIconButton :label="`Remover ${row.name}`" :icon="X" :tooltip="false" @click="emit('remove', row.key)" />
      </template>
      <template #card="{ row }">
        <div class="flex items-start justify-between gap-2">
          <div class="min-w-0">
            <p class="text-sm font-semibold break-words text-text">{{ row.name }}</p>
            <p class="text-2xs break-words text-text-muted">{{ row.subtitle }}</p>
          </div>
          <BaseIconButton :label="`Remover ${row.name}`" :icon="X" :tooltip="false" @click="emit('remove', row.key)" />
        </div>
        <div class="mt-3 flex items-end justify-between gap-3">
          <BaseBadge :tone="row.kind === 'recipe' ? 'brand' : 'info'" shape="pill" uppercase dot>{{ typeLabel(row.kind) }}</BaseBadge>
          <div class="flex w-36 flex-col items-end gap-1">
            <BaseDecimalInput
              :model-value="row.quantity"
              :places="MANUAL_QUANTITY_PLACES"
              suffix="un"
              align-end
              :invalid="Boolean(quantityError(row))"
              :aria-label="`Quantidade vendida de ${row.name}`"
              :aria-describedby="quantityError(row) ? errorId(row) : undefined"
              @update:model-value="emit('update:quantity', row.key, $event)"
            />
            <p v-if="quantityError(row)" :id="errorId(row)" data-part="quantity-error" class="text-right text-xs text-danger">
              {{ quantityError(row) }}
            </p>
          </div>
        </div>
      </template>
      <template #empty>
        <BaseEmptyState title="Nenhum item adicionado." description="Pesquise acima e adicione os pratos e itens de revenda vendidos." as="h3" />
      </template>
    </BaseTable>
  </div>
</template>
