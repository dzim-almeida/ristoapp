<script setup lang="ts">
import { useForm } from '@tanstack/vue-form'
import { ref, useId, watch } from 'vue'

import { BaseAlert, BaseButton, BaseField, BasePasswordInput, PinInput, PinPad } from '@/shared/components'
import { useTouchInput } from '@/shared/composables/useTouchInput'

import { myPinFormSchema, PIN_LENGTH, type MyPinFormValues } from '../schemas/my-pin.schema'

type PinField = 'pin' | 'pinConfirm'

const { passwordError = null, error = null, pending = false, resetKey = 0 } = defineProps<{
  /** Wrong password from the API: shown in its field, the PINs stay. */
  passwordError?: string | null
  error?: string | null
  pending?: boolean
  /** Changes after a saved PIN: every field is cleared. */
  resetKey?: number
}>()

const emit = defineEmits<{ save: [values: MyPinFormValues] }>()

const EMPTY: MyPinFormValues = { password: '', pin: '', pinConfirm: '' }
const FORM_ID = useId()
const submitted = ref(false)

// The on-screen pad only on touch devices; desktop types on the physical keyboard (decision 1)
const touch = useTouchInput()
const active = ref<PinField>('pin')
const confirmInput = ref<InstanceType<typeof PinInput>>()

const form = useForm({
  defaultValues: { ...EMPTY },
  validators: { onChange: myPinFormSchema, onSubmit: myPinFormSchema },
  onSubmit: ({ value }) => {
    if (!pending) emit('save', value)
  },
})

watch(
  () => resetKey,
  () => {
    submitted.value = false
    active.value = 'pin'
    form.reset({ ...EMPTY })
  },
)

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

function fieldError(field: FieldState, server: string | null = null): string | undefined {
  if (server) return server
  const { isBlurred, errors } = field.state.meta
  if (!isBlurred && !submitted.value) return undefined
  const first = errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

function onSubmit(): void {
  submitted.value = true
  void form.handleSubmit()
}

// The first PIN done: the confirmation is next
function onPinComplete(): void {
  active.value = 'pinConfirm'
  confirmInput.value?.focus()
}

function typeDigit(digit: string): void {
  const name = active.value
  const current = form.getFieldValue(name)
  if (current.length < PIN_LENGTH) form.setFieldValue(name, current + digit)
}

function backspace(): void {
  const name = active.value
  form.setFieldValue(name, form.getFieldValue(name).slice(0, -1))
}

function clearActive(): void {
  form.setFieldValue(active.value, '')
}
</script>

<template>
  <form :id="FORM_ID" novalidate class="flex flex-col gap-6" @submit.prevent="onSubmit">
    <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>

    <form.Field name="password">
      <template #default="{ field }">
        <BaseField label="Senha da sua conta" :error="fieldError(field, passwordError)" required>
          <BasePasswordInput
            :model-value="field.state.value"
            name="password"
            autocomplete="current-password"
            @update:model-value="field.handleChange($event ?? '')"
            @blur="field.handleBlur"
          />
        </BaseField>
      </template>
    </form.Field>

    <div class="grid gap-6 sm:grid-cols-2">
      <form.Field name="pin">
        <template #default="{ field }">
          <BaseField label="Novo PIN" hint="4 números" :error="fieldError(field)" required>
            <PinInput
              :model-value="field.state.value"
              label="Novo PIN"
              :on-screen-pad="touch"
              :error="!!fieldError(field)"
              :class="{ 'ring-2 ring-highlight-border': touch && active === 'pin' }"
              @update:model-value="field.handleChange($event)"
              @focusin="active = 'pin'"
              @focusout="field.handleBlur"
              @complete="onPinComplete"
            />
          </BaseField>
        </template>
      </form.Field>

      <form.Field name="pinConfirm">
        <template #default="{ field }">
          <BaseField label="Confirme o PIN" :error="fieldError(field)" required>
            <PinInput
              ref="confirmInput"
              :model-value="field.state.value"
              label="Confirme o PIN"
              :on-screen-pad="touch"
              :error="!!fieldError(field)"
              :class="{ 'ring-2 ring-highlight-border': touch && active === 'pinConfirm' }"
              @update:model-value="field.handleChange($event)"
              @focusin="active = 'pinConfirm'"
              @focusout="field.handleBlur"
            />
          </BaseField>
        </template>
      </form.Field>
    </div>

    <PinPad v-if="touch" :disabled="pending" @digit="typeDigit" @backspace="backspace" @clear="clearActive" />

    <BaseButton type="submit" :loading="pending" class="w-full sm:w-auto sm:self-end">Salvar PIN</BaseButton>
  </form>
</template>
