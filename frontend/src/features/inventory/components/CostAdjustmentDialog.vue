<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDecimalInput, BaseDialog, BaseField, BaseSelect, BaseTextarea } from '@/shared/components'
import { compareDecimal, formatDecimal, formatMoney, multiplyDecimal } from '@/shared/utils/decimal'

import { COST_ADJUSTMENT_NOTE, COST_ADJUSTMENT_NO_STOCK, COST_ADJUSTMENT_REASON_MAX, UNIT_LABELS, UNIT_OPTIONS, UNIT_TO_BASE } from '../constants'
import type { CostAdjustmentResult } from '../composables/useCostAdjustment'
import { costAdjustmentFormSchema, parseCostAdjustment, type CostAdjustmentPayload } from '../schemas/cost-adjustment.schema'
import type { Item, Unit } from '../types'
import { convertUnitCost, costUnit } from '../utils'

const { item, submit, busy = false } = defineProps<{
  item: Item
  /** Saves the adjustment: the dialog stays open on an error. */
  submit: (body: CostAdjustmentPayload) => Promise<CostAdjustmentResult>
  busy?: boolean
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ done: [outcome: { notice: string; tone: 'success' | 'danger' } | null] }>()

const unitCost = ref<string | null>(null)
// What the cost is per. The typed number stays when it changes: only its meaning does
const unit = ref<Unit>(costUnit(item.unit))
const reason = ref('')
const errors = ref<{ unitCost?: string; unit?: string; reason?: string }>({})
const alert = ref<string | null>(null)

// Opening again starts empty, without the old errors
watch(open, (isOpen) => {
  if (!isOpen) return
  unitCost.value = null
  unit.value = costUnit(item.unit)
  reason.value = ''
  errors.value = {}
  alert.value = null
}, { immediate: true })

const unitOptions = computed(() => UNIT_OPTIONS.filter(({ value }) => UNIT_TO_BASE[value].base === UNIT_TO_BASE[item.unit].base))
const unitLabel = computed(() => UNIT_LABELS[unit.value])
// The cost per reference unit, as the field below asks it
const perUnit = (cost: string) => `R$ ${formatDecimal(cost, { minPlaces: 2, maxPlaces: 7 })} / ${unitLabel.value}`
const currentCost = computed(() => (item.average_cost === null ? 'Sem custo' : perUnit(convertUnitCost(item.average_cost, item.unit, unit.value))))

const hasStock = computed(() => compareDecimal(item.stock, '0') > 0)
// Stock × cost, the account of the API (D2); shown only with a valid cost
const preview = computed(() => {
  const cost = costAdjustmentFormSchema.shape.unitCost.safeParse(unitCost.value)
  if (!cost.success || cost.data === null) return null
  return { before: formatMoney(item.stock_value ?? '0'), after: formatMoney(multiplyDecimal(item.stock, convertUnitCost(cost.data, unit.value, item.unit), 2)) }
})

async function confirm(): Promise<void> {
  if (busy) return
  alert.value = null
  const parsed = parseCostAdjustment({ unitCost: unitCost.value, reason: reason.value }, unit.value)
  if ('errors' in parsed) {
    errors.value = parsed.errors
    return
  }
  // Per g or ml the 4 places of average_cost hide digits of the real cost: the API compares it then
  const isExact = costUnit(item.unit) === item.unit
  const typed = convertUnitCost(parsed.payload.unit_cost, unit.value, item.unit)
  if (isExact && item.average_cost !== null && compareDecimal(typed, item.average_cost) === 0) {
    emit('done', { notice: 'O custo médio já era esse.', tone: 'success' })
    open.value = false
    return
  }
  const result = await submit(parsed.payload)
  if ('outcome' in result) {
    emit('done', result.outcome)
    open.value = false
  } else if ('fields' in result) {
    errors.value = result.fields
  } else {
    alert.value = result.error
  }
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Ajustar custo médio" :description="item.name" size="sm">
    <form class="flex flex-col gap-4" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>
      <p data-part="current-cost" class="text-sm text-text-body">
        Custo médio atual: <strong class="font-semibold text-text">{{ currentCost }}</strong>
      </p>
      <BaseField label="Unidade de referência" :error="errors.unit">
        <BaseSelect
          :model-value="unit"
          :options="unitOptions"
          :disabled="busy || unitOptions.length === 1"
          @update:model-value="(value) => { unit = value as Unit; errors.unit = undefined }"
        />
      </BaseField>
      <BaseField :label="`Custo médio novo por ${unitLabel}`" :error="errors.unitCost">
        <BaseDecimalInput
          v-model="unitCost"
          name="unit_cost"
          :places="4"
          suffix="R$"
          align-end
          placeholder="0,00"
          @update:model-value="errors.unitCost = undefined"
        />
      </BaseField>
      <BaseField label="Motivo" :error="errors.reason">
        <BaseTextarea
          v-model="reason"
          name="reason"
          :rows="3"
          counter
          :maxlength="COST_ADJUSTMENT_REASON_MAX"
          @update:model-value="errors.reason = undefined"
        />
      </BaseField>
      <p v-if="preview && hasStock" data-part="preview" class="rounded-xl border border-border bg-surface-muted p-3 text-sm text-text">
        Valor do estoque: {{ preview.before }} → <strong class="font-semibold">{{ preview.after }}</strong>
      </p>
      <p v-else-if="preview" data-part="preview" class="rounded-xl border border-border bg-surface-muted p-3 text-sm text-text-body">
        {{ COST_ADJUSTMENT_NO_STOCK }}
      </p>
      <p data-part="note" class="text-2xs text-text-muted">{{ COST_ADJUSTMENT_NOTE }}</p>
      <!-- Enter in the field submits the form -->
      <button type="submit" class="sr-only" tabindex="-1" aria-hidden="true">Ajustar custo</button>
    </form>
    <template #footer>
      <BaseButton variant="secondary" size="sm" :disabled="busy" @click="open = false">Cancelar</BaseButton>
      <BaseButton size="sm" :loading="busy" @click="confirm">Ajustar custo</BaseButton>
    </template>
  </BaseDialog>
</template>
