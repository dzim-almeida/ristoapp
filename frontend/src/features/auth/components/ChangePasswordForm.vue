<script setup lang="ts">
import { ArrowRight, Clock } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'

import {
  BaseAlert,
  BaseBadge,
  BaseButton,
  BaseCard,
  BaseCheckbox,
  BaseField,
  BasePasswordInput,
} from '@/shared/components'

import type { ChangePasswordFeedback } from '../composables/useChangePassword'
import {
  changePasswordFormDefaults,
  changePasswordFormSchema,
  type ChangePasswordFormValues,
} from '../schemas/change-password.schema'
import { PASSWORD_MIN } from '../schemas/password.schema'
import PasswordStrengthMeter from './PasswordStrengthMeter.vue'
import TermsConsentLabel from './TermsConsentLabel.vue'

const props = defineProps<{
  /** E-mail of the login: shown, and given to the password manager in a hidden field. */
  email: string
  /** Less than a minute left in the step (Spec 15 §8.4). */
  expiresSoon: boolean
  isPending: boolean
  submit: (values: ChangePasswordFormValues) => Promise<ChangePasswordFeedback | null>
  cancel: () => void
}>()

type FieldName = keyof ChangePasswordFormValues
const FIELD_ORDER: FieldName[] = ['newPassword', 'confirmPassword', 'acceptTerms']

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const alert = ref<string | null>(null)
const serverErrors = ref<ChangePasswordFeedback['fields']>({})

// The meter treats a password made of the e-mail as weak (Spec 11 §7)
const passwordContext = computed(() => [props.email.split('@')[0] ?? ''])

const form = useForm({
  defaultValues: changePasswordFormDefaults,
  // onChange + onSubmit, never a form-level onBlur (docs/_shared/learn)
  validators: { onChange: changePasswordFormSchema, onSubmit: changePasswordFormSchema },
  onSubmit: async ({ value }) => {
    if (props.isPending) return
    alert.value = null
    serverErrors.value = {}

    const feedback = await props.submit(value)
    if (!feedback) return

    alert.value = feedback.alert
    serverErrors.value = feedback.fields
    if (feedback.clearPasswords) {
      form.setFieldValue('newPassword', '')
      form.setFieldValue('confirmPassword', '')
    }
    if (feedback.focus) focusField(feedback.focus)
  },
  onSubmitInvalid: () => {
    const firstInvalid = FIELD_ORDER.find((name) => form.getFieldMeta(name)?.errors.length)
    if (firstInvalid) focusField(firstInvalid)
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

/**
 * A server error wins until the field is edited: after PASSWORD_REUSED both fields are
 * emptied, and the "too short" of the empty field must not hide why. Client errors show
 * after leaving the field or trying to submit.
 */
function fieldError(field: FieldState, name: FieldName): string | undefined {
  if (serverErrors.value[name]) return serverErrors.value[name]
  const { isBlurred, errors } = field.state.meta
  if (isBlurred || submissionAttempts.value > 0) {
    const first = errors[0] as { message?: string } | string | undefined
    const message = typeof first === 'string' ? first : first?.message
    if (message) return message
  }
  return undefined
}

function onFieldInput<V>(field: { handleChange: (value: V) => void }, name: FieldName, value: V): void {
  field.handleChange(value)
  if (serverErrors.value[name]) serverErrors.value = { ...serverErrors.value, [name]: undefined }
}

onMounted(() => focusField('newPassword'))
</script>

<template>
  <form ref="formElement" novalidate aria-labelledby="change-password-title" @submit.prevent="form.handleSubmit()">
    <BaseCard size="md">
      <template #header>
        <div class="flex items-start justify-between gap-3">
          <div class="min-w-0">
            <h2 id="change-password-title" class="text-lg font-semibold text-text">Nova senha</h2>
            <p class="mt-0.5 truncate text-sm text-text-muted">Entrando como {{ email }}</p>
          </div>
          <BaseBadge>Acesso Seguro</BaseBadge>
        </div>
      </template>

      <div class="flex flex-col gap-5">
        <BaseAlert v-if="expiresSoon" data-part="expires-soon" tone="neutral" :icon="Clock" live>
          Sua etapa de acesso expira em menos de 1 minuto. Salve a nova senha para continuar.
        </BaseAlert>
        <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

        <!-- Without it, the browser saves the new password with no user, or with the
             wrong one (Spec 15 D5) -->
        <input
          type="email"
          name="username"
          autocomplete="username"
          :value="email"
          readonly
          tabindex="-1"
          aria-hidden="true"
          class="sr-only"
        />

        <form.Field name="newPassword">
          <template #default="{ field }">
            <div class="flex flex-col gap-2">
              <BaseField label="Nova senha" :hint="`Mínimo de ${PASSWORD_MIN} caracteres`" :error="fieldError(field, 'newPassword')" required>
                <BasePasswordInput
                  :model-value="field.state.value"
                  name="newPassword"
                  autocomplete="new-password"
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
            <BaseField label="Confirme a nova senha" :error="fieldError(field, 'confirmPassword')" required>
              <BasePasswordInput
                :model-value="field.state.value"
                name="confirmPassword"
                autocomplete="new-password"
                @update:model-value="onFieldInput(field, 'confirmPassword', $event ?? '')"
                @blur="field.handleBlur"
              />
            </BaseField>
          </template>
        </form.Field>

        <div class="-mt-2 -mb-1.5">
          <form.Field name="acceptTerms">
            <template #default="{ field }">
              <BaseCheckbox
                :model-value="field.state.value"
                name="acceptTerms"
                :error="fieldError(field, 'acceptTerms')"
                @update:model-value="onFieldInput(field, 'acceptTerms', $event)"
              >
                <TermsConsentLabel />
              </BaseCheckbox>
            </template>
          </form.Field>
        </div>

        <BaseButton type="submit" size="lg" block :loading="isPending" :trailing-icon="ArrowRight">
          Salvar e entrar
        </BaseButton>
        <BaseButton variant="ghost" block :disabled="isPending" @click="cancel">Voltar ao login</BaseButton>
      </div>
    </BaseCard>
  </form>
</template>
