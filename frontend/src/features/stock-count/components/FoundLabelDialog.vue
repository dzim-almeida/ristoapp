<script setup lang="ts">
// D06c-3b (1845:8229): "Estorno da leitura pelo admin", in the review. The dialog only registers the
// decision on the pending; the reversal and the password go with the validation (Stock-Count 32 D5,
// decision 172). Nothing is written here.
import { Undo2 } from '@lucide/vue'
import { ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog, BaseField, BasePasswordInput, BaseTextarea } from '@/shared/components'

import { REASON_MAX, REASON_MIN } from '../constants'
import { reviewReasonSchema } from '../schemas/review-actions.schema'
import type { Pending } from '../types'
import { quantityText } from '../utils'

const { pending, unit = null } = defineProps<{ pending: Pending; unit?: string | null }>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [reason: string, password: string] }>()

const reason = ref('')
const password = ref('')
const error = ref<string | null>(null)
watch(open, (isOpen) => {
  if (!isOpen) return
  reason.value = ''
  password.value = ''
  error.value = null
})

const subtitle = `${pending.item.name}${pending.label ? ` · ${pending.label.lot_code}` : ''}`
const quantity = () => (pending.quantity ? quantityText(pending.quantity, unit) : 'a porção')

function confirm(): void {
  const parsed = reviewReasonSchema.safeParse(reason.value)
  if (!parsed.success) {
    error.value = parsed.error.issues[0]!.message
    return
  }
  if (password.value.length === 0) {
    error.value = 'Informe a sua senha.'
    return
  }
  emit('confirm', parsed.data, password.value)
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Estorno da leitura pelo admin" :description="subtitle" :icon="Undo2">
    <div class="flex flex-col gap-4">
      <section class="flex flex-col gap-2 rounded-xl border border-border bg-surface-muted/40 p-4">
        <h3 class="text-2xs font-semibold tracking-wide text-text-muted uppercase">O que acontece ao confirmar</h3>
        <ol class="flex flex-col gap-2 text-sm text-text">
          <li>
            <span class="font-semibold">1. A decisão é registrada.</span>
            O estorno da leitura de {{ quantity() }} fica registrado na pendência.
          </li>
          <li>
            <span class="font-semibold">2. O lançamento sai na validação.</span>
            O estorno é gravado junto com a contagem. A porção volta a "Guardada" quando a contagem for validada.
          </li>
        </ol>
      </section>
      <BaseField label="Justificativa" :hint="`Mínimo de ${REASON_MIN} caracteres.`" :error="error ?? undefined">
        <BaseTextarea v-model="reason" :maxlength="REASON_MAX" :invalid="!!error" @update:model-value="error = null" />
      </BaseField>
      <BaseField label="Sua senha">
        <BasePasswordInput v-model="password" autocomplete="current-password" />
      </BaseField>
      <BaseAlert tone="neutral">A senha é conferida na validação, junto com o estorno.</BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" @click="open = false">Cancelar</BaseButton>
      <BaseButton :leading-icon="Undo2" @click="confirm">Registrar estorno</BaseButton>
    </template>
  </BaseDialog>
</template>
