<script setup lang="ts">
import { History, Lock, MapPin, Store } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, ref, useTemplateRef } from 'vue'

import {
  BaseAlert,
  BaseBadge,
  BaseButton,
  BaseCard,
  BaseField,
  BaseInput,
  BaseSectionHeader,
  BaseSelect,
  BaseTextarea,
} from '@/shared/components'
import { formatPhone, PHONE_MASK } from '@/shared/utils/phone'

import type { CompanyFeedback } from '../composables/useCompany'
import { STATES, ZIP_CODE_MASK } from '../constants'
import { companyFormSchema, type CompanyFormValues } from '../schemas/company.schema'
import type { Company } from '../types'

const props = defineProps<{
  company: Company
  pending: boolean
  submit: (values: CompanyFormValues) => Promise<CompanyFeedback | null>
}>()

const emit = defineEmits<{ history: [] }>()

type FieldName = keyof CompanyFormValues
const FIELD_ORDER: FieldName[] = [
  'corporateName', 'tradeName', 'phone', 'zipCode', 'street', 'number', 'complement', 'district', 'city', 'state', 'reason',
]

const STATE_OPTIONS = STATES.map((state) => ({ value: state, label: state }))

/** "12345678000190" as "12.345.678/0001-90" (alphanumeric CNPJ too). */
const cnpjText = computed(() => {
  const value = props.company.cnpj
  if (!value || value.length !== 14) return value ?? '—'
  return `${value.slice(0, 2)}.${value.slice(2, 5)}.${value.slice(5, 8)}/${value.slice(8, 12)}-${value.slice(12)}`
})

function initialValues(company: Company): CompanyFormValues {
  const address = company.address
  return {
    corporateName: company.corporate_name,
    tradeName: company.trade_name ?? '',
    phone: company.phone ? formatPhone(company.phone) : '',
    zipCode: address ? `${address.zip_code.slice(0, 5)}-${address.zip_code.slice(5)}` : '',
    street: address?.street ?? '',
    number: address?.number ?? '',
    complement: address?.complement ?? '',
    district: address?.district ?? '',
    city: address?.city ?? '',
    state: address?.state ?? null,
    reason: '',
  }
}

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const alert = ref<string | null>(null)
const serverErrors = ref<CompanyFeedback['fields']>({})

const form = useForm({
  defaultValues: initialValues(props.company),
  validators: { onChange: companyFormSchema, onSubmit: companyFormSchema },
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

function onFieldInput<V>(field: { handleChange: (value: V) => void }, name: FieldName, value: V): void {
  field.handleChange(value)
  if (serverErrors.value[name]) serverErrors.value = { ...serverErrors.value, [name]: undefined }
}

/** Text fields of the address, in screen order (the UF is a select). */
const ADDRESS_TEXT: { name: 'zipCode' | 'street' | 'number' | 'complement' | 'district' | 'city'; label: string; hint?: string }[] = [
  { name: 'zipCode', label: 'CEP' },
  { name: 'street', label: 'Logradouro' },
  { name: 'number', label: 'Número' },
  { name: 'complement', label: 'Complemento', hint: 'Opcional' },
  { name: 'district', label: 'Bairro' },
  { name: 'city', label: 'Cidade' },
]
</script>

<template>
  <form ref="formElement" novalidate aria-label="Dados da Empresa" class="flex flex-col gap-6" @submit.prevent="form.handleSubmit()">
    <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

    <BaseCard>
      <div class="flex flex-col gap-5">
        <BaseSectionHeader title="Identificação da empresa" description="Dados cadastrados para a operação do restaurante." :icon="Store" />
        <div class="grid gap-5 sm:grid-cols-2">
          <div class="flex flex-col gap-1.5">
            <BaseField label="CNPJ">
              <BaseInput :model-value="cnpjText" name="cnpj" readonly monospace aria-describedby="cnpj-help">
                <template #trailing><Lock class="mr-3.5 size-4 text-text-muted" aria-hidden="true" /></template>
              </BaseInput>
              <template #action><BaseBadge data-part="support-only">Somente suporte</BaseBadge></template>
            </BaseField>
            <!-- Decision 10: only the support changes the CNPJ -->
            <p id="cnpj-help" class="text-xs text-text-muted">Alteração realizada apenas pelo suporte.</p>
          </div>

          <form.Field name="corporateName">
            <template #default="{ field }">
              <BaseField label="Razão Social" hint="Obrigatória. Até 200 caracteres." :error="fieldError(field, 'corporateName')" required>
                <BaseInput
                  :model-value="field.state.value"
                  name="corporateName"
                  autocomplete="organization"
                  @update:model-value="onFieldInput(field, 'corporateName', $event ?? '')"
                  @blur="field.handleBlur"
                />
              </BaseField>
            </template>
          </form.Field>

          <form.Field name="tradeName">
            <template #default="{ field }">
              <div class="flex flex-col gap-1.5">
                <BaseField label="Nome Fantasia" hint="Opcional" :error="fieldError(field, 'tradeName')">
                  <BaseInput
                    :model-value="field.state.value"
                    name="tradeName"
                    aria-describedby="trade-name-help"
                    @update:model-value="onFieldInput(field, 'tradeName', $event ?? '')"
                    @blur="field.handleBlur"
                  />
                </BaseField>
                <!-- Long help: under the field, as in the Figma, so the label keeps its line -->
                <p id="trade-name-help" class="text-xs text-text-muted">Até 150 caracteres. Se ficar vazio, exibiremos a Razão Social.</p>
              </div>
            </template>
          </form.Field>

          <form.Field name="phone">
            <template #default="{ field }">
              <BaseField label="Telefone comercial" hint="Opcional" :error="fieldError(field, 'phone')">
                <BaseInput
                  :model-value="field.state.value"
                  name="phone"
                  type="tel"
                  inputmode="tel"
                  placeholder="(11) 3456-7890"
                  :mask="PHONE_MASK"
                  @update:model-value="onFieldInput(field, 'phone', $event ?? '')"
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
        <BaseSectionHeader title="Endereço" description="Endereço do restaurante, usado nos documentos e no cadastro." :icon="MapPin" />
        <div class="grid gap-5 sm:grid-cols-2">
          <form.Field v-for="item in ADDRESS_TEXT" :key="item.name" :name="item.name">
            <template #default="{ field }">
              <BaseField :label="item.label" :hint="item.hint" :error="fieldError(field, item.name)">
                <BaseInput
                  :model-value="field.state.value"
                  :name="item.name"
                  :inputmode="item.name === 'zipCode' ? 'numeric' : undefined"
                  :mask="item.name === 'zipCode' ? ZIP_CODE_MASK : undefined"
                  :placeholder="item.name === 'complement' ? 'Opcional' : undefined"
                  @update:model-value="onFieldInput(field, item.name, $event ?? '')"
                  @blur="field.handleBlur"
                />
              </BaseField>
            </template>
          </form.Field>

          <form.Field name="state">
            <template #default="{ field }">
              <BaseField label="UF" :error="fieldError(field, 'state')">
                <BaseSelect
                  :model-value="field.state.value"
                  :options="STATE_OPTIONS"
                  name="state"
                  placeholder="Selecione"
                  @update:model-value="onFieldInput(field, 'state', $event)"
                />
              </BaseField>
            </template>
          </form.Field>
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
                placeholder="Ex.: mudança de endereço"
                @update:model-value="onFieldInput(field, 'reason', $event ?? '')"
                @blur="field.handleBlur"
              />
            </BaseField>
          </template>
        </form.Field>

        <div class="flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
          <BaseButton variant="secondary" :leading-icon="History" @click="emit('history')">Histórico de alterações</BaseButton>
          <BaseButton type="submit" :loading="pending">Salvar alterações</BaseButton>
        </div>
      </div>
    </BaseCard>
  </form>
</template>
