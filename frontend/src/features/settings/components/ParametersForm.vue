<script setup lang="ts">
import { ClipboardList, Clock, History, Lock, Receipt, SlidersHorizontal } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { nextTick, ref, useTemplateRef } from 'vue'

import {
  BaseAlert,
  BaseButton,
  BaseCard,
  BaseDecimalInput,
  BaseField,
  BaseInput,
  BaseSectionHeader,
  BaseTextarea,
} from '@/shared/components'

import type { ParametersFeedback } from '../composables/useParameters'
import { parametersFormSchema, type ParametersFormValues } from '../schemas/parameters.schema'
import type { Parameters } from '../types'

const props = defineProps<{
  parameters: Parameters
  pending: boolean
  submit: (values: ParametersFormValues) => Promise<ParametersFeedback | null>
}>()

const emit = defineEmits<{ history: [] }>()

type FieldName = keyof ParametersFormValues
type DecimalName = 'cmvProfitableBelow' | 'cmvAlertAbove' | 'marginTargetAbove' | 'marginCriticalBelow'
const FIELD_ORDER: FieldName[] = [
  'cmvProfitableBelow', 'cmvAlertAbove', 'marginTargetAbove', 'marginCriticalBelow',
  'defaultMarkup', 'criticalStockPercent', 'expiringSoonHours', 'reason',
]

/** The four limits of the "Metas de CMV e margem" card, in the Figma order. */
const GOALS: { name: DecimalName; label: string }[] = [
  { name: 'cmvProfitableBelow', label: 'CMV rentável abaixo de' },
  { name: 'cmvAlertAbove', label: 'Alerta de CMV acima de' },
  { name: 'marginTargetAbove', label: 'Meta de margem acima de' },
  { name: 'marginCriticalBelow', label: 'Alerta de margem abaixo de' },
]

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const alert = ref<string | null>(null)
const serverErrors = ref<ParametersFeedback['fields']>({})

const form = useForm({
  defaultValues: {
    cmvProfitableBelow: props.parameters.cmv_profitable_below,
    cmvAlertAbove: props.parameters.cmv_alert_above,
    marginTargetAbove: props.parameters.margin_target_above,
    marginCriticalBelow: props.parameters.margin_critical_below,
    defaultMarkup: props.parameters.default_markup,
    criticalStockPercent: String(props.parameters.critical_stock_percent),
    expiringSoonHours: String(props.parameters.expiring_soon_hours),
    reason: '',
  } satisfies ParametersFormValues,
  validators: { onChange: parametersFormSchema, onSubmit: parametersFormSchema },
  onSubmit: async ({ value }) => {
    if (props.pending) return
    alert.value = null
    serverErrors.value = {}
    const feedback = await props.submit(value)
    if (!feedback) {
      form.setFieldValue('reason', '')
      return
    }
    alert.value = feedback.alert
    serverErrors.value = feedback.fields
    const first = FIELD_ORDER.find((name) => feedback.fields[name])
    if (first) focusField(first)
  },
  onSubmitInvalid: () => {
    const first = FIELD_ORDER.find((name) => form.getFieldMeta(name)?.errors.length)
    if (first) focusField(first)
  },
})

const submissionAttempts = form.useStore((state) => state.submissionAttempts)

async function focusField(name: FieldName): Promise<void> {
  await nextTick()
  formElement.value?.querySelector<HTMLElement>(`[name="${name}"]`)?.focus()
}

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

function fieldError(field: FieldState, name: FieldName): string | undefined {
  if (serverErrors.value[name]) return serverErrors.value[name]
  const { isBlurred, errors } = field.state.meta
  if (isBlurred || submissionAttempts.value > 0) {
    const first = errors[0] as { message?: string } | string | undefined
    return typeof first === 'string' ? first : first?.message
  }
  return undefined
}

function onFieldInput(field: { handleChange: (value: string) => void }, name: FieldName, value: string | null): void {
  field.handleChange(value ?? '')
  if (serverErrors.value[name]) serverErrors.value = { ...serverErrors.value, [name]: undefined }
}

/** Integer fields: only digits. */
const digits = (value: string | undefined) => (value ?? '').replace(/\D/g, '')
</script>

<template>
  <form ref="formElement" novalidate aria-label="Parâmetros Operacionais" class="flex flex-col gap-6" @submit.prevent="form.handleSubmit()">
    <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

    <BaseCard>
      <div class="flex flex-col gap-5">
        <BaseSectionHeader title="Metas de CMV e margem" description="Defina os limites exibidos nos indicadores do restaurante." :icon="SlidersHorizontal" />
        <div class="grid gap-5 sm:grid-cols-2">
          <form.Field v-for="goal in GOALS" :key="goal.name" :name="goal.name">
            <template #default="{ field }">
              <BaseField :label="goal.label" :error="fieldError(field, goal.name)" required>
                <BaseDecimalInput
                  :model-value="field.state.value"
                  :name="goal.name"
                  :places="2"
                  suffix="%"
                  @update:model-value="onFieldInput(field, goal.name, $event)"
                  @blur="field.handleBlur"
                />
              </BaseField>
            </template>
          </form.Field>
        </div>
      </div>
    </BaseCard>

    <BaseCard>
      <div class="flex flex-col gap-5">
        <BaseSectionHeader
          title="Markup padrão"
          description="Usado apenas nas novas fichas técnicas. As fichas existentes mantêm o valor registrado."
          :icon="Receipt"
        />
        <div class="grid gap-5 sm:grid-cols-2">
          <form.Field name="defaultMarkup">
            <template #default="{ field }">
              <BaseField label="Markup para novas fichas" hint="Padrão atual: 2,80." :error="fieldError(field, 'defaultMarkup')" required>
                <BaseDecimalInput
                  :model-value="field.state.value"
                  name="defaultMarkup"
                  :places="2"
                  fixed
                  @update:model-value="onFieldInput(field, 'defaultMarkup', $event)"
                  @blur="field.handleBlur"
                />
              </BaseField>
            </template>
          </form.Field>
        </div>
      </div>
    </BaseCard>

    <BaseCard>
      <div class="flex flex-col gap-5">
        <BaseSectionHeader
          title="Estoque crítico"
          description="Quando o saldo de um insumo cai abaixo deste percentual do estoque mínimo, ele passa de &quot;abaixo do mínimo&quot; para &quot;crítico&quot;."
          :icon="ClipboardList"
        />
        <div class="grid gap-5 sm:grid-cols-2">
          <form.Field name="criticalStockPercent">
            <template #default="{ field }">
              <BaseField
                label="Crítico abaixo de"
                hint="Percentual do estoque mínimo. Padrão atual: 50%."
                :error="fieldError(field, 'criticalStockPercent')"
                required
              >
                <BaseInput
                  :model-value="field.state.value"
                  name="criticalStockPercent"
                  inputmode="numeric"
                  trailing-space="wide"
                  @update:model-value="onFieldInput(field, 'criticalStockPercent', digits($event))"
                  @blur="field.handleBlur"
                >
                  <template #trailing><span class="pr-3.5 text-sm text-text-muted" aria-hidden="true">% do mínimo</span></template>
                </BaseInput>
              </BaseField>
            </template>
          </form.Field>
        </div>
      </div>
    </BaseCard>

    <BaseCard>
      <div class="flex flex-col gap-5">
        <BaseSectionHeader
          title="Validade dos lotes"
          description="Prazo para o lote aparecer como &quot;Vence em breve&quot; no estoque e nos alertas. Vale para todos os lotes."
          :icon="Clock"
        />
        <div class="grid gap-5 sm:grid-cols-2">
          <form.Field name="expiringSoonHours">
            <template #default="{ field }">
              <BaseField label="Vence em breve" :error="fieldError(field, 'expiringSoonHours')" required>
                <BaseInput
                  :model-value="field.state.value"
                  name="expiringSoonHours"
                  inputmode="numeric"
                  trailing-space="wide"
                  @update:model-value="onFieldInput(field, 'expiringSoonHours', digits($event))"
                  @blur="field.handleBlur"
                >
                  <template #trailing><span class="pr-3.5 text-sm text-text-muted" aria-hidden="true">horas</span></template>
                </BaseInput>
              </BaseField>
            </template>
          </form.Field>
          <!-- "Vencido" stays fixed (decision 39) -->
          <BaseField label="Vencido">
            <BaseInput model-value="Após a validade" name="expired" readonly>
              <template #trailing><Lock class="mr-3.5 size-4 text-text-muted" aria-hidden="true" /></template>
            </BaseInput>
          </BaseField>
        </div>

        <form.Field name="reason">
          <template #default="{ field }">
            <BaseField
              label="Motivo da alteração (opcional)"
              hint="Fica registrado no histórico junto com o valor anterior e o novo."
              :error="fieldError(field, 'reason')"
            >
              <BaseTextarea
                :model-value="field.state.value"
                name="reason"
                :rows="2"
                :maxlength="300"
                placeholder="Ex.: reajuste de fornecedores em dezembro"
                @update:model-value="onFieldInput(field, 'reason', $event ?? '')"
                @blur="field.handleBlur"
              />
            </BaseField>
          </template>
        </form.Field>

        <div class="flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
          <BaseButton variant="secondary" :leading-icon="History" @click="emit('history')">Histórico de auditoria</BaseButton>
          <BaseButton type="submit" :loading="pending">Salvar alterações</BaseButton>
        </div>
      </div>
    </BaseCard>
  </form>
</template>
