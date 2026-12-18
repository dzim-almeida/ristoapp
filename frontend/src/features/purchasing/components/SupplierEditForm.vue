<script setup lang="ts">
import { Truck, Users } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'

import { BaseAlert, BaseButton, BaseCard, BaseSectionHeader } from '@/shared/components'

import { useSupplierEditForm, type EditSubmission } from '../composables/useSupplierEditForm'
import { SUPPLIER_FORM_FIELD_ORDER } from '../constants'
import type { SaveFeedback, Supplier, VendorRowErrors } from '../types'
import SupplierDataFields from './SupplierDataFields.vue'
import SupplierItemsSection from './SupplierItemsSection.vue'
import SupplierSaveBar from './SupplierSaveBar.vue'
import SupplierStatusField from './SupplierStatusField.vue'
import SupplierVendorsEditor from './SupplierVendorsEditor.vue'

const { supplier, feedback = null, saving = false } = defineProps<{
  /** The snapshot the form starts from (and restarts from, through `reseed`). */
  supplier: Supplier
  feedback?: SaveFeedback | null
  saving?: boolean
}>()

const emit = defineEmits<{
  /** Valid and dirty: the view asks about the inactivation and saves. */
  submit: [submission: EditSubmission]
  discard: []
  reload: []
  dirtyChange: [dirty: boolean]
}>()

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const vendorsEditor = useTemplateRef<InstanceType<typeof SupplierVendorsEditor>>('vendorsEditor')
const serverErrors = ref<Record<string, string | undefined>>({})

const { form, baseline, pending, values, submissionAttempts, changeCount, isDirty, reseed, discard } = useSupplierEditForm(
  supplier,
  (submission) => {
    if (changeCount.value === 0) return
    // The save would inactivate and link together: the backend refuses it, so it does not even leave (D6)
    if (!submission.values.is_active && submission.items?.link.length) {
      serverErrors.value = {
        ...serverErrors.value,
        is_active: 'Fornecedor inativo não aceita novos vínculos. Reative-o ou remova os insumos novos.',
      }
      return
    }
    emit('submit', submission)
  },
  async () => {
    const first = SUPPLIER_FORM_FIELD_ORDER.find((name) => form.getFieldMeta(name)?.errors.length)
    if (first === 'vendors') await vendorsEditor.value?.focusFirstInvalid()
    else if (first) await focusField(first)
  },
)

watch(isDirty, (value) => emit('dirtyChange', value), { immediate: true })

// The answer of the server: it shows until the user edits that field
watch(
  () => feedback,
  async (next) => {
    serverErrors.value = { ...(next?.fields ?? {}) }
    if (next?.focus) await focusField(next.focus)
  },
  { immediate: true },
)

async function focusField(key: string): Promise<void> {
  await nextTick()
  const match = /^vendors\[(\d+)\]\.(name|phone)$/.exec(key)
  const name = match ? `vendors-${match[1]}-${match[2]}` : key
  formElement.value?.querySelector<HTMLElement>(`[name="${name}"]`)?.focus()
}

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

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

const vendorServerErrors = computed<VendorRowErrors>(() => {
  const rows: VendorRowErrors = []
  for (const [key, message] of Object.entries(serverErrors.value)) {
    const match = /^vendors\[(\d+)\]\.(name|phone)$/.exec(key)
    if (match && message) (rows[Number(match[1])] ??= {})[match[2] as 'name' | 'phone'] = message
  }
  return rows
})

defineExpose({ reseed, discard, baseline, isDirty })
</script>

<template>
  <form ref="formElement" novalidate aria-labelledby="supplier-edit-title" class="flex flex-col gap-6" @submit.prevent="form.handleSubmit()">
    <BaseAlert v-if="feedback?.alert" tone="danger" live>
      <div class="flex flex-wrap items-center gap-3">
        <span>{{ feedback.alert }}</span>
        <BaseButton v-if="feedback.stale" type="button" variant="secondary" size="sm" @click="emit('reload')">
          Recarregar e descartar minhas alterações
        </BaseButton>
      </div>
    </BaseAlert>

    <BaseCard size="lg" as="section">
      <div class="flex flex-col gap-4">
        <BaseSectionHeader title="Dados do fornecedor" description="Nome, observações e situação." :icon="Truck" />
        <form.Field name="name">
          <template #default="{ field: nameField }">
            <form.Field name="description">
              <template #default="{ field: descriptionField }">
                <form.Field name="is_active">
                  <template #default="{ field: activeField }">
                    <SupplierDataFields
                      :name="nameField.state.value"
                      :description="descriptionField.state.value"
                      :name-error="fieldError(nameField, 'name')"
                      :description-error="fieldError(descriptionField, 'description')"
                      :disabled="saving"
                      @update:name="nameField.handleChange($event)"
                      @update:description="descriptionField.handleChange($event)"
                      @edit-name="clearServerError('name')"
                      @edit-description="clearServerError('description')"
                      @blur-name="nameField.handleBlur"
                      @blur-description="descriptionField.handleBlur"
                    >
                      <template #extra>
                        <SupplierStatusField
                          :is-active="activeField.state.value"
                          :error="serverErrors.is_active"
                          :disabled="saving"
                          @update:is-active="activeField.handleChange($event); clearServerError('is_active')"
                        />
                      </template>
                    </SupplierDataFields>
                  </template>
                </form.Field>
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
              :disabled="saving"
              @update:vendors="field.handleChange($event); clearServerError('vendors')"
            />
          </template>
        </form.Field>
      </div>
    </BaseCard>

    <SupplierItemsSection
      :supplier-id="supplier.id"
      :item-count="supplier.item_count"
      :supplier-active="values.is_active"
      :pending="pending"
      :errors="feedback?.itemErrors ?? {}"
    />

    <SupplierSaveBar :change-count="changeCount" :saving="saving" @discard="emit('discard')" @save="form.handleSubmit()" />
  </form>
</template>
