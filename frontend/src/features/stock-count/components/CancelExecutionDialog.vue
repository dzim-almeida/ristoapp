<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import { BaseButton, BaseDialog, BaseField, BaseTextarea } from '@/shared/components'

import { EXECUTION_STATUS_BADGES, REASON_MAX } from '../constants'
import { cancelExecutionSchema } from '../schemas/execution-actions.schema'
import type { ExecutionListEntry } from '../types'
import { executionOriginText } from '../utils'

const { execution, pending = false } = defineProps<{
  execution: ExecutionListEntry
  pending?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [reason: string] }>()

const reason = ref('')
const touched = ref(false)
const check = computed(() => cancelExecutionSchema.safeParse({ reason: reason.value }))
const reasonError = computed(() => (touched.value && !check.value.success ? check.value.error.issues[0]?.message : undefined))
const subtitle = computed(() => `${executionOriginText(execution)} · ${EXECUTION_STATUS_BADGES[execution.status].label}`)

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
  <BaseDialog v-model:open="open" :title="`Cancelar a contagem ${execution.code}?`" :description="subtitle" :dismissible="!pending">
    <div class="flex flex-col gap-4">
      <p class="text-sm text-text-body">As medições e o histórico ficam guardados. A contagem passa a Cancelada e não pode ser retomada.</p>
      <BaseField label="Motivo" :error="reasonError" required>
        <BaseTextarea
          v-model="reason"
          name="reason"
          :rows="4"
          counter
          :maxlength="REASON_MAX"
          placeholder="Explique por que a contagem será cancelada..."
          @blur="touched = true"
        />
      </BaseField>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :disabled="!check.success" :loading="pending" @click="confirm">Cancelar contagem</BaseButton>
    </template>
  </BaseDialog>
</template>
