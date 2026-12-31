<script setup lang="ts">
// The labels of a semi-prepared item in the measurement (E05b, E06b; Stock-Count 19 §9.3): never
// the quantity of a label, and never a balance in the blind count.
import { Check, Scale, Tag, TriangleAlert, X } from '@lucide/vue'
import { computed, reactive, toRef } from 'vue'

import { BaseDecimalInput, BaseSelect, type SelectOption } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS, UNITS_BY_BASE } from '../constants'
import { useItemLabels } from '../composables/useItemLabels'
import type { CountLabel, ExecutionItem } from '../types'

const props = defineProps<{
  executionId: string
  item: ExecutionItem
  /** Only the responsible removes a label or changes a weight. */
  editable: boolean
  /** The measure mode of the phone: larger targets and no field, a weight changes by reading the label again (Stock-Count 70). */
  touch?: boolean
}>()

// The open count lists the expected labels not read too; the blind one only the read ones
const enabled = computed(() => props.item.labels_read > 0 || 'expected' in props.item)
const { labels, error, busy, remove, reweigh } = useItemLabels(
  toRef(() => props.executionId),
  toRef(() => props.item.id),
  enabled,
)

const list = computed(() => (enabled.value ? (labels.data.value ?? []) : []))
const portions = computed(() => list.value.filter((label) => label.portioning === 'portions'))
const pots = computed(() => list.value.filter((label) => label.portioning === 'whole'))
const used = computed(() => portions.value.filter((label) => label.already_used && label.read_at !== null))
const count = computed(() => props.item.labels_read)
/** The open count lists the expected labels too, so it can say how many are missing (Figma 1881). */
const expectedCount = computed(() => ('expected' in props.item ? list.value.length : 0))
const missing = computed(() => Math.max(expectedCount.value - count.value, 0))
const heading = computed(() => {
  if (expectedCount.value > 0 && count.value === 0) return `Nenhuma das ${expectedCount.value} etiquetas lida · faltam ${missing.value}`
  if (count.value === 0) return 'Nenhuma etiqueta lida'
  const read = `${count.value} ${count.value === 1 ? 'etiqueta lida' : 'etiquetas lidas'}`
  if (missing.value === 0) return read
  return `${count.value} de ${expectedCount.value} etiquetas lidas · faltam ${missing.value}`
})

const units = computed<SelectOption[]>(() => UNITS_BY_BASE[props.item.item.base_unit].map((unit) => ({ value: unit, label: UNIT_LABELS[unit] })))

function chipClass(label: CountLabel): string {
  if (label.read_at === null) return 'border-dashed border-border text-text-muted opacity-60'
  if (label.already_used) return 'border-amber-border bg-amber-soft text-amber'
  return 'border-success-border bg-success-soft text-success-text'
}

/** The weight typed in a pot, sent when the field is left or on Enter: read again with it (D4). */
const drafts = reactive(new Map<string, string | null>())
function commit(label: CountLabel): void {
  const value = drafts.get(label.portion_id)
  drafts.delete(label.portion_id)
  if (value === undefined || value === null || value === '' || Number(value) === Number(label.weight)) return
  void reweigh(label, value, props.item.item.unit)
}
</script>

<template>
  <div data-part="item-labels" class="flex flex-col gap-2">
    <p data-part="labels-heading" :class="['flex items-center gap-2 text-sm', count > 0 ? 'font-semibold text-text' : 'text-text-body']">
      <Tag v-if="count > 0" class="size-4 shrink-0 text-text-muted" aria-hidden="true" />{{ heading }}
    </p>

    <ul v-if="portions.length > 0" data-part="label-chips" class="flex flex-wrap gap-2">
      <li
        v-for="label in portions"
        :key="label.portion_id"
        :data-state="label.read_at === null ? 'missing' : label.already_used ? 'used' : 'read'"
        class="inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium"
        :class="chipClass(label)"
      >
        <TriangleAlert v-if="label.already_used && label.read_at !== null" class="size-3.5" aria-hidden="true" />
        <Check v-else-if="label.read_at !== null" class="size-3.5" aria-hidden="true" />
        <span>{{ label.label }}</span>
        <span class="font-mono font-semibold">{{ label.lot_code }}</span>
        <span v-if="label.already_used && label.read_at !== null" class="font-normal text-text-muted">já usada</span>
        <button
          v-if="editable && label.read_at !== null"
          type="button"
          data-part="remove-label"
          :aria-label="`Remover ${label.label} ${label.lot_code}`"
          :disabled="busy"
          :class="touch ? '-my-1 -mr-2.5 size-11' : '-mr-1 size-6'"
          class="inline-flex items-center justify-center rounded-md text-current hover:bg-surface/60 focus-visible:ring-2 focus-visible:ring-focus-ring focus-visible:outline-none disabled:opacity-50"
          @click="remove(label)"
        >
          <X class="size-3.5" aria-hidden="true" />
        </button>
      </li>
    </ul>
    <p v-for="label in used" :key="`used-${label.portion_id}`" data-part="used-note" class="text-xs text-amber">
      {{ label.label }} está como usada e foi achada na geladeira: o administrador decide na conferência.
    </p>

    <template v-if="pots.length > 0">
      <p class="text-sm text-text-body">Lote inteiro: ao ler a etiqueta, o peso do pote é pedido.</p>
      <div
        v-for="pot in pots"
        :key="pot.portion_id"
        data-part="pot"
        class="flex flex-wrap items-center gap-3 rounded-xl border border-border bg-surface-muted px-3 py-2"
        :class="pot.read_at === null && 'opacity-60'"
      >
        <Scale class="size-4 shrink-0 text-text-muted" aria-hidden="true" />
        <div class="min-w-0 flex-1">
          <p class="text-sm font-semibold text-text">{{ pot.read_at === null ? 'Pote não lido' : 'Pote lido e pesado' }}</p>
          <p class="font-mono text-xs font-semibold text-primary">{{ pot.lot_code }}</p>
        </div>
        <span v-if="pot.read_at !== null && touch" data-part="pot-weight-text" class="text-sm font-semibold text-text">
          {{ formatDecimal(pot.weight) }} {{ UNIT_LABELS[item.item.unit] }}
        </span>
        <template v-else-if="pot.read_at !== null">
          <BaseDecimalInput
            :model-value="drafts.has(pot.portion_id) ? drafts.get(pot.portion_id)! : pot.weight"
            :places="3"
            align-end
            :disabled="!editable || busy"
            :aria-label="`Peso do pote ${pot.lot_code}`"
            class="w-28"
            @update:model-value="(value) => drafts.set(pot.portion_id, value)"
            @focusout="commit(pot)"
            @keydown.enter.prevent="commit(pot)"
          />
          <BaseSelect :model-value="item.item.unit" :options="units" :label="`Unidade do peso de ${pot.lot_code}`" disabled class="w-24" />
        </template>
      </div>
      <p v-if="touch && pots.some((pot) => pot.read_at !== null)" class="text-xs text-text-muted">Para mudar o peso de um pote, leia a etiqueta dele de novo.</p>
    </template>

    <p v-if="error" data-part="labels-error" role="alert" class="text-xs text-danger-text">{{ error }}</p>
  </div>
</template>
