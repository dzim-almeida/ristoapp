<script setup lang="ts">
import { ArrowRight, IdCard, Landmark, Mail, Phone, ShieldCheck, Store, UserRound, Utensils } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'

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
  BaseSectionHeader,
} from '@/shared/components'

import { useCnpjLookup } from '../composables/useCnpjLookup'
import type { RegisterFeedback } from '../composables/useRegister'
import {
  CNPJ_MASK,
  PHONE_MASK,
  REGISTER_FIELD_ORDER,
  SUPPORT_URL,
} from '../constants'
import {
  registerFormDefaults,
  registerFormSchema,
  type RegisterFormValues,
} from '../schemas/register.schema'
import type { CompanyAddress } from '../types'
import PasswordStrengthMeter from './PasswordStrengthMeter.vue'
import TermsConsentLabel from './TermsConsentLabel.vue'

const props = defineProps<{
  isPending: boolean
  submit: (values: RegisterFormValues, address: CompanyAddress | null) => Promise<RegisterFeedback | null>
}>()

type FieldName = keyof RegisterFormValues

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const passwordInput = useTemplateRef<{ hide: () => void }>('passwordInput')

const alert = ref<string | null>(null)
const serverErrors = ref<RegisterFeedback['fields']>({})
/** E-mail that the API reported as taken: offers the "Fazer login" shortcut. */
const takenEmail = ref<string | null>(null)

const form = useForm({
  defaultValues: registerFormDefaults,
  // onChange keeps every error current. A form-level onBlur would store errors on
  // all fields at the first blur and keep them after they are fixed, blocking the
  // submit (canSubmit) until each field is blurred again.
  validators: { onChange: registerFormSchema, onSubmit: registerFormSchema },
  onSubmit: async ({ value }) => {
    if (props.isPending) return
    alert.value = null
    serverErrors.value = {}
    takenEmail.value = null
    passwordInput.value?.hide()

    const feedback = await props.submit(value, foundAddress.value)
    if (!feedback) return

    // The API refused the address of the lookup: the next submit goes without it (Auth 22 §7)
    if (feedback.dropAddress) foundAddress.value = null
    // The password is kept on every error (Spec 11 §6)
    alert.value = feedback.alert
    serverErrors.value = feedback.fields
    if (feedback.code === 'EMAIL_ALREADY_REGISTERED') takenEmail.value = value.email.trim()
    if (feedback.focus) focusField(feedback.focus)
  },
  onSubmitInvalid: () => {
    const firstInvalid = REGISTER_FIELD_ORDER.find((name) => form.getFieldMeta(name)?.errors.length)
    if (firstInvalid) focusField(firstInvalid)
  },
})

const submissionAttempts = form.useStore((state) => state.submissionAttempts)
const values = form.useStore((state) => state.values)

/** Personal data a password must not contain (strength meter). */
const passwordContext = computed(() => [
  values.value.name,
  values.value.email.split('@')[0] ?? '',
  values.value.corporateName,
  values.value.tradeName,
])

// --- CNPJ lookup (Auth 22) ------------------------------------------------------------
const lookup = useCnpjLookup(computed(() => values.value.cnpj))
/** The address the lookup found: sent with the sign-up, never edited here (D1). */
const foundAddress = ref<CompanyAddress | null>(null)
/** The names the last lookup filled in: a field still holding them may be filled again. */
const filled = { corporateName: '', tradeName: '' }

/** Fills a name only when the user has not typed one of their own (D2). */
function fill(name: 'corporateName' | 'tradeName', value: string | null): void {
  if (value === null) return
  const current = form.getFieldValue(name)
  if (current.trim() !== '' && current !== filled[name]) return
  form.setFieldValue(name, value)
  filled[name] = value
}

watch(lookup.result, (result) => {
  foundAddress.value = result?.status === 'found' ? result.address : null
  if (result?.status !== 'found') return
  fill('corporateName', result.corporate_name)
  fill('tradeName', result.trade_name)
})

const LOOKUP_NOTICES = {
  found: { tone: 'success', text: 'Encontramos os dados deste CNPJ na Receita Federal. Confira e ajuste se precisar.' },
  unavailable: { tone: 'warning', text: 'Não conseguimos consultar o CNPJ agora. Preencha os dados abaixo; isso não impede o cadastro.' },
  not_found: { tone: 'neutral', text: 'Não encontramos este CNPJ na Receita Federal. Confira o número ou preencha os dados abaixo.' },
} as const

const lookupNotice = computed(() => {
  const state = lookup.state.value
  return state === 'found' || state === 'unavailable' || state === 'not_found' ? LOOKUP_NOTICES[state] : null
})

const companyHelp = computed(() => {
  const address = foundAddress.value
  if (!address) {
    return 'Sem nome fantasia, exibimos a razão social. O endereço pode ser informado depois em Configurações › Dados da Empresa.'
  }
  const place = `${address.street}, ${address.number} · ${address.district} · ${address.city}/${address.state}`
  return `Endereço encontrado: ${place}. Você pode revisar depois em Configurações › Dados da Empresa.`
})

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

function onFieldInput<T>(field: { handleChange: (value: T) => void }, name: FieldName, value: T): void {
  field.handleChange(value)
  // A server error of a field disappears as soon as the user edits it
  if (serverErrors.value[name]) serverErrors.value = { ...serverErrors.value, [name]: undefined }
  if (name === 'email') takenEmail.value = null
}
</script>

<template>
  <form
    ref="formElement"
    novalidate
    aria-labelledby="register-title"
    @submit.prevent="form.handleSubmit()"
  >
    <BaseCard size="lg" as="section">
      <div class="flex flex-col gap-7">
        <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

        <!-- Responsible person -->
        <div class="flex flex-col gap-5">
          <BaseSectionHeader
            title="Dados do responsável"
            description="Credenciais para login do administrador principal"
            :icon="UserRound"
          />

          <div class="flex flex-col gap-4">
            <form.Field name="name">
              <template #default="{ field }">
                <BaseField label="Nome completo" :error="fieldError(field, 'name')" required>
                  <BaseInput
                    :model-value="field.state.value"
                    name="name"
                    autocomplete="name"
                    autocapitalize="words"
                    placeholder="Ex: Helena Martins"
                    :leading-icon="IdCard"
                    @update:model-value="onFieldInput(field, 'name', $event ?? '')"
                    @blur="field.handleBlur"
                  />
                </BaseField>
              </template>
            </form.Field>

            <div class="grid gap-4 sm:grid-cols-2">
              <form.Field name="email">
                <template #default="{ field }">
                  <div class="flex flex-col gap-1">
                    <BaseField label="E-mail de contato" :error="fieldError(field, 'email')" required>
                      <BaseInput
                        :model-value="field.state.value"
                        name="email"
                        type="email"
                        inputmode="email"
                        autocomplete="email"
                        autocapitalize="none"
                        spellcheck="false"
                        placeholder="helena@seurestaurante.com"
                        :leading-icon="Mail"
                        @update:model-value="onFieldInput(field, 'email', $event ?? '')"
                        @blur="field.handleBlur"
                      />
                    </BaseField>
                    <!-- The e-mail travels in history.state, not in the URL (Spec 12 §9.2) -->
                    <p v-if="takenEmail" data-part="login-shortcut" class="text-sm">
                      <BaseLink :to="{ name: 'login', state: { email: takenEmail } }">Fazer login</BaseLink>
                    </p>
                  </div>
                </template>
              </form.Field>

              <form.Field name="phone">
                <template #default="{ field }">
                  <BaseField label="Telefone do responsável" :error="fieldError(field, 'phone')" required>
                    <BaseInput
                      :model-value="field.state.value"
                      name="phone"
                      type="tel"
                      inputmode="tel"
                      autocomplete="tel-national"
                      placeholder="(11) 98765-4321"
                      :mask="PHONE_MASK"
                      :leading-icon="Phone"
                      @update:model-value="onFieldInput(field, 'phone', $event ?? '')"
                      @blur="field.handleBlur"
                    />
                  </BaseField>
                </template>
              </form.Field>
            </div>

            <form.Field name="password">
              <template #default="{ field }">
                <div class="flex flex-col gap-3.5">
                  <BaseField
                    label="Senha de acesso"
                    hint="Mínimo de 8 caracteres"
                    :error="fieldError(field, 'password')"
                    required
                  >
                    <BasePasswordInput
                      ref="passwordInput"
                      :model-value="field.state.value"
                      name="password"
                      autocomplete="new-password"
                      placeholder="••••••••••••"
                      @update:model-value="onFieldInput(field, 'password', $event ?? '')"
                      @blur="field.handleBlur"
                    />
                  </BaseField>
                  <PasswordStrengthMeter :password="field.state.value" :context="passwordContext" />
                </div>
              </template>
            </form.Field>
          </div>
        </div>

        <!-- Company -->
        <div class="mt-4 flex flex-col gap-5">
          <BaseSectionHeader
            title="Dados da empresa"
            description="Digite o CNPJ: buscamos a razão social e o nome fantasia para você."
            :icon="Store"
          >
            <template #aside>
              <BaseBadge shape="pill">Fiscal</BaseBadge>
            </template>
          </BaseSectionHeader>

          <div class="flex flex-col gap-4">
            <form.Field name="cnpj">
              <template #default="{ field }">
                <div class="flex flex-col">
                  <BaseField label="Número do CNPJ" :error="fieldError(field, 'cnpj')" required>
                    <!-- inputmode text: a numeric keyboard would block the alphanumeric CNPJ -->
                    <BaseInput
                      :model-value="field.state.value"
                      name="cnpj"
                      inputmode="text"
                      autocapitalize="characters"
                      spellcheck="false"
                      placeholder="00.000.000/0001-00"
                      monospace
                      :mask="CNPJ_MASK"
                      :leading-icon="Landmark"
                      @update:model-value="onFieldInput(field, 'cnpj', $event ?? '')"
                      @blur="field.handleBlur"
                    />
                  </BaseField>
                  <!-- Always in the page, so the live region announces; the fields stay editable (Auth 22 §7) -->
                  <p
                    data-part="cnpj-loading"
                    aria-live="polite"
                    class="text-xs text-text-muted"
                    :class="{ 'mt-1.5': lookup.state.value === 'loading' }"
                  >
                    {{ lookup.state.value === 'loading' ? 'Buscando os dados do CNPJ…' : '' }}
                  </p>
                </div>
              </template>
            </form.Field>

            <BaseAlert v-if="lookupNotice" :tone="lookupNotice.tone" data-part="cnpj-lookup">
              {{ lookupNotice.text }}
            </BaseAlert>

            <form.Field name="corporateName">
              <template #default="{ field }">
                <BaseField label="Razão social" :error="fieldError(field, 'corporateName')" required>
                  <BaseInput
                    :model-value="field.state.value"
                    name="corporateName"
                    autocomplete="organization"
                    placeholder="Ex: Bistrô e Trattoria Bella Ltda."
                    :leading-icon="Utensils"
                    @update:model-value="onFieldInput(field, 'corporateName', $event ?? '')"
                    @blur="field.handleBlur"
                  />
                </BaseField>
              </template>
            </form.Field>

            <form.Field name="tradeName">
              <template #default="{ field }">
                <BaseField label="Nome fantasia (opcional)" :error="fieldError(field, 'tradeName')">
                  <BaseInput
                    :model-value="field.state.value"
                    name="tradeName"
                    placeholder="Ex: Bistrô & Trattoria Bella"
                    :leading-icon="Utensils"
                    @update:model-value="onFieldInput(field, 'tradeName', $event ?? '')"
                    @blur="field.handleBlur"
                  />
                </BaseField>
              </template>
            </form.Field>

            <p data-part="company-help" class="text-xs text-text-muted">{{ companyHelp }}</p>
          </div>
        </div>

        <!-- Approved copy (Spec 11 §10): true to how the data is isolated -->
        <BaseAlert tone="neutral" title="Ambiente exclusivo do seu restaurante" :icon="ShieldCheck">
          <template #badge>
            <BaseBadge uppercase>Isolado</BaseBadge>
          </template>
          Os dados do seu restaurante ficam separados dos demais clientes do RistoApp. Seu login será o
          de <strong class="font-semibold text-text">gestor administrador</strong>, com acesso total ao
          sistema.
        </BaseAlert>

        <!-- Negative margins give back the Figma spacing without shrinking the 44 px touch area -->
        <div class="-mt-2 -mb-1.5">
          <form.Field name="acceptTerms">
            <template #default="{ field }">
              <BaseCheckbox
                :model-value="field.state.value"
                :error="fieldError(field, 'acceptTerms')"
                @update:model-value="onFieldInput(field, 'acceptTerms', $event)"
              >
                <TermsConsentLabel />
              </BaseCheckbox>
            </template>
          </form.Field>
        </div>

        <BaseButton type="submit" size="lg" block :loading="isPending" :trailing-icon="ArrowRight">
          Concluir cadastro
        </BaseButton>

        <p v-if="SUPPORT_URL" class="text-center text-xs text-text-muted">
          Dúvidas no processo de credenciamento?
          <BaseLink :href="SUPPORT_URL" variant="muted" size="sm">Falar com o suporte</BaseLink>
        </p>
      </div>
    </BaseCard>
  </form>
</template>
