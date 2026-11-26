<script setup lang="ts">
import { ClipboardPlus, Info } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import type { Execution } from '../types'
import { executionOriginText, formatDate, instantTime } from '../utils'
import StatusBadge from './StatusBadge.vue'

const { execution, isAdmin, isResponsible } = defineProps<{
  execution: Execution
  isAdmin: boolean
  isResponsible: boolean
}>()

const emit = defineEmits<{ correct: [] }>()

const title = computed(() => `${executionOriginText(execution)} · ${execution.code}`)
const message = computed(() => {
  if (execution.status === 'completed' && execution.validated_at) {
    const at = execution.validated_at
    return `Validada por ${execution.validated_by_name ?? 'o administrador'} em ${formatDate(at).slice(0, 5)} às ${instantTime(at)}. Esta contagem não muda mais.`
  }
  if (execution.status === 'awaiting_validation') {
    return isResponsible
      ? 'Você enviou esta contagem. O administrador vai conferir e validar. Aqui você só consulta o resultado.'
      : 'Esta contagem foi enviada. O administrador vai conferir e validar. Aqui você só consulta o resultado.'
  }
  return null
})
// A correction of a completed count that was not corrected yet (admin, §9.2)
const canCorrect = computed(() => isAdmin && execution.status === 'completed' && !execution.corrected_by)
</script>

<template>
  <header class="flex flex-col gap-3">
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div class="flex flex-wrap items-center gap-3">
        <h1 id="result-title" class="text-2xl font-bold tracking-tight text-text">{{ title }}</h1>
        <StatusBadge kind="execution" :status="execution.status" />
      </div>
      <BaseButton v-if="canCorrect" variant="secondary" :leading-icon="ClipboardPlus" class="w-full sm:w-auto" @click="emit('correct')">
        Contagem corretiva
      </BaseButton>
    </div>
    <p v-if="message" data-part="result-message" class="text-sm text-text-muted">{{ message }}</p>
    <BaseAlert v-if="!isAdmin" data-part="values-notice" tone="neutral" :icon="Info">Valores em R$ e custos aparecem só para o administrador.</BaseAlert>
  </header>
</template>
