<script setup lang="ts">
import { ArrowLeftRight, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import {
  BaseBadge,
  BaseDecimalInput,
  BaseIconButton,
  BaseSelect,
  BaseTooltip,
  type BadgeTone,
  type SelectOption,
} from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { allowedUnits, divideDecimal, onFactor, onGross, onNet } from '../composition'
import { UNIT_LABELS } from '../constants'
import type { CompositionLineValues, StockLevel } from '../types'

const { line, index, cost = null, missingCost = false, error, readonly = false, showCost = true } = defineProps<{
  line: CompositionLineValues
  index: number
  /** Estimated cost of the line from the preview (or the saved recipe); null while incomplete. */
  cost?: string | null
  missingCost?: boolean
  /** Message of the row: client rule or API error (Tech-spec 07 §9.2). */
  error?: string
  /** The cook reads only. */
  readonly?: boolean
  /** The cost column: hidden from cooks (decision 31). */
  showCost?: boolean
}>()

const emit = defineEmits<{ update: [line: CompositionLineValues]; remove: []; touched: [] }>()

const LEVEL_LABELS: Record<StockLevel, string> = {
  out_of_stock: 'Sem estoque',
  critical: 'Estoque crítico',
  low: 'Estoque baixo',
  ideal: 'Estoque normal',
  excess: 'Estoque alto',
  pending_limits: 'Limites pendentes',
}

// The tones of the stock screen (inventory stock-level-presentation): copied, features do not
// import each other (manual test 2026-10-26, item 8)
const LEVEL_TONES: Record<StockLevel, BadgeTone> = {
  out_of_stock: 'danger-solid',
  critical: 'danger',
  low: 'amber',
  ideal: 'success',
  excess: 'info',
  pending_limits: 'amber',
}

const unitOptions = computed<SelectOption[]>(() =>
  allowedUnits(line.itemUnit).map((unit) => ({ value: unit, label: UNIT_LABELS[unit] })),
)

// BaseDecimalInput repeats the value it was given, at its own places, when it mounts: the saved
// factor "1.1429" comes back as "1.14". The same number at the places of the field is not an
// edit, or a saved line would turn its net into a typed factor
const changed = (next: string | null, current: string | null, places: number) =>
  next === null || current === null
    ? next !== current
    : compareDecimal(next, divideDecimal(current, '1', places) ?? current) !== 0

function setGross(value: string | null): void {
  if (changed(value, line.gross, 3)) emit('update', onGross(line, value))
}
function setNet(value: string | null): void {
  if (changed(value, line.net, 3)) emit('update', onNet(line, value))
}
function setFactor(value: string | null): void {
  if (changed(value, line.factor, 2)) emit('update', onFactor(line, value))
}

/** Net quantity and factor fill each other (production review R8). */
const LINK_TEXT = 'Quantidade líquida e fator de correção se calculam um pelo outro: preencha um e o outro se ajusta.'

const quantity = (value: string | null) => (value === null ? '—' : formatDecimal(value, { minPlaces: 3 }))
const factorText = (value: string | null) => (value === null ? '—' : formatDecimal(value, { minPlaces: 2, maxPlaces: 2 }))
</script>

<template>
  <tr data-part="composition-row" class="border-t border-divider" :data-row="index">
    <!-- The ingredient stays visible while the composition scrolls sideways (audit ENH-006) -->
    <td class="sticky left-0 z-10 bg-surface py-3 pr-3 align-middle">
      <div class="flex min-w-40 flex-col gap-0.5">
        <p class="flex flex-wrap items-center gap-2">
          <span class="text-sm font-medium text-text">{{ line.itemName }}</span>
          <!-- Cooks and the device get no stock level (count decision 137) -->
          <BaseBadge v-if="line.stockLevel" data-part="stock-level" :tone="LEVEL_TONES[line.stockLevel]" shape="pill" size="sm" uppercase dot>
            {{ LEVEL_LABELS[line.stockLevel] }}
          </BaseBadge>
        </p>
        <!-- The detail line of the Figma ("(Shimeji/Paris)") carries the kind and the warnings (D7) -->
        <p data-part="line-detail" class="flex flex-wrap gap-x-2 text-2xs">
          <span v-if="line.kind === 'semi_prepared'" class="text-text-muted">Sub-receita</span>
          <span v-if="!line.isActive" class="font-semibold text-danger">Insumo inativo</span>
          <span v-if="missingCost" class="font-semibold text-amber">Sem custo registrado</span>
        </p>
      </div>
    </td>
    <template v-if="readonly">
      <td class="px-2 py-3 text-center font-mono text-sm text-text tabular-nums">{{ quantity(line.gross) }}</td>
      <td class="px-2 py-3 text-center font-mono text-sm text-text tabular-nums">{{ quantity(line.net) }}</td>
      <td />
      <td class="px-2 py-3 text-center font-mono text-sm text-text tabular-nums">{{ factorText(line.factor) }}</td>
      <td class="px-2 py-3 text-center text-sm text-text-body uppercase">{{ UNIT_LABELS[line.unit] }}</td>
    </template>
    <template v-else>
      <td class="px-2 py-3">
        <BaseDecimalInput
          :model-value="line.gross"
          :name="`items[${index}].gross`"
          :aria-label="`Quantidade bruta de ${line.itemName}`"
          :places="3"
          fixed
          align-end
          class="w-28"
          :invalid="Boolean(error)"
          @update:model-value="setGross"
          @blur="emit('touched')"
        />
      </td>
      <td class="px-2 py-3">
        <BaseDecimalInput
          :model-value="line.net"
          :name="`items[${index}].net`"
          :aria-label="`Quantidade líquida de ${line.itemName}`"
          :places="3"
          fixed
          align-end
          class="w-28"
          @update:model-value="setNet"
          @blur="emit('touched')"
        />
      </td>
      <td data-part="net-factor-link" class="py-3 text-center">
        <BaseTooltip :text="LINK_TEXT" side="top">
          <span tabindex="0" role="img" :aria-label="LINK_TEXT" class="inline-flex rounded text-text-muted outline-none focus-visible:ring-4 focus-visible:ring-focus-ring">
            <ArrowLeftRight class="size-4" aria-hidden="true" />
          </span>
        </BaseTooltip>
      </td>
      <td class="px-2 py-3">
        <BaseDecimalInput
          :model-value="line.factor"
          :name="`items[${index}].factor`"
          :aria-label="`Fator de correção de ${line.itemName}`"
          :places="2"
          fixed
          align-end
          class="w-20"
          @update:model-value="setFactor"
          @blur="emit('touched')"
        />
      </td>
      <td class="px-2 py-3">
        <BaseSelect
          :model-value="line.unit"
          :options="unitOptions"
          :label="`Unidade de ${line.itemName}`"
          class="w-24"
          @update:model-value="(unit) => unit && emit('update', { ...line, unit: unit as CompositionLineValues['unit'] })"
        />
      </td>
    </template>
    <td v-if="showCost" data-part="line-cost" class="py-3 pl-2 text-right font-mono text-sm text-text tabular-nums">
      {{ formatMoney(cost) }}
    </td>
    <td v-if="!readonly" class="py-3 pl-2 text-right">
      <BaseIconButton :icon="Trash2" :label="`Remover ${line.itemName}`" @click="emit('remove')" />
    </td>
  </tr>
  <!-- The message of the row below it, the width of the table (§9.2) -->
  <tr v-if="error" data-part="row-error">
    <td :colspan="8" class="pb-3 text-sm text-danger">{{ error }}</td>
  </tr>
</template>
