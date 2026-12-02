<script setup lang="ts">
import { Info, Lock, ShieldCheck } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, ref, useTemplateRef } from 'vue'

import { BaseAlert, BaseButton, BaseCard, BaseField, BasePasswordInput, BaseSectionHeader } from '@/shared/components'

import type { ChangeMyPasswordFeedback } from '../composables/useChangeMyPassword'
import {
  changeMyPasswordFormDefaults,
  changeMyPasswordFormSchema,
  type ChangeMyPasswordFormValues,
} from '../schemas/profile.schema'
import PasswordStrengthMeter from './PasswordStrengthMeter.vue'

const props = defineProps<{
  /** E-mail of the account: the password manager saves the new password under it. */
  email: string
  pending: boolean
  submit: (values: ChangeMyPasswordFormValues) => Promise<ChangeMyPasswordFeedback | null>
}>()

type FieldName = keyof ChangeMyPasswordFormValues
const FIELD_ORDER: FieldName[] = ['currentPassword', 'newPassword', 'confirmPassword']

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const alert = ref<string | null>(null)
const serverErrors = ref<ChangeMyPasswordFeedback['fields']>({})
const passwordContext = computed(() => [props.email.split('@')[0] ?? ''])

const form = useForm({
  defaultValues: changeMyPasswordFormDefaults,
  validators: { onChange: changeMyPasswordFormSchema, onSubmit: changeMyPasswordFormSchema },
  onSubmit: async ({ value }) => {
    if (props.pending) return
    alert.value = null
    serverErrors.value = {}
    const feedback = await props.submit(value)
    // Saved: the form starts over, without the errors of the empty fields (Auth 23 §4.2)
    if (!feedback) return form.reset()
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
  formElement.value?.querySelector<HTMLInputElement>(`[name="${name}"]`)?.focus()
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

function onFieldInput(field: { handleChange: (value: string) => void }, name: FieldName, value: string): void {
  field.handleChange(value)
  if (serverErrors.value[name]) serverErrors.value = { ...serverErrors.value, [name]: undefined }
}
</script>

<template>
  <form ref="formElement" novalidate aria-label="Alterar senha" @submit.prevent="form.handleSubmit()">
    <BaseCard>
      <div class="flex flex-col gap-5">
        <BaseSectionHeader title="Alterar senha" description="Confirme a senha que você usa para acessar sua conta." :icon="ShieldCheck" />
        <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

        <!-- The password manager saves the new password under this account -->
        <input type="email" name="username" autocomplete="username" :value="email" readonly tabindex="-1" aria-hidden="true" class="sr-only" />

        <div class="grid gap-5 sm:grid-cols-2">
          <form.Field name="currentPassword">
            <template #default="{ field }">
              <BaseField label="Senha atual" :error="fieldError(field, 'currentPassword')" required>
                <BasePasswordInput
                  :model-value="field.state.value"
                  name="currentPassword"
                  autocomplete="current-password"
                  placeholder="Digite sua senha atual"
                  @update:model-value="onFieldInput(field, 'currentPassword', $event ?? '')"
                  @blur="field.handleBlur"
                />
              </BaseField>
            </template>
          </form.Field>
        </div>

        <div class="grid gap-5 sm:grid-cols-2">
          <form.Field name="newPassword">
            <template #default="{ field }">
              <div class="flex flex-col gap-2">
                <BaseField
                  label="Nova senha"
                  hint="Use de 8 a 128 caracteres e uma senha diferente da atual."
                  :error="fieldError(field, 'newPassword')"
                  required
                >
                  <BasePasswordInput
                    :model-value="field.state.value"
                    name="newPassword"
                    autocomplete="new-password"
                    placeholder="Crie uma nova senha"
                    @update:model-value="onFieldInput(field, 'newPassword', $event ?? '')"
                    @blur="field.handleBlur"
                  />
                </BaseField>
                <PasswordStrengthMeter :password="field.state.value" :context="passwordContext" />
              </div>
            </template>
          </form.Field>

          <form.Field name="confirmPassword">
            <template #default="{ field }">
              <BaseField label="Confirmação da nova senha" :error="fieldError(field, 'confirmPassword')" required>
                <BasePasswordInput
                  :model-value="field.state.value"
                  name="confirmPassword"
                  autocomplete="new-password"
                  placeholder="Repita a nova senha"
                  @update:model-value="onFieldInput(field, 'confirmPassword', $event ?? '')"
                  @blur="field.handleBlur"
                />
              </BaseField>
            </template>
          </form.Field>
        </div>

        <BaseAlert tone="neutral" :icon="Info">
          Sua sessão atual será mantida. Ao salvar a nova senha, todas as outras sessões da sua conta serão encerradas.
        </BaseAlert>

        <div class="flex justify-end">
          <BaseButton type="submit" :loading="pending" :leading-icon="Lock" class="w-full sm:w-auto">Salvar nova senha</BaseButton>
        </div>
      </div>
    </BaseCard>
  </form>
</template>
