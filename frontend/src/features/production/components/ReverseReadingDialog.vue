<script setup lang="ts">
import { Undo2 } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BasePasswordInput, BaseTextarea } from '@/shared/components'

import { LOT_JUSTIFICATION_MAX, reverseReadingSchema } from '../schemas/lot-action-form.schema'
import type { LabelUse, ReverseReadingPayload } from '../types'
import { formatDateTime, formatQuantity } from '../utils'

const {
  use,
  busy = false,
  passwordError = null,
  error = null,
} = defineProps<{
  use: LabelUse | null
  busy?: boolean
  /** INVALID_PASSWORD: under the password, which is cleared. */
  passwordError?: string | null
  /** Any other refusal of the server (LABEL_REVERSAL_NOT_ALLOWED, LABEL_USE_ALREADY_REVERSED). */
  error?: string | null
}>()

const open = defineModel<boolean>('open', { required: true })
// The dialog only asks: the page reverses the reading (frontend rule §2). The password never stays
// between openings, and a refused one is cleared (decision 152)
const emit = defineEmits<{ confirm: [payload: ReverseReadingPayload] }>()

const reason = ref('')
const password = ref('')
const submitted = ref(false)

watch(open, (isOpen) => {
  if (isOpen) return
  reason.value = ''
  password.value = ''
  submitted.value = false
})
watch(
  () => passwordError,
  (refused) => {
    if (refused) password.value = ''
  },
)

const parsed = computed(() => reverseReadingSchema.safeParse({ password: password.value, reason: reason.value }))
const errorOf = (field: 'password' | 'reason') => {
  if (!submitted.value || parsed.value.success) return undefined
  return parsed.value.error.issues.find((issue) => issue.path[0] === field)?.message
}

function confirm(): void {
  submitted.value = true
  if (busy || !parsed.value.success) return
  emit('confirm', { password: parsed.value.data.password, reason: parsed.value.data.reason })
}
</script>

<template>
  <!-- Production 23 §10.5 (decision 152): the admin reverses a reading of a lot, with the password -->
  <BaseDialog
    v-model:open="open"
    title="Estorno da leitura pelo admin"
    :description="use ? `${use.portion_label} de ${use.lot.item_name} · ${use.lot.code}` : ''"
    :icon="Undo2"
    icon-tone="brand"
    size="md"
    :dismissible="!busy"
  >
    <form v-if="use" class="flex flex-col gap-5" novalidate @submit.prevent="confirm">
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
      <div data-part="use-summary" class="rounded-xl bg-surface-muted p-4 text-sm">
        <p class="font-semibold text-text">Lida por {{ use.actor_name }} em {{ formatDateTime(use.used_at) }}</p>
        <p class="text-text-body">
          {{ formatQuantity(use.quantity, use.unit) }}
          <template v-if="use.reference"> · dentro da {{ use.reference.code }}</template>
        </p>
      </div>
      <p data-part="consequence">A etiqueta volta ao estoque e a baixa é desfeita.</p>
      <BaseField label="Justificativa" hint="Mínimo de 10 caracteres." :error="errorOf('reason')" required>
        <BaseTextarea v-model="reason" name="reason" :rows="3" counter :maxlength="LOT_JUSTIFICATION_MAX" />
      </BaseField>
      <BaseField label="Sua senha" hint="Confirme com a senha da sua conta." :error="passwordError ?? errorOf('password')" required>
        <BasePasswordInput :model-value="password" name="password" autocomplete="current-password" @update:model-value="password = $event ?? ''" />
      </BaseField>
    </form>
    <template #footer>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Cancelar</BaseButton>
      <BaseButton :leading-icon="Undo2" :loading="busy" :disabled="busy" @click="confirm">Estornar leitura</BaseButton>
    </template>
  </BaseDialog>
</template>
