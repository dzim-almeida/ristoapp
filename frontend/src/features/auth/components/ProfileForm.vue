<script setup lang="ts">
import { Lock, UserRound } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, ref } from 'vue'

import { BaseAlert, BaseButton, BaseCard, BaseField, BaseInput, BaseSectionHeader } from '@/shared/components'
import { formatPhone, normalizePhone, PHONE_MASK } from '@/shared/utils/phone'

import type { ProfileFeedback } from '../composables/useUpdateMyProfile'
import { profileFormSchema, type ProfileFormValues } from '../schemas/profile.schema'
import type { MyAccount } from '../types'

const props = defineProps<{
  account: MyAccount
  pending: boolean
  submit: (values: ProfileFormValues) => Promise<ProfileFeedback | null>
}>()

type FieldName = keyof ProfileFormValues

const alert = ref<string | null>(null)
const serverErrors = ref<ProfileFeedback['fields']>({})

const form = useForm({
  defaultValues: { name: props.account.name, phone: props.account.phone ? formatPhone(props.account.phone) : '' },
  validators: { onChange: profileFormSchema, onSubmit: profileFormSchema },
  onSubmit: async ({ value }) => {
    if (props.pending) return
    alert.value = null
    serverErrors.value = {}
    const feedback = await props.submit(value)
    if (!feedback) return
    alert.value = feedback.alert
    serverErrors.value = feedback.fields
  },
})

const values = form.useStore((state) => state.values)
const submissionAttempts = form.useStore((state) => state.submissionAttempts)

/** "Salvar alterações" only with a change from what is saved (Auth 23 §4.1). */
const changed = computed(
  () =>
    values.value.name.trim() !== props.account.name ||
    normalizePhone(values.value.phone) !== (props.account.phone ?? ''),
)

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
  <form novalidate aria-label="Dados pessoais" @submit.prevent="form.handleSubmit()">
    <BaseCard>
      <div class="flex flex-col gap-5">
        <BaseSectionHeader title="Dados pessoais" description="Atualize seu nome e telefone de contato." :icon="UserRound" />
        <BaseAlert v-if="alert" tone="danger" live>{{ alert }}</BaseAlert>

        <div class="grid gap-5 sm:grid-cols-2">
          <form.Field name="name">
            <template #default="{ field }">
              <BaseField label="Nome" hint="De 3 a 150 caracteres." :error="fieldError(field, 'name')" required>
                <BaseInput
                  :model-value="field.state.value"
                  name="name"
                  autocomplete="name"
                  autocapitalize="words"
                  @update:model-value="onFieldInput(field, 'name', $event ?? '')"
                  @blur="field.handleBlur"
                />
              </BaseField>
            </template>
          </form.Field>

          <form.Field name="phone">
            <template #default="{ field }">
              <BaseField label="Telefone pessoal" hint="Opcional. DDD e número, fixo ou celular." :error="fieldError(field, 'phone')">
                <BaseInput
                  :model-value="field.state.value"
                  name="phone"
                  type="tel"
                  inputmode="tel"
                  autocomplete="tel-national"
                  placeholder="(11) 91234-5678"
                  :mask="PHONE_MASK"
                  @update:model-value="onFieldInput(field, 'phone', $event ?? '')"
                  @blur="field.handleBlur"
                />
              </BaseField>
            </template>
          </form.Field>
        </div>

        <div class="grid gap-5 border-t border-divider pt-5 sm:grid-cols-2">
          <BaseField label="E-mail atual" hint="Para alterar o e-mail, fale com o suporte.">
            <BaseInput :model-value="account.email" name="email" type="email" readonly>
              <template #trailing><Lock class="mr-3.5 size-4 text-text-muted" aria-hidden="true" /></template>
            </BaseInput>
          </BaseField>
        </div>

        <div class="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
          <p class="text-xs text-text-muted">Campos opcionais estão identificados.</p>
          <BaseButton type="submit" :loading="pending" :disabled="!changed">Salvar alterações</BaseButton>
        </div>
      </div>
    </BaseCard>
  </form>
</template>
