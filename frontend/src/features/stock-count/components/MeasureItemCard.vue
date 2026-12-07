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
}>()

const emit = defineEmits<{ saved: [item: ExecutionItem]; executionChanged: [] }>()

const autosave = useMeasurementAutosave(
  toRef(() => props.executionId),
  toRef(() => props.item),
  { onSaved: (item) => emit('saved', item), onExecutionChanged: () => emit('executionChanged'), tracker: injectSaveTracker() },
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
      'flex flex-col gap-3 rounded-2xl border bg-surface p-4 shadow-field sm:p-5',
      state === 'error' ? 'border-danger' : !excluded && item.status === 'pending' && state === 'idle' ? 'border-amber-border bg-amber-soft/30' : 'border-border/90',
    ]"
  >
    <div v-if="moved" data-part="moved" role="alert" class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-border bg-amber-soft px-4 py-3 text-sm text-amber">
      <span class="flex items-start gap-2"
        ><CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" /><span
          ><span class="font-semibold">O estoque deste insumo mudou durante a medição.</span> As medições deste insumo serão apagadas e ele volta a
          pendente.</span
        ></span
      >
      <BaseButton variant="secondary" size="sm" :leading-icon="RotateCcw" @click="autosave.restart()">Medir de novo</BaseButton>
    </div>
    <div v-if="state === 'conflict'" data-part="conflict" role="alert" class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-border bg-amber-soft px-4 py-3 text-sm text-amber">
      <span class="flex items-start gap-2"><CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />Este item foi alterado por outra pessoa. Mostramos o valor atual; confira e, se precisar, meça de novo.</span>
      <BaseButton variant="secondary" size="sm" @click="autosave.acknowledge()">Entendi</BaseButton>
    </div>

    <!-- Desktop: name, measurements and total side by side. Tablet: the measurements in a band under the
         name, the total and the badge at the right (frame 20). Phone: stacked -->
    <div data-part="item-grid" class="grid grid-cols-1 gap-4 md:grid-cols-[minmax(0,1fr)_auto] lg:grid-cols-[minmax(0,14rem)_1fr_auto]">
      <div class="flex min-w-0 flex-col gap-0.5">
        <h3 class="font-semibold text-text">{{ info.name }}</h3>
        <p class="text-xs text-text-muted">{{ [info.sku, info.category, unit, semi && 'semi-preparado'].filter(Boolean).join(' · ') }}</p>
        <p v-if="expected !== null && !excluded" data-part="expected" class="text-sm font-semibold text-info">Estoque atual: {{ withUnit(expected) }}</p>
        <p v-if="!excluded && total !== null && Number(total) === 0" data-part="zero-hint" class="text-xs text-text-muted">Zero é uma medição válida.</p>
      </div>

      <div v-if="excluded" data-part="excluded" class="text-sm text-text-muted md:max-lg:col-start-1 md:max-lg:row-start-2">
        Excluído por {{ item.excluded?.by }}: "{{ item.excluded?.reason }}"
      </div>
      <div v-else data-part="measurements" class="flex flex-col gap-2 md:max-lg:col-start-1 md:max-lg:row-start-2">
        <h4 v-if="semi" class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Etiquetas</h4>
        <ItemLabelsBlock v-if="semi" :execution-id="executionId" :item="item" :editable="editable" />
        <h4 v-if="semi" class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Sem etiqueta</h4>
        <p v-if="semi" data-part="unlotted-label" class="text-sm text-text-body">Quantidade sem etiqueta</p>
        <h4 v-else class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Medição</h4>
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
        <div class="flex flex-wrap gap-2">
          <BaseButton v-if="editable && !semi && rows.length < MEASUREMENTS_MAX" variant="ghost" size="sm" :leading-icon="Plus" @click="add">Adicionar medição</BaseButton>
          <BaseButton v-if="canSayNoLabels" variant="secondary" size="sm" :leading-icon="Check" @click="autosave.noLabels()">Não há etiquetas</BaseButton>
        </div>
        <p v-if="message" data-part="item-error" class="flex items-start gap-1.5 text-sm text-danger-text" role="alert">
          <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />{{ message }}
        </p>
      </div>

      <div class="flex flex-row items-center justify-between gap-2 md:flex-col md:items-end md:justify-start md:max-lg:col-start-2 md:max-lg:row-span-2 md:max-lg:row-start-1">
        <div class="flex flex-col md:items-end">
          <span class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Total</span>
          <span data-part="total" class="text-lg font-bold text-text">{{ totalText }}</span>
        </div>
        <div class="flex flex-col items-end gap-1">
          <BaseBadge data-part="item-badge" :tone="badge.tone" shape="pill" size="sm" uppercase dot>{{ badge.label }}</BaseBadge>
          <!-- "Salvo às" leaves each row (Stock-Count 32 §10.8): only the saving and the error stay -->
          <SaveIndicator v-if="state === 'saving' || state === 'error'" :state="state" :saved-at="savedAt" />
          <BaseButton v-if="state === 'error'" variant="secondary" size="sm" :leading-icon="RefreshCw" @click="autosave.retry()">Tentar novamente</BaseButton>
        </div>
      </div>
    </div>
  </article>
</template>
