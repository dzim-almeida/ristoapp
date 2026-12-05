<script setup lang="ts">
import { Undo2 } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BasePasswordInput, BaseTextarea } from '@/shared/components'

import { JUSTIFICATION_MAX, JUSTIFICATION_MIN } from '../schemas/closing-form.schema'
import type { LabelUse } from '../types'
import { formatDateTime, formatQuantity, hoursSince } from '../utils'

const {
  use,
  busy = false,
  passwordError = null,
  error = null,
  now = new Date(),
} = defineProps<{
  use: LabelUse | null
  busy?: boolean
  /** INVALID_PASSWORD: under the password, which is cleared. */
  passwordError?: string | null
  /** Any other refusal. */
  error?: string | null
  /** Clock of "Passaram {h} horas" (tests pass a fixed one). */
  now?: Date
}>()

const open = defineModel<boolean>('open', { required: true })
// The dialog only asks: the page gives the reading back (frontend rule §2)
const emit = defineEmits<{ confirm: [auth: { password: string; justification: string }] }>()

const justification = ref('')
const password = ref('')
const submitted = ref(false)

// Closing cleans the form: the password never stays between openings
watch(open, (isOpen) => {
  if (isOpen) return
  justification.value = ''
  password.value = ''
  submitted.value = false
})
watch(
  () => passwordError,
  (refused) => {
    if (refused) password.value = ''
  },
)

const hours = computed(() => (use ? hoursSince(use.used_at, now) : 0))
const justificationError = computed(() => {
  if (!submitted.value) return undefined
  const text = justification.value.trim()
  if (text.length < JUSTIFICATION_MIN) return 'Escreva ao menos 10 caracteres.'
  return undefined
})
const passwordMissing = computed(() => (submitted.value && !password.value ? 'Informe sua senha.' : undefined))

function confirm(): void {
  submitted.value = true
  if (busy || justificationError.value || !password.value) return
  emit('confirm', { password: password.value, justification: justification.value.trim() })
}
</script>

<template>
  <!-- D06: the admin gives back a reading past the time limit, with a password (count decision 139) -->
  <BaseDialog
    v-model:open="open"
    title="Devolver leitura"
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
          {{ formatQuantity(use.remaining_quantity, use.unit) }}
          <template v-if="use.reference"> · dentro da {{ use.reference.code }}</template>
        </p>
      </div>

      <BaseAlert tone="warning" data-part="late-warning">
        Passaram {{ hours }} {{ hours === 1 ? 'hora' : 'horas' }} da leitura. A porção volta a "Guardada" e ficam registrados os dois
        nomes. Confira se ela está mesmo na geladeira.
      </BaseAlert>

      <BaseField label="Justificativa" hint="Mínimo de 10 caracteres." :error="justificationError" required>
        <BaseTextarea
          :model-value="justification"
          name="justification"
          :rows="3"
          counter
          :maxlength="JUSTIFICATION_MAX"
          @update:model-value="justification = $event ?? ''"
        />
      </BaseField>

      <BaseField label="Sua senha" hint="Confirme com a senha da sua conta." :error="passwordError ?? passwordMissing" required>
        <BasePasswordInput :model-value="password" name="password" autocomplete="current-password" @update:model-value="password = $event ?? ''" />
      </BaseField>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="busy" @click="open = false">Cancelar</BaseButton>
      <BaseButton :leading-icon="Undo2" :loading="busy" :disabled="busy" @click="confirm">Devolver ao estoque</BaseButton>
    </template>
  </BaseDialog>
</template>
