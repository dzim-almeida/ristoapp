<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseButton, BaseDialog, BaseField, BaseTextarea } from '@/shared/components'

import { REASON_MAX } from '../constants'
import { cancelDaySchema } from '../schemas/cancel-day.schema'
import { weekdayDay } from '../utils'

const { routineName, date, overdue = false, pending = false } = defineProps<{
  routineName: string
  /** The startable date of the routine (D6). */
  date: string
  overdue?: boolean
  pending?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [reason: string] }>()

const reason = ref('')
const touched = ref(false)
const check = computed(() => cancelDaySchema.safeParse({ reason: reason.value }))
// The short reason only disables the button; the message appears after leaving the field
const reasonError = computed(() => (touched.value && !check.value.success ? check.value.error.issues[0]?.message : undefined))
const subtitle = computed(() => `${routineName} · ${weekdayDay(date)}/${date.slice(0, 4)} · ${overdue ? 'Ocorrência atrasada' : 'Ocorrência de hoje'}`)

function confirm(): void {
  if (check.value.success) emit('confirm', check.value.data.reason)
}

watch(open, (isOpen) => {
  if (isOpen) return
  reason.value = ''
  touched.value = false
})
</script>

<template>
  <BaseDialog v-model:open="open" title="Cancelar o dia desta rotina?" :description="subtitle" :dismissible="!pending">
    <div class="flex flex-col gap-4">
      <BaseField label="Motivo" :error="reasonError" required>
        <BaseTextarea
          v-model="reason"
          name="reason"
          :rows="4"
          counter
          :maxlength="REASON_MAX"
          placeholder="Explique por que este dia não será contado..."
          @blur="touched = true"
        />
      </BaseField>
      <p class="text-sm text-text-muted">
        O dia fica registrado como cancelado e deixa de contar como "não realizada". A rotina segue normalmente nas próximas datas.
      </p>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :disabled="!check.success" :loading="pending" @click="confirm">Cancelar o dia</BaseButton>
    </template>
  </BaseDialog>
</template>
