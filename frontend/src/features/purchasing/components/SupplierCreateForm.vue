<script setup lang="ts">
import { Save, Truck, Users } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'

import { BaseAlert, BaseButton, BaseCard, BaseSectionHeader } from '@/shared/components'

import { SUPPLIER_FORM_FIELD_ORDER } from '../constants'
import { supplierFormDefaults, supplierFormSchema } from '../schemas/supplier-form.schema'
import type { SupplierFeedback, SupplierFormValues, VendorRowErrors } from '../types'
import { toCreatePayload } from '../utils'
import SupplierDataFields from './SupplierDataFields.vue'
import SupplierVendorsEditor from './SupplierVendorsEditor.vue'

const { isPending, submit } = defineProps<{
  isPending: boolean
  submit: (values: SupplierFormValues) => Promise<SupplierFeedback | null>
}>()

const emit = defineEmits<{ cancel: []; dirtyChange: [dirty: boolean] }>()

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const vendorsEditor = useTemplateRef<InstanceType<typeof SupplierVendorsEditor>>('vendorsEditor')

const alert = ref<string | null>(null)
const serverErrors = ref<Record<string, string | undefined>>({})

const form = useForm({
  defaultValues: structuredClone(supplierFormDefaults),
  // onChange keeps every error current; never onBlur on the form (frontend rule §4)
  validators: { onChange: supplierFormSchema, onSubmit: supplierFormSchema },
  onSubmit: async ({ value }) => {
    if (isPending) return
    alert.value = null
    serverErrors.value = {}

    const feedback = await submit(value)
    if (!feedback) return
    alert.value = feedback.alert
    serverErrors.value = feedback.fields
    if (feedback.focus) await focusField(feedback.focus)
  },
  onSubmitInvalid: async () => {
    const first = SUPPLIER_FORM_FIELD_ORDER.find((name) => form.getFieldMeta(name)?.errors.length)
    if (first === 'vendors') await vendorsEditor.value?.focusFirstInvalid()
    else if (first) await focusField(first)
  },
})

const submissionAttempts = form.useStore((state) => state.submissionAttempts)
const values = form.useStore((state) => state.values)

// "Dirty" by the normalized values against the initial ones (Purchasing 02 D5), not the library's isDirty
const dirty = computed(
  () => JSON.stringify(toCreatePayload(values.value)) !== JSON.stringify(toCreatePayload(supplierFormDefaults)),
)
watch(dirty, (value) => emit('dirtyChange', value), { immediate: true })

async function focusField(key: string): Promise<void> {
  await nextTick()
  const match = /^vendors\[(\d+)\]\.(name|phone)$/.exec(key)
  const name = match ? `vendors-${match[1]}-${match[2]}` : key
  formElement.value?.querySelector<HTMLElement>(`[name="${name}"]`)?.focus()
}

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

/** The server error wins while the field is not edited; client errors show after a blur or a submit attempt. */
function fieldError(field: FieldState, name: string): string | undefined {
  if (serverErrors.value[name]) return serverErrors.value[name]
  const { isBlurred, errors } = field.state.meta
  if (isBlurred || submissionAttempts.value > 0) {
    const first = errors[0] as { message?: string } | string | undefined
    return typeof first === 'string' ? first : first?.message
  }
  return undefined
}

function clearServerError(name: string): void {
  if (serverErrors.value[name]) serverErrors.value = { ...serverErrors.value, [name]: undefined }
}

/** 'vendors[i].name|phone' of the server → errors by line for the editor. */
const vendorServerErrors = computed<VendorRowErrors>(() => {
  const rows: VendorRowErrors = []
  for (const [key, message] of Object.entries(serverErrors.value)) {
    const match = /^vendors\[(\d+)\]\.(name|phone)$/.exec(key)
    if (match && message) (rows[Number(match[1])] ??= {})[match[2] as 'name' | 'phone'] = message
  }
  return rows
})
</script>

<template>
  <form ref="formElement" novalidate aria-labelledby="supplier-create-title" class="flex flex-col gap-6" @submit.prevent="form.handleSubmit()">
    <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

    <BaseCard size="lg" as="section">
      <div class="flex flex-col gap-4">
        <BaseSectionHeader title="Dados do fornecedor" description="Nome e observações para a equipe." :icon="Truck" />
        <form.Field name="name">
          <template #default="{ field: nameField }">
            <form.Field name="description">
              <template #default="{ field: descriptionField }">
                <SupplierDataFields
                  :name="nameField.state.value"
                  :description="descriptionField.state.value"
                  :name-error="fieldError(nameField, 'name')"
                  :description-error="fieldError(descriptionField, 'description')"
                  :disabled="isPending"
                  @update:name="nameField.handleChange($event)"
                  @update:description="descriptionField.handleChange($event)"
                  @edit-name="clearServerError('name')"
                  @edit-description="clearServerError('description')"
                  @blur-name="nameField.handleBlur"
                  @blur-description="descriptionField.handleBlur"
                />
              </template>
            </form.Field>
          </template>
        </form.Field>
      </div>
    </BaseCard>

    <BaseCard size="lg" as="section">
      <div class="flex flex-col gap-4">
        <BaseSectionHeader title="Vendedores" description="O vendedor principal aparece na lista de fornecedores." :icon="Users" />
        <BaseAlert v-if="serverErrors.vendors" tone="danger" live>{{ serverErrors.vendors }}</BaseAlert>
        <form.Field name="vendors">
          <template #default="{ field }">
            <SupplierVendorsEditor
              ref="vendorsEditor"
              :vendors="field.state.value"
              :errors="vendorServerErrors"
              :show-errors="submissionAttempts > 0"
              :disabled="isPending"
              @update:vendors="field.handleChange($event); clearServerError('vendors')"
            />
          </template>
        </form.Field>
      </div>
    </BaseCard>

    <BaseAlert tone="info" title="Insumos e preços">
      Depois de cadastrar, você vincula os insumos que este fornecedor vende e informa o preço de cada um.
    </BaseAlert>

    <BaseCard size="lg" as="section">
      <div class="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
        <BaseButton variant="secondary" size="sm" class="w-full sm:w-auto" :disabled="isPending" @click="emit('cancel')">Cancelar</BaseButton>
        <BaseButton type="submit" size="sm" class="w-full sm:w-auto" :leading-icon="Save" :loading="isPending">Cadastrar fornecedor</BaseButton>
      </div>
    </BaseCard>
  </form>
</template>
