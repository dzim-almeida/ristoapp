<script setup lang="ts">
import { CircleCheck, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseAlert, BaseButton, BaseDecimalInput, BaseDialog, BaseField, BaseSelect, type SelectOption } from '@/shared/components'
import { compareDecimal, formatDecimal } from '@/shared/utils/decimal'

import type { CloseFeedback } from '../composables/useCloseOrder'
import { RECIPE_ROUTE_NAME, UNIT_LABELS, YIELD_WARNING_PERCENT } from '../constants'
import { completeFormSchema } from '../schemas/closing-form.schema'
import type { CompletionPayload, Order, SeparatePreset, Unit } from '../types'
import { formatQuantity, formatVariance, portioningSummary, predictedExpiry, yieldVariance, type PortioningChoice } from '../utils'
import CompletionSummary from './CompletionSummary.vue'
import PortioningFields from './PortioningFields.vue'
import SeparatedCoverageList from './SeparatedCoverageList.vue'

const {
  order,
  busy = false,
  feedback = null,
  now = new Date(),
} = defineProps<{
  order: Order
  busy?: boolean
  /** The refusal of the last attempt. */
  feedback?: CloseFeedback | null
  /** Clock of the foreseen expiry (tests pass a fixed one). */
  now?: Date
}>()

const open = defineModel<boolean>('open', { required: true })
// The dialog only asks: the page calls the API (frontend rule §2)
const emit = defineEmits<{ confirm: [payload: CompletionPayload]; separate: [preset: SeparatePreset] }>()

const actual = ref<string | null>(null)
const modeId = ref<string | null>(null)
const kind = ref<'whole' | 'portions'>('whole')
const portionQuantity = ref<string | null>(null)
const portionUnit = ref<Unit>(order.unit)
const portionCount = ref('')
const submitted = ref(false)

// Opens empty every time; the mode starts on the first one copied (decision 53)
watch(open, (isOpen) => {
  if (!isOpen) return
  actual.value = null
  modeId.value = order.shelf_lives[0]?.conservation_mode_id ?? null
  kind.value = 'whole'
  portionQuantity.value = null
  portionUnit.value = order.unit
  portionCount.value = ''
  submitted.value = false
})

const unit = computed(() => UNIT_LABELS[order.unit])
const parsed = computed(() => completeFormSchema.safeParse({ actualQuantity: actual.value ?? undefined }))
const variance = computed(() => (parsed.value.success ? yieldVariance(parsed.value.data.actualQuantity, order.planned_quantity) : null))
/** |Δ%| above 20, compared after rounding (D2): −20,00% asks nothing. */
const deviates = computed(() => variance.value !== null && Math.abs(Number(variance.value)) > YIELD_WARNING_PERCENT)
const warning = computed(() => {
  if (!deviates.value || variance.value === null) return null
  const side = variance.value.startsWith('-') ? 'abaixo' : 'acima'
  const amount = formatDecimal(variance.value.replace(/^-/, ''), { minPlaces: 2, maxPlaces: 2 })
  return `O rendimento está ${amount}% ${side} do previsto. Confira o valor antes de concluir.`
})

// --- conservation mode ------------------------------------------------------------------------
const modeOptions = computed<SelectOption[]>(() =>
  order.shelf_lives.map((line) => ({ value: line.conservation_mode_id, label: `${line.name} (${line.temperature_range})` })),
)
const mode = computed(() => order.shelf_lives.find((line) => line.conservation_mode_id === modeId.value) ?? null)
const period = computed(() => {
  if (!mode.value) return undefined
  const { value, unit: periodUnit } = mode.value.shelf_life
  return `Prazo: ${value} ${periodUnit === 'days' ? (value === 1 ? 'dia' : 'dias') : value === 1 ? 'hora' : 'horas'}`
})

// --- portioning -------------------------------------------------------------------------------
const count = computed(() => Number(portionCount.value || '0'))
const choice = computed<PortioningChoice | null>(() => {
  if (kind.value === 'whole') return { kind: 'whole' }
  if (!portionQuantity.value || compareDecimal(portionQuantity.value, '0') <= 0 || count.value < 1) return null
  return { kind: 'portions', quantity: portionQuantity.value, unit: portionUnit.value, count: count.value }
})
const summary = computed(() => {
  const current = choice.value
  if (!current) return null
  return portioningSummary(parsed.value.success ? parsed.value.data.actualQuantity : order.planned_quantity, order.unit, current)
})
const portioningErrors = computed(() => ({
  quantity:
    feedback?.fields.portionQuantity ??
    (submitted.value && kind.value === 'portions' && !portionQuantity.value ? 'Informe a quantidade da porção.' : undefined),
  unit: feedback?.fields.portionUnit,
  count:
    feedback?.fields.portionCount ??
    (summary.value?.error ?? (submitted.value && kind.value === 'portions' && count.value < 1 ? 'Informe o número de porções.' : undefined)),
}))

// --- semi-prepared items and the foreseen expiry (V3, D1) -------------------------------------
const semiPrepared = computed(() => order.items.filter((row) => row.item.kind === 'semi_prepared'))
const shortRows = computed(() => semiPrepared.value.filter((row) => row.missing_quantity !== null && compareDecimal(row.missing_quantity, '0') > 0))
const blockReason = computed(() => {
  const [first, ...rest] = shortRows.value
  if (!first) return null
  const head = `Separe ${formatQuantity(first.missing_quantity!, first.item.unit)} de ${first.item.name}`
  return rest.length === 0 ? `${head} para concluir.` : `${head} e mais ${rest.length} para concluir.`
})
const expiry = computed(() => {
  if (!mode.value) return null
  const planned = semiPrepared.value.flatMap((row) => row.planned_lots.flatMap((line) => (line.lot ? [line.lot] : [])))
  return predictedExpiry(now, mode.value.shelf_life.hours, planned)
})

const fieldError = computed(() => {
  if (feedback?.fields.actualQuantity) return feedback.fields.actualQuantity
  if (!submitted.value || parsed.value.success) return undefined
  return parsed.value.error.issues[0]?.message
})

function confirm(): void {
  submitted.value = true
  if (!parsed.value.success || busy || blockReason.value) return
  const current = choice.value
  if (!current || summary.value?.error) return
  const payload: CompletionPayload = {
    actual_quantity: parsed.value.data.actualQuantity,
    portioning:
      current.kind === 'whole'
        ? { kind: 'whole' }
        : { kind: 'portions', portion_quantity: current.quantity, portion_unit: current.unit, portion_count: current.count },
  }
  if (modeId.value) payload.conservation_mode_id = modeId.value
  emit('confirm', payload)
}
</script>

<template>
  <!-- Frame 536-2 with the coverage of the separated (preview, V3) -->
  <BaseDialog
    v-model:open="open"
    title="Concluir produção"
    :description="`${order.recipe.name} · ${order.code}`"
    :icon="CircleCheck"
    icon-tone="success"
    size="lg"
    :dismissible="!busy"
  >
    <form class="flex flex-col gap-5" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="feedback?.alert" tone="danger" live>
        <p>{{ feedback.alert }}</p>
        <ul v-if="feedback.details.length > 0" data-part="shortages" class="mt-1 list-disc pl-5">
          <li v-for="detail in feedback.details" :key="detail">{{ detail }}</li>
        </ul>
        <RouterLink
          v-if="feedback.recipeLink"
          data-part="recipe-link"
          :to="{ name: RECIPE_ROUTE_NAME, params: { recipeId: order.recipe.id } }"
          class="mt-1 inline-block font-semibold underline"
        >
          Abrir ficha técnica
        </RouterLink>
      </BaseAlert>

      <div class="grid gap-4 sm:grid-cols-2">
        <BaseField label="Rendimento real" :hint="`Previsto: ${formatDecimal(order.planned_quantity)} ${unit}`" :error="fieldError" required>
          <BaseDecimalInput v-model="actual" :places="3" :suffix="unit" name="actualQuantity" placeholder="0" autofocus />
        </BaseField>
        <BaseField v-if="modeOptions.length > 0" label="Modo de conservação" :hint="period" :error="feedback?.fields.conservationMode">
          <BaseSelect v-model="modeId" :options="modeOptions" />
        </BaseField>
        <!-- An order from before the lots: the recipe gives the shelf life at the completion (decision 57) -->
        <p v-else data-part="no-modes" class="self-end text-xs text-text-muted">A validade vem da ficha técnica na conclusão.</p>
      </div>
      <p data-part="variance" aria-live="polite" class="-mt-3 text-xs text-text-body">
        <template v-if="variance !== null">Desvio: <strong class="font-semibold text-text">{{ formatVariance(variance) }}</strong></template>
      </p>

      <div
        v-if="warning"
        data-part="yield-warning"
        role="status"
        class="flex items-start gap-2.5 rounded-xl border border-amber-border/70 bg-amber-soft p-4 text-xs leading-relaxed text-amber"
      >
        <TriangleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p>{{ warning }}</p>
      </div>

      <div class="border-t border-divider pt-5">
        <PortioningFields
          v-model:kind="kind"
          v-model:quantity="portionQuantity"
          v-model:portion-unit="portionUnit"
          v-model:count="portionCount"
          :unit="order.unit"
          :errors="portioningErrors"
        />
      </div>

      <SeparatedCoverageList v-if="semiPrepared.length > 0" :items="semiPrepared" @separate="emit('separate', $event)" />

      <CompletionSummary v-if="summary && !summary.error" :summary="summary" :expiry="expiry" />

      <p class="text-xs text-text-muted">
        Os insumos saem do estoque e {{ order.output_item.name }} entra com o rendimento informado. A ordem não pode ser editada
        depois.
      </p>
    </form>

    <template #footer>
      <p v-if="blockReason" data-part="block-reason" class="mr-auto text-xs text-amber">{{ blockReason }}</p>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
      <BaseButton :leading-icon="CircleCheck" :loading="busy" :disabled="busy || Boolean(blockReason)" @click="confirm">
        {{ deviates ? 'Concluir mesmo assim' : 'Concluir produção' }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
