<script setup lang="ts">
import { Pencil, Phone, UserRound } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseInput } from '@/shared/components'
import { formatPhone, PHONE_MASK } from '@/shared/utils/phone'

import { memberProfileFormSchema, type MemberProfileFormValues } from '../schemas/profile.schema'
import type { TeamMember } from '../types'

const { member, errors, error = null, pending } = defineProps<{
  /** The member being edited; the dialog is open while there is one. */
  member: TeamMember | null
  /** Field errors of the API (422). */
  errors: Partial<Record<keyof MemberProfileFormValues, string>>
  /** General error (network, 5xx). */
  error?: string | null
  pending: boolean
}>()

const open = defineModel<boolean>('open', { required: true })

const emit = defineEmits<{ save: [values: MemberProfileFormValues] }>()

type FieldName = keyof MemberProfileFormValues

const FORM_ID = 'edit-member-form'
const submitted = ref(false)

const form = useForm({
  defaultValues: { name: '', phone: '' } as MemberProfileFormValues,
  validators: { onChange: memberProfileFormSchema, onSubmit: memberProfileFormSchema },
  onSubmit: ({ value }) => {
    if (!pending) emit('save', value)
  },
})

// Each opening starts from the member's current data
watch(
  () => member,
  (current) => {
    if (!current) return
    submitted.value = false
    form.reset({ name: current.name, phone: current.phone ? formatPhone(current.phone) : '' })
  },
  { immediate: true },
)

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

function fieldError(field: FieldState, name: FieldName): string | undefined {
  if (errors[name]) return errors[name]
  const { isBlurred, errors: clientErrors } = field.state.meta
  if (!isBlurred && !submitted.value) return undefined
  const first = clientErrors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

function onSubmit(): void {
  submitted.value = true
  void form.handleSubmit()
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Editar dados" :icon="Pencil" size="md">
    <form :id="FORM_ID" novalidate class="flex flex-col gap-5" @submit.prevent="onSubmit">
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>

      <form.Field name="name">
        <template #default="{ field }">
          <BaseField label="Nome completo" :error="fieldError(field, 'name')" required>
            <!-- autocomplete off: the browser would suggest the admin's own name -->
            <BaseInput
              :model-value="field.state.value"
              name="name"
              autocomplete="off"
              autocapitalize="words"
              :leading-icon="UserRound"
              @update:model-value="field.handleChange($event ?? '')"
              @blur="field.handleBlur"
            />
          </BaseField>
        </template>
      </form.Field>

      <form.Field name="phone">
        <template #default="{ field }">
          <BaseField label="Telefone / WhatsApp (Opcional)" :error="fieldError(field, 'phone')">
            <BaseInput
              :model-value="field.state.value"
              name="phone"
              type="tel"
              inputmode="tel"
              autocomplete="off"
              :mask="PHONE_MASK"
              :leading-icon="Phone"
              @update:model-value="field.handleChange($event ?? '')"
              @blur="field.handleBlur"
            />
          </BaseField>
        </template>
      </form.Field>

      <!-- The e-mail is the login: it does not change here (team agreement, decision 12) -->
      <div class="flex flex-col gap-1">
        <p class="text-xs font-semibold tracking-wider text-text-body uppercase">E-mail</p>
        <p class="text-sm text-text">{{ member?.email }}</p>
        <p class="text-xs text-text-muted">O e-mail não pode ser alterado.</p>
      </div>
    </form>

    <template #footer>
      <BaseButton variant="secondary" size="sm" :disabled="pending" @click="open = false">Cancelar</BaseButton>
      <BaseButton type="submit" :form="FORM_ID" size="sm" :loading="pending">Salvar</BaseButton>
    </template>
  </BaseDialog>
</template>
