<script setup lang="ts">
import { ArrowRight, Clock, Mail } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { nextTick, onMounted, ref, useTemplateRef } from 'vue'

import {
  BaseAlert,
  BaseBadge,
  BaseButton,
  BaseCard,
  BaseCheckbox,
  BaseField,
  BaseInput,
  BaseLink,
  BasePasswordInput,
} from '@/shared/components'

import type { LoginFeedback } from '../composables/useLogin'
import {
  loginFormDefaults,
  loginFormSchema,
  readLoginPrefill,
  type LoginFormValues,
} from '../schemas/login.schema'

const props = defineProps<{
  isPending: boolean
  submit: (values: LoginFormValues) => Promise<LoginFeedback | null>
}>()

type FieldName = keyof LoginFormValues
const FIELD_ORDER: FieldName[] = ['email', 'password']

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const passwordInput = useTemplateRef<{ hide: () => void }>('passwordInput')

const alert = ref<string | null>(null)
const serverErrors = ref<LoginFeedback['fields']>({})

// E-mail and notice brought through history.state: from the registration (Spec 12 §9.2)
// or from a password step that ended (Spec 15 §7.3)
const prefill = readLoginPrefill(history.state)
const prefilledEmail = prefill.email
// Shown until the first submit
const notice = ref<string | null>(prefill.notice)
// A password reset is good news (success); an ended step keeps the clock look (Spec 15)
const noticeTone = prefill.noticeTone

// Read once: an F5 on the login must not show it again. The Vue Router keys of the
// state are kept
if (prefill.notice) history.replaceState({ ...history.state, notice: undefined, noticeTone: undefined }, '')

const form = useForm({
  defaultValues: { ...loginFormDefaults, email: prefilledEmail ?? '' },
  // Zod 4 is a Standard Schema: no adapter needed
  // onChange keeps every error current. A form-level onBlur would store errors on
  // all fields at the first blur and keep them after they are fixed, blocking the
  // submit (canSubmit) until each field is blurred again.
  validators: { onChange: loginFormSchema, onSubmit: loginFormSchema },
  onSubmit: async ({ value }) => {
    if (props.isPending) return
    notice.value = null
    alert.value = null
    serverErrors.value = {}
    passwordInput.value?.hide()

    const feedback = await props.submit(value)
    if (!feedback) return

    alert.value = feedback.alert
    serverErrors.value = feedback.fields
    if (feedback.clearPassword) form.setFieldValue('password', '')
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

/** Client errors show only after leaving the field or trying to submit: never while typing it the first time. */
function fieldError(field: FieldState, name: FieldName): string | undefined {
  const { isBlurred, errors } = field.state.meta
  if (isBlurred || submissionAttempts.value > 0) {
    const first = errors[0] as { message?: string } | string | undefined
    const message = typeof first === 'string' ? first : first?.message
    if (message) return message
  }
  return serverErrors.value[name]
}

function onFieldInput(
  field: { handleChange: (value: string) => void },
  name: FieldName,
  value: string | undefined,
): void {
  field.handleChange(value ?? '')
  // A server error of a field disappears as soon as the user edits it
  if (serverErrors.value[name]) serverErrors.value = { ...serverErrors.value, [name]: undefined }
}

onMounted(() => {
  if (prefilledEmail) focusField('password')
})
</script>

<template>
  <!-- novalidate: the browser's own error bubbles have another look and language -->
  <form
    ref="formElement"
    novalidate
    aria-labelledby="login-title"
    @submit.prevent="form.handleSubmit()"
  >
    <BaseCard size="md">
      <template #header>
        <div class="flex items-start justify-between gap-3">
          <div>
            <h2 id="login-title" class="text-lg font-semibold text-text">Login Administrativo</h2>
            <p class="mt-0.5 text-sm text-text-muted">Informe suas credenciais para continuar.</p>
          </div>
          <BaseBadge>Acesso Seguro</BaseBadge>
        </div>
      </template>

      <div class="flex flex-col gap-5">
        <!-- Interpolated text, never v-html: it comes from history.state -->
        <BaseAlert
          v-if="notice"
          data-part="notice"
          :tone="noticeTone"
          :icon="noticeTone === 'neutral' ? Clock : undefined"
          live
          >{{ notice }}</BaseAlert
        >
        <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

        <form.Field name="email">
          <template #default="{ field }">
            <BaseField label="E-mail" :error="fieldError(field, 'email')" required>
              <BaseInput
                :model-value="field.state.value"
                name="email"
                type="email"
                inputmode="email"
                autocomplete="username"
                autocapitalize="none"
                spellcheck="false"
                placeholder="nome@exemplo.com"
                :leading-icon="Mail"
                @update:model-value="onFieldInput(field, 'email', $event)"
                @blur="field.handleBlur"
              />
            </BaseField>
          </template>
        </form.Field>

        <form.Field name="password">
          <template #default="{ field }">
            <BaseField label="Senha" :error="fieldError(field, 'password')" required>
              <template #action>
                <BaseLink :to="{ name: 'recover-password' }" size="sm">Esqueci minha senha</BaseLink>
              </template>
              <BasePasswordInput
                ref="passwordInput"
                :model-value="field.state.value"
                name="password"
                autocomplete="current-password"
                placeholder="••••••••"
                @update:model-value="onFieldInput(field, 'password', $event)"
                @blur="field.handleBlur"
              />
            </BaseField>
          </template>
        </form.Field>

        <!-- "Remember me" has no invalid state. The negative margins give back the
             spacing of the Figma without shrinking the 44 px touch area. -->
        <div class="-mt-2 -mb-1">
          <form.Field name="rememberMe">
            <template #default="{ field }">
              <BaseCheckbox :model-value="field.state.value" @update:model-value="field.handleChange">
                Lembrar de mim neste dispositivo
              </BaseCheckbox>
            </template>
          </form.Field>
        </div>

        <BaseButton type="submit" size="lg" block :loading="isPending" :trailing-icon="ArrowRight">
          Entrar no sistema
        </BaseButton>

        <p class="pt-3 text-center text-sm text-text-body">
          Ainda não tem uma conta?
          <BaseLink :to="{ name: 'register' }">Cadastre seu restaurante</BaseLink>
        </p>
      </div>
    </BaseCard>
  </form>
</template>
