<script setup lang="ts">
import { CornerUpLeft, Info, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import {
  BaseAlert,
  BaseButton,
  BaseCheckbox,
  BaseDecimalInput,
  BaseDialog,
  BaseField,
  BaseSegmentedControl,
} from '@/shared/components'
import { addDecimal, compareDecimal, formatDecimal } from '@/shared/utils/decimal'

import { useOperators } from '../composables/useOperators'
import { useProductionApi } from '../composables/useProductionApi'
import { useLotForReturn, useReturnSeparated } from '../composables/useReturnSeparated'
import { UNIT_LABELS } from '../constants'
import type { LotPortion, OperatorIdentity, PortionReturnPayload, ReturnResult, SeparationEntry, SeparationGroup } from '../types'
import { formatQuantity, joinLabels } from '../utils'
import LotStatusBadge from './LotStatusBadge.vue'
import OperatorStep from './OperatorStep.vue'
import StepBars from './StepBars.vue'

const { group, entry } = defineProps<{ group: SeparationGroup; entry: SeparationEntry }>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ returned: [result: ReturnResult, summary: string, operator?: OperatorIdentity] }>()

// On the device the return carries the cook declared at the opening, no PIN (decisions 42 and 50)
const { device } = useProductionApi()
const operatorId = ref<string | null>(null)
const operators = useOperators(computed(() => open.value && device))
const identifying = computed(() => device && operatorId.value === null)
const declared = (): OperatorIdentity | undefined => (device && operatorId.value ? { operator_id: operatorId.value } : undefined)

type Outcome = PortionReturnPayload['outcome']

const unit = computed(() => group.item.unit)
const quantity = (value: string) => formatQuantity(value, unit.value)
const add = (a: string, b: string) => addDecimal(a, b, 3)
const subtract = (a: string, b: string) => addDecimal(a, b.startsWith('-') ? b.slice(1) : `-${b}`, 3)
const lotId = computed(() => entry.lot?.id ?? null)

// The separated portions come from the lot (the list shows only the label of the entry)
const lotQuery = useLotForReturn(lotId, open)
const lot = computed(() => lotQuery.data.value ?? null)
const separated = computed<LotPortion[]>(() => lot.value?.portions.filter((portion) => portion.status === 'separated') ?? [])

/** What a portion brings back when intact: the portion of a label; on a whole lot, the separated. */
const intactQuantity = (portion: LotPortion) => (lot.value?.portioning === 'whole' ? entry.quantity : portion.quantity)

// After a consumption the PVPS does not know which pot was used: every portion is declared (Inventory 18 D2)
const consumed = computed(() => {
  if (!lot.value) return false
  if (lot.value.portioning === 'whole') return true
  const total = separated.value.reduce((sum, portion) => add(sum, portion.quantity), '0')
  return compareDecimal(entry.quantity, total) < 0
})

const chosen = ref<Record<string, boolean>>({})
const outcomes = ref<Record<string, Outcome>>({})
const partials = ref<Record<string, string | null>>({})
const unlottedQuantity = ref<string | null>(null)
const error = ref<string | null>(null)
const totalError = ref<string | null>(null)

watch(
  [open, separated],
  ([isOpen, portions], previous) => {
    if (!isOpen) return
    if (!previous?.[0]) operatorId.value = null
    error.value = null
    totalError.value = null
    unlottedQuantity.value = entry.quantity
    chosen.value = Object.fromEntries(portions.map((portion) => [portion.id, true]))
    outcomes.value = Object.fromEntries(portions.map((portion) => [portion.id, 'intact' as Outcome]))
    partials.value = {}
  },
  { immediate: true },
)

const OUTCOME_OPTIONS = [
  { value: 'intact', label: 'Intacta' },
  { value: 'partial', label: 'Usada em parte' },
  { value: 'used', label: 'Usada' },
]

/** What comes back, portion by portion (the parts of the check "2 L + 0,5 L = 2,5 L"). */
const parts = computed(() =>
  separated.value.flatMap((portion) => {
    const outcome = outcomes.value[portion.id]
    if (outcome === 'intact') return [intactQuantity(portion)]
    if (outcome === 'partial' && partials.value[portion.id]) return [partials.value[portion.id]!]
    return []
  }),
)
const returnedTotal = computed(() => parts.value.reduce((sum, part) => add(sum, part), '0'))
const checkLine = computed(() => `${parts.value.map(quantity).join(' + ') || quantity('0')} = ${quantity(returnedTotal.value)}`)
const totalMatches = computed(() => compareDecimal(returnedTotal.value, entry.quantity) === 0)

/** How much leaves the separated with this return: the coverage warning (D2). */
const leaving = computed(() => {
  if (!entry.lot) return unlottedQuantity.value ?? '0'
  if (consumed.value) return entry.quantity
  return separated.value.filter((portion) => chosen.value[portion.id]).reduce((sum, portion) => add(sum, portion.quantity), '0')
})
const coverage = computed(() => {
  if (entry.status === 'expired' || group.requested_by.length === 0) return null
  const remaining = subtract(group.separated_valid, leaving.value)
  const after = compareDecimal(remaining, '0') > 0 ? remaining : '0'
  if (compareDecimal(after, group.requested) >= 0) return null
  const short = subtract(group.requested, after)
  const orders = joinLabels(group.requested_by)
  return {
    title: `${orders} ${group.requested_by.length === 1 ? 'ficará' : 'ficarão'} sem cobertura.`,
    body: `Depois de devolver, ${group.item.name} fica com ${quantity(after)} separados para ${quantity(group.requested)} pedidos: faltarão ${quantity(short)}. A devolução não é bloqueada.`,
  }
})

const leftovers = computed(() =>
  consumed.value
    ? separated.value.filter((portion) => outcomes.value[portion.id] === 'partial' && partials.value[portion.id])
    : [],
)

const { returnSeparated, pending } = useReturnSeparated()

async function submit(): Promise<void> {
  error.value = null
  totalError.value = null
  let payload
  if (!entry.lot) {
    if (!unlottedQuantity.value || compareDecimal(unlottedQuantity.value, entry.quantity) > 0) {
      totalError.value = `Há ${quantity(entry.quantity)} separados sem lote.`
      return
    }
    payload = { item_id: group.item.id, quantity: unlottedQuantity.value }
  } else if (consumed.value) {
    if (!totalMatches.value) {
      totalError.value = `A devolução soma ${quantity(returnedTotal.value)}, mas há ${quantity(entry.quantity)} separados deste lote.`
      return
    }
    payload = {
      lot_id: entry.lot.id,
      portions: separated.value.map((portion) => {
        const outcome = outcomes.value[portion.id] ?? 'intact'
        return outcome === 'partial'
          ? { portion_id: portion.id, outcome, quantity: partials.value[portion.id] ?? '0' }
          : { portion_id: portion.id, outcome }
      }),
    }
  } else {
    const portions = separated.value.filter((portion) => chosen.value[portion.id])
    if (portions.length === 0) {
      totalError.value = 'Escolha ao menos uma porção.'
      return
    }
    payload = { lot_id: entry.lot.id, portions: portions.map((portion) => ({ portion_id: portion.id, outcome: 'intact' as const })) }
  }
  const operator = declared()
  const outcome = await returnSeparated(payload, operator)
  if ('error' in outcome) {
    if (outcome.error.code === 'RETURN_TOTAL_MISMATCH' || outcome.error.code === 'INSUFFICIENT_STORED_STOCK') totalError.value = outcome.error.message
    else error.value = outcome.error.message
    return
  }
  const returned = entry.lot ? (consumed.value ? returnedTotal.value : leaving.value) : unlottedQuantity.value!
  const lotPart = entry.lot ? ` do lote ${entry.lot.code}` : ' sem lote'
  emit('returned', outcome.result, `Devolvido ao estoque: ${quantity(returned)}${lotPart}.`, operator)
  open.value = false
}

const leftoverNote = (portion: LotPortion) =>
  `A ${portion.label} ganha etiqueta nova: "Sobra da ${portion.label} · ${formatDecimal(partials.value[portion.id] ?? '0')} ${UNIT_LABELS[unit.value]}".`
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="identifying ? 'Quem está devolvendo?' : 'Devolver ao estoque'"
    :description="identifying ? 'Escolha seu nome. A devolução deste diálogo fica com ele.' : `${group.item.name}${entry.lot ? ` · ${entry.lot.code}` : ' · Sem lote'}`"
    :icon="CornerUpLeft"
    icon-tone="neutral"
    size="md"
  >
    <!-- The device (Production 19): the name first, as the separation (preview 25) -->
    <StepBars v-if="device" class="mb-5" :steps="['Quem devolve', 'Devolução']" :current="identifying ? 1 : 2" />
    <OperatorStep
      v-if="identifying"
      v-model="operatorId"
      :operators="operators.operators.value"
      :load-error="operators.error.value"
      mode="declared"
      hint="Tocar no nome abre a devolução. Nenhum PIN é pedido."
      @retry="operators.reload"
    />
    <div v-else class="flex flex-col gap-5">
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>

      <div class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-surface-muted p-4">
        <div>
          <p class="text-xs text-text-muted">Separado {{ entry.lot ? 'deste lote' : 'sem lote' }} agora</p>
          <p class="text-lg font-bold text-text">{{ quantity(entry.quantity) }}</p>
        </div>
        <LotStatusBadge v-if="entry.status" :status="entry.status" />
      </div>

      <!-- "Sem lote" comes back only as a quantity, without a label (decision 80) -->
      <BaseField v-if="!entry.lot" label="Quantidade que volta" :error="totalError ?? undefined">
        <BaseDecimalInput v-model="unlottedQuantity" :places="3" :suffix="UNIT_LABELS[unit]" name="unlottedQuantity" />
      </BaseField>

      <p v-else-if="lotQuery.isPending.value" class="text-sm text-text-muted">Carregando as porções…</p>

      <!-- Before any consumption: the intact portions that go back -->
      <fieldset v-else-if="!consumed" class="flex flex-col gap-2">
        <legend class="mb-2 text-xs font-semibold tracking-wider text-text-body uppercase">Porções que voltam intactas</legend>
        <BaseCheckbox v-for="portion in separated" :key="portion.id" v-model="chosen[portion.id]" :data-portion="portion.label">
          {{ portion.label }} · {{ quantity(portion.quantity) }}
        </BaseCheckbox>
        <p v-if="totalError" data-part="total-error" class="text-sm text-danger">{{ totalError }}</p>
      </fieldset>

      <!-- After a consumption: how each portion comes back, the sum checked against the separated -->
      <fieldset v-else class="flex flex-col gap-3">
        <legend class="mb-2 flex w-full justify-between text-xs font-semibold tracking-wider text-text-body uppercase">
          Como cada porção volta
          <span class="font-normal tracking-normal normal-case text-text-muted">A soma precisa fechar {{ quantity(entry.quantity) }}</span>
        </legend>
        <div v-for="portion in separated" :key="portion.id" data-part="return-portion" class="flex flex-wrap items-center gap-3 rounded-xl border border-border p-3">
          <div class="min-w-28">
            <p class="font-semibold text-text">{{ portion.label }}</p>
            <p class="text-xs text-text-muted">{{ quantity(intactQuantity(portion)) }} na etiqueta</p>
          </div>
          <BaseSegmentedControl
            :model-value="outcomes[portion.id] ?? 'intact'"
            :options="OUTCOME_OPTIONS"
            :legend="`Como volta a ${portion.label}`"
            class="min-w-0 flex-1"
            wrap
            @update:model-value="(value) => (outcomes[portion.id] = value as Outcome)"
          />
          <BaseDecimalInput
            v-if="outcomes[portion.id] === 'partial'"
            v-model="partials[portion.id]"
            :places="3"
            :suffix="UNIT_LABELS[unit]"
            :aria-label="`Quantidade que volta da ${portion.label}`"
            class="w-28"
          />
        </div>
        <p data-part="check" :class="['text-sm', totalMatches ? 'text-success-text' : 'text-text-body']">{{ checkLine }}</p>
        <p v-if="totalError" data-part="total-error" class="text-sm text-danger">{{ totalError }}</p>
      </fieldset>

      <BaseAlert v-for="portion in leftovers" :key="portion.id" :icon="Info" data-part="leftover-note">
        <strong>{{ leftoverNote(portion) }}</strong> Mesmas datas do lote. A etiqueta antiga deixa de valer, e a sobra só pode ser
        separada de novo depois de impressa.
      </BaseAlert>

      <BaseAlert v-if="coverage" :icon="TriangleAlert" data-part="coverage-warning" class="border-amber-border! bg-amber-soft! text-amber!">
        <strong>{{ coverage.title }}</strong> {{ coverage.body }}
      </BaseAlert>
    </div>

    <template #footer>
      <p v-if="identifying" class="mr-auto text-xs text-text-muted">O nome vale até fechar este diálogo.</p>
      <BaseButton variant="secondary" size="sm" :disabled="pending" @click="open = false">Cancelar</BaseButton>
      <BaseButton v-if="!identifying" size="sm" :leading-icon="CornerUpLeft" :loading="pending" @click="submit">
        {{ leftovers.length > 0 ? 'Devolver e ver etiqueta' : 'Devolver' }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>
