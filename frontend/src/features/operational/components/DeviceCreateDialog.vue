<script setup lang="ts">
import { Tablet } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseInput } from '@/shared/components'

import { DEVICE_NAME_MAX_LENGTH, deviceCreateFormSchema, type DeviceCreateFormValues } from '../schemas/device.schema'

const { nameError = null, error = null, pending } = defineProps<{
  /** Error of the name from the API (DEVICE_NAME_TAKEN, 422). */
  nameError?: string | null
  /** General error (network, 5xx). */
  error?: string | null
  pending: boolean
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ save: [name: string] }>()

const FORM_ID = 'device-create-form'
const submitted = ref(false)

const form = useForm({
  defaultValues: { name: '' } as DeviceCreateFormValues,
  validators: { onChange: deviceCreateFormSchema, onSubmit: deviceCreateFormSchema },
  onSubmit: ({ value }) => {
    if (!pending) emit('save', value.name.trim())
  },
})

// Each opening starts empty
watch(open, (isOpen) => {
  if (!isOpen) return
  submitted.value = false
  form.reset({ name: '' })
})

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

function fieldError(field: FieldState): string | undefined {
  if (nameError) return nameError
  const { isBlurred, errors } = field.state.meta
  if (!isBlurred && !submitted.value) return undefined
  const first = errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

function onSubmit(): void {
  submitted.value = true
  void form.handleSubmit()
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Cadastrar dispositivo" :icon="Tablet" size="md">
    <form :id="FORM_ID" novalidate class="flex flex-col gap-5" @submit.prevent="onSubmit">
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
      <p class="text-sm text-text-body">
        Dê um nome que a equipe reconheça. Ao cadastrar, você recebe o código para parear o aparelho.
      </p>
      <form.Field name="name">
        <template #default="{ field }">
          <BaseField label="Nome do dispositivo" :error="fieldError(field)" required>
            <BaseInput
              :model-value="field.state.value"
              name="name"
              autocomplete="off"
              placeholder="Ex: Bancada quente"
              :maxlength="DEVICE_NAME_MAX_LENGTH"
              @update:model-value="field.handleChange($event ?? '')"
              @blur="field.handleBlur"
            />
          </BaseField>
        </template>
      </form.Field>
    </form>
    <template #footer>
      <BaseButton variant="secondary" size="sm" :disabled="pending" @click="open = false">Cancelar</BaseButton>
      <BaseButton type="submit" :form="FORM_ID" size="sm" :loading="pending">Cadastrar</BaseButton>
    </template>
  </BaseDialog>
</template>
