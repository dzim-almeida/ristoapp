<script setup lang="ts">
import { CircleAlert, Lock, Mail, Phone, Shield, UserPlus, UserRound } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, ref, useId, useTemplateRef } from 'vue'

import {
  BaseAlert,
  BaseBadge,
  BaseButton,
  BaseCard,
  BaseField,
  BaseInput,
  BaseOptionCard,
  BaseOptionCardGroup,
  BaseSectionHeader,
} from '@/shared/components'
import { PHONE_MASK } from '@/shared/utils/phone'

import type { AddMemberFeedback } from '../composables/useAddMember'
import { useEmailCheck } from '../composables/useEmailCheck'
import { ADD_MEMBER_FIELD_ORDER } from '../constants'
import { addMemberFormDefaults, addMemberFormSchema, type AddMemberFormValues } from '../schemas/add-member.schema'
import type { MemberRole } from '../types'
import EmailCheckStatus from './EmailCheckStatus.vue'
import { assignableRoles, ROLE_PRESENTATION } from './role-presentation'

const {
  isPending,
  submit,
  currentUserIsOwner = false,
} = defineProps<{
  isPending: boolean
  /** Only the owner offers the admin role (Team 07 §4). */
  currentUserIsOwner?: boolean
  submit: (values: AddMemberFormValues) => Promise<AddMemberFeedback | null>
}>()

const emit = defineEmits<{ cancel: [] }>()

type FieldName = keyof AddMemberFormValues

const formElement = useTemplateRef<HTMLFormElement>('formElement')
const roleGroup = useTemplateRef<HTMLElement>('roleGroup')

const alert = ref<string | null>(null)
const serverErrors = ref<AddMemberFeedback['fields']>({})

const form = useForm({
  defaultValues: addMemberFormDefaults,
  // onChange keeps every error current (Specs 10 and 11, revision 3)
  validators: { onChange: addMemberFormSchema, onSubmit: addMemberFormSchema },
  onSubmit: async ({ value }) => {
    if (isPending) return
    // The e-mail check said this e-mail cannot be used: no request (Team 05 §8)
    if (emailCheck.blocked.value) {
      focusField('email')
      return
    }
    alert.value = null
    serverErrors.value = {}

    const feedback = await submit(value)
    if (!feedback) return
    alert.value = feedback.alert
    serverErrors.value = feedback.fields
    if (feedback.focus) focusField(feedback.focus)
  },
  onSubmitInvalid: () => {
    // In screen order, the blocked e-mail counts as an invalid field
    const firstInvalid = ADD_MEMBER_FIELD_ORDER.find(
      (name) => (name === 'email' && emailCheck.blocked.value) || form.getFieldMeta(name)?.errors.length,
    )
    if (firstInvalid) focusField(firstInvalid)
  },
})

const submissionAttempts = form.useStore((state) => state.submissionAttempts)
const email = form.useStore((state) => state.values.email)
const emailCheck = useEmailCheck(email)

const nameHintId = useId()
const phoneHintId = useId()
const roleErrorId = useId()

async function focusField(name: FieldName): Promise<void> {
  await nextTick()
  if (name === 'role') {
    // A radio group takes the focus on the checked card, or on the first one
    const radios = roleGroup.value?.querySelectorAll<HTMLElement>('[role="radio"]')
    const checked = [...(radios ?? [])].find((radio) => radio.getAttribute('aria-checked') === 'true')
    ;(checked ?? radios?.[0])?.focus()
    return
  }
  formElement.value?.querySelector<HTMLInputElement>(`[name="${name}"]`)?.focus()
}

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

/**
 * The server error wins while the field is not edited (it is the latest answer);
 * client errors show only after leaving the field or trying to submit.
 */
function fieldError(field: FieldState, name: FieldName): string | undefined {
  if (serverErrors.value[name]) return serverErrors.value[name]
  const { isBlurred, errors } = field.state.meta
  if (isBlurred || submissionAttempts.value > 0) {
    const first = errors[0] as { message?: string } | string | undefined
    const message = typeof first === 'string' ? first : first?.message
    if (message) return message
  }
  // The e-mail check answers as soon as it can: it is not a typing mistake
  if (name === 'email') return emailCheck.error.value ?? undefined
  return undefined
}

function onFieldInput<T>(field: { handleChange: (value: T) => void }, name: FieldName, value: T): void {
  field.handleChange(value)
  // A server error of a field disappears as soon as the user edits it
  if (serverErrors.value[name]) serverErrors.value = { ...serverErrors.value, [name]: undefined }
}

const roleLegend = 'Cargo / Nível de Permissão'
const roleOptions = computed(() => assignableRoles(currentUserIsOwner).map((role) => ({ role, ...ROLE_PRESENTATION[role] })))
</script>

<template>
  <form ref="formElement" novalidate aria-labelledby="add-member-title" @submit.prevent="form.handleSubmit()">
    <BaseCard size="lg" as="section">
      <!-- Measures of the Figma form (225:554): 24 px between the blocks, 16 px inside them -->
      <div class="flex flex-col gap-6">
        <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

        <div class="flex flex-col gap-4">
          <BaseSectionHeader title="Dados do Colaborador" :icon="UserRound" />

          <!-- E-mail first (Figma order): a taken e-mail shows before the rest is typed -->
          <form.Field name="email">
            <template #default="{ field }">
              <div class="flex flex-col gap-1.5">
                <BaseField label="E-mail Corporativo ou Pessoal" :error="fieldError(field, 'email')" required>
                  <!-- autocomplete off everywhere: the browser would offer the admin's own data (D8).
                       Fictitious examples, the same restaurant domain as the sign-up ones -->
                  <BaseInput
                    :model-value="field.state.value"
                    name="email"
                    type="email"
                    inputmode="email"
                    autocapitalize="none"
                    spellcheck="false"
                    autocomplete="off"
                    placeholder="rafael.souza@seurestaurante.com"
                    :leading-icon="Mail"
                    @update:model-value="onFieldInput(field, 'email', $event ?? '')"
                    @blur="field.handleBlur"
                  >
                    <template #trailing>
                      <EmailCheckStatus :state="emailCheck.state.value" part="icon" />
                    </template>
                  </BaseInput>
                </BaseField>
                <EmailCheckStatus :state="emailCheck.state.value" part="message" />
              </div>
            </template>
          </form.Field>

          <div class="grid gap-4 md:grid-cols-2">
            <form.Field name="name">
              <template #default="{ field }">
                <BaseField label="Nome Completo" :error="fieldError(field, 'name')" required>
                  <BaseInput
                    :model-value="field.state.value"
                    name="name"
                    autocomplete="off"
                    autocapitalize="words"
                    placeholder="Ex: Rafael Souza"
                    :aria-describedby="nameHintId"
                    :leading-icon="UserRound"
                    @update:model-value="onFieldInput(field, 'name', $event ?? '')"
                    @blur="field.handleBlur"
                  />
                  <!-- Under the field, as in the Figma: at the right of the label it would not fit -->
                  <p :id="nameHintId" class="text-2xs text-text-muted">
                    Insira o nome oficial para identificação no sistema e relatórios.
                  </p>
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
                    placeholder="(11) 91234-5678"
                    :aria-describedby="phoneHintId"
                    :leading-icon="Phone"
                    @update:model-value="onFieldInput(field, 'phone', $event ?? '')"
                    @blur="field.handleBlur"
                  />
                  <p :id="phoneHintId" class="text-2xs text-text-muted">Para notificações operacionais e suporte via WhatsApp.</p>
                </BaseField>
              </template>
            </form.Field>
          </div>
        </div>

        <form.Field name="role">
          <template #default="{ field }">
            <div ref="roleGroup" class="flex flex-col gap-4">
              <BaseSectionHeader :title="roleLegend" :icon="Shield">
                <template #aside>
                  <span class="text-xs text-text-muted">Selecione uma função</span>
                </template>
              </BaseSectionHeader>
              <!-- No initial role: the admin chooses on purpose (D3) -->
              <BaseOptionCardGroup
                :model-value="field.state.value"
                :legend="roleLegend"
                :columns="currentUserIsOwner ? 3 : 2"
                required
                :invalid="Boolean(fieldError(field, 'role'))"
                :aria-describedby="fieldError(field, 'role') ? roleErrorId : undefined"
                @update:model-value="onFieldInput(field, 'role', ($event as MemberRole | null) ?? null)"
              >
                <BaseOptionCard
                  v-for="option in roleOptions"
                  :key="option.role"
                  :value="option.role"
                  :title="option.label"
                  :description="option.description"
                  :icon="option.icon"
                  :tone="option.tone"
                />
              </BaseOptionCardGroup>
              <!-- Same look as the BaseField error: the cards are not a single labelled input -->
              <p v-if="fieldError(field, 'role')" :id="roleErrorId" data-part="error" class="flex items-start gap-1.5 text-sm text-danger">
                <CircleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                <span>{{ fieldError(field, 'role') }}</span>
              </p>
            </div>
          </template>
        </form.Field>

        <!-- Not an error: the danger tone is the Figma look; always on screen, so not live -->
        <BaseAlert tone="danger" :icon="Lock" title="Geração de senha provisória">
          <template #badge>
            <BaseBadge tone="danger" size="sm">Segurança Obrigatória</BaseBadge>
          </template>
          Ao concluir o cadastro, uma chave temporária confidencial será emitida para o primeiro acesso do colaborador.
          No primeiro login, a redefinição de credenciais será obrigatória.
        </BaseAlert>

        <div class="flex flex-wrap items-center justify-between gap-3 border-t border-divider pt-5">
          <BaseButton variant="secondary" size="sm" :disabled="isPending" @click="emit('cancel')">Cancelar</BaseButton>
          <BaseButton type="submit" size="sm" :leading-icon="UserPlus" :loading="isPending">Criar e Gerar Senha Provisória</BaseButton>
        </div>
      </div>
    </BaseCard>
  </form>
</template>
