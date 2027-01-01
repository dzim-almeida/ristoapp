<script setup lang="ts">
import { Check, CircleAlert, Plus, RefreshCw, RotateCcw } from '@lucide/vue'
import { computed, toRef } from 'vue'

import { BaseBadge, BaseButton } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { ITEM_STATUS_BADGES, MEASUREMENTS_MAX, UNIT_LABELS } from '../constants'
import { useMeasurementAutosave } from '../composables/useMeasurementAutosave'
import { injectSaveTracker } from '../composables/useSaveTracker'
import type { MeasurementRowValues } from '../schemas/measurement-form.schema'
import type { ExecutionItem } from '../types'
import { itemBadge, toDisplayTotal } from '../utils'
import ItemLabelsBlock from './ItemLabelsBlock.vue'
import MeasurementRow from './MeasurementRow.vue'
import SaveIndicator from './SaveIndicator.vue'

const props = defineProps<{
  executionId: string
  item: ExecutionItem
  /** Only the responsible measures, while the execution is in progress (decision 12). */
  editable: boolean
  /**
   * The saved item goes to the cache of the screen. A function, not an emit: the send of a card that
   * leaves the screen is answered after it is gone, and Vue drops the events of an unmounted component.
   */
  onSaved?: (item: ExecutionItem) => void
}>()

const emit = defineEmits<{ executionChanged: [] }>()

const autosave = useMeasurementAutosave(
  toRef(() => props.executionId),
  toRef(() => props.item),
  { onSaved: (item) => props.onSaved?.(item), onExecutionChanged: () => emit('executionChanged'), tracker: injectSaveTracker() },
)
const { rows, state, rowErrors, message, savedAt, moved } = autosave

const info = computed(() => props.item.item)
const excluded = computed(() => props.item.status === 'excluded')
/** A semi-prepared item is counted by its labels; its parts are only the unlotted (Stock-Count 19). */
const semi = computed(() => info.value.kind === 'semi_prepared')
// The open count only: the API sends `expected` then, and never in the blind one (decision 8). A
// semi-prepared item shows the labels missing instead (E06b)
const expected = computed(() => ('expected' in props.item && !semi.value ? props.item.expected : null))
/** "Não há etiquetas": a semi-prepared item with no label and nothing typed concludes empty. */
const canSayNoLabels = computed(
  () =>
    semi.value &&
    props.editable &&
    props.item.status === 'pending' &&
    props.item.labels_read === 0 &&
    rows.value.every((row) => row.quantity === null || row.quantity === '') &&
    state.value !== 'saving',
)
const editing = computed(() => state.value === 'dirty' || state.value === 'saving' || state.value === 'error')

// While editing, the total of the client for an answer at once; then the one of the server (D7)
const total = computed(() => (editing.value ? toDisplayTotal(rows.value, info.value) : props.item.total))
// Editing with every part empty: a raw item goes back to pending; a semi-prepared one keeps its labels
const editingStatus = computed(() => (total.value !== null ? 'counted' : semi.value ? props.item.status : 'pending'))
const badge = computed(() => ITEM_STATUS_BADGES[itemBadge(editing.value ? { status: editingStatus.value, total: total.value } : props.item)])
const unit = computed(() => UNIT_LABELS[info.value.unit])
const withUnit = (value: string | null) => (value === null ? '—' : `${formatDecimal(value)} ${unit.value}`)
const plural = (count: number, one: string, many: string) => `${count} ${count === 1 ? one : many}`
/** A semi-prepared item with no unlotted part: its total is the labels read (F1). */
const totalText = computed(() => {
  if (!semi.value || total.value !== null || props.item.status === 'pending') return withUnit(total.value)
  if (props.item.labels_read === 0) return 'Sem etiquetas'
  const pots = props.item.pots_weighed
  return [plural(props.item.labels_read, 'etiqueta', 'etiquetas'), pots > 0 && plural(pots, 'pote', 'potes')].filter(Boolean).join(' · ')
})

function update(index: number, row: MeasurementRowValues): void {
  autosave.edit(rows.value.map((current, position) => (position === index ? row : current)))
}
function remove(index: number): void {
  autosave.edit(rows.value.filter((_, position) => position !== index))
}
function add(): void {
  autosave.edit([...rows.value, { quantity: null, unit: info.value.unit, packageId: null }])
}
</script>

<template>
  <article
    data-part="measure-item"
    :aria-label="info.name"
    :class="[
      'flex flex-col overflow-hidden rounded-xl border bg-surface',
      state === 'error' ? 'border-danger' : !excluded && item.status === 'pending' && state === 'idle' ? 'border-amber-border' : 'border-border/90',
    ]"
  >
    <div v-if="moved" data-part="moved" role="alert" class="flex flex-wrap items-center justify-between gap-3 border-b border-amber-border bg-amber-soft px-5 py-3 text-sm text-amber">
      <span class="flex items-start gap-2"
        ><CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" /><span
          ><span class="font-semibold">O estoque deste insumo mudou durante a medição.</span> {{
            semi ? 'As medições deste insumo serão apagadas e ele volta a pendente.' : 'Meça de novo: a nova quantidade substitui a anterior.'
          }}</span
        ></span
      >
      <BaseButton variant="secondary" size="sm" :leading-icon="RotateCcw" @click="autosave.restart()">Medir de novo</BaseButton>
    </div>
    <div v-if="state === 'conflict'" data-part="conflict" role="alert" class="flex flex-wrap items-center justify-between gap-3 border-b border-amber-border bg-amber-soft px-5 py-3 text-sm text-amber">
      <span class="flex items-start gap-2"><CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />Este item foi alterado por outra pessoa. Mostramos o valor atual; confira e, se precisar, meça de novo.</span>
      <BaseButton variant="secondary" size="sm" @click="autosave.acknowledge()">Entendi</BaseButton>
    </div>

    <!-- Header (Figma 1881): the name, its meta line and the stock of the open count at the left; the
         badge and the total at the right -->
    <header
      data-part="item-header"
      :class="['flex flex-wrap items-start justify-between gap-x-4 gap-y-2 border-b px-5 py-3', !excluded && item.status === 'pending' && state === 'idle' ? 'border-amber-border' : 'border-divider']"
    >
      <div class="flex min-w-0 flex-col gap-0.5">
        <h3 class="font-semibold text-text">{{ info.name }}</h3>
        <p class="text-xs text-text-muted">{{ [info.sku, info.category, unit, semi && 'produzido'].filter(Boolean).join(' · ') }}</p>
        <p v-if="expected !== null && !excluded" data-part="expected" class="text-xs font-semibold text-info">Estoque atual: {{ withUnit(expected) }}</p>
      </div>
      <div class="flex items-center gap-3">
        <BaseBadge data-part="item-badge" :tone="badge.tone" shape="pill" size="sm" uppercase dot>{{ badge.label }}</BaseBadge>
        <span data-part="total" class="min-w-6 text-right text-lg font-bold text-text">{{ totalText }}</span>
      </div>
    </header>

    <div v-if="excluded" data-part="excluded" class="px-5 py-4 text-sm text-text-muted">
      Excluído por {{ item.excluded?.by }}: "{{ item.excluded?.reason }}"
    </div>
    <div v-else data-part="measurements" class="flex flex-col gap-4 px-5 py-4">
      <div v-if="semi" class="grid grid-cols-1 gap-x-6 gap-y-1 sm:grid-cols-[7.5rem_minmax(0,1fr)]">
        <h4 class="pt-1 text-2xs font-semibold tracking-wide text-text-muted uppercase">Etiquetas</h4>
        <div class="flex min-w-0 flex-col gap-2">
          <ItemLabelsBlock :execution-id="executionId" :item="item" :editable="editable" />
          <div v-if="canSayNoLabels" class="flex flex-wrap gap-2">
            <BaseButton variant="secondary" size="sm" :leading-icon="Check" @click="autosave.noLabels()">Não há etiquetas</BaseButton>
          </div>
        </div>
      </div>
      <div class="grid grid-cols-1 gap-x-6 gap-y-1 sm:grid-cols-[7.5rem_minmax(0,1fr)]">
        <h4 class="pt-3 text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ semi ? 'Sem etiqueta' : 'Medição' }}</h4>
        <div class="flex min-w-0 flex-col gap-2">
          <p v-if="semi" data-part="unlotted-label" class="sr-only">Quantidade sem etiqueta</p>
          <MeasurementRow
            v-for="(row, index) in rows"
            :key="index"
            :row="row"
            :base-unit="info.base_unit"
            :packages="info.packages"
            :item-name="info.name"
            :removable="rows.length > 1"
            :disabled="!editable"
            :error="rowErrors[index]"
            @update="update(index, $event)"
            @remove="remove(index)"
          />
          <div v-if="editable && !semi && rows.length < MEASUREMENTS_MAX" class="flex flex-wrap gap-2">
            <BaseButton variant="ghost" size="sm" :leading-icon="Plus" @click="add">Adicionar medição</BaseButton>
          </div>
          <p v-if="!excluded && total !== null && Number(total) === 0" data-part="zero-hint" class="text-xs text-text-muted">Zero é uma medição válida.</p>
          <p v-if="message" data-part="item-error" class="flex items-start gap-1.5 text-sm text-danger-text" role="alert">
            <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />{{ message }}
          </p>
          <!-- "Salvo às" leaves each row (Stock-Count 32 §10.8): only the saving and the error stay -->
          <div v-if="state === 'saving' || state === 'error'" class="flex flex-wrap items-center gap-2">
            <SaveIndicator :state="state" :saved-at="savedAt" />
            <BaseButton v-if="state === 'error'" variant="secondary" size="sm" :leading-icon="RefreshCw" @click="autosave.retry()">Tentar novamente</BaseButton>
          </div>
        </div>
      </div>
    </div>
  </article>
</template>
