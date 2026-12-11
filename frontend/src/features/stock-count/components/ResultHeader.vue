<script setup lang="ts">
import { ClipboardPlus, FileText, Info } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { BaseAlert, BaseButton } from '@/shared/components'

import { REPORT_ROUTE_NAME } from '../constants'
import type { Execution } from '../types'
import { executionOriginText, formatDate, instantTime } from '../utils'
import ExecutionMenu from './ExecutionMenu.vue'
import StatusBadge from './StatusBadge.vue'

const { execution, isAdmin, isResponsible } = defineProps<{
  execution: Execution
  isAdmin: boolean
  isResponsible: boolean
}>()

const emit = defineEmits<{ correct: []; reverse: [] }>()

const router = useRouter()
const title = computed(() => executionOriginText(execution))
const moment = (at: string) => `${formatDate(at).slice(0, 5)} às ${instantTime(at)}`
const message = computed(() => {
  // F10: the reversal says who undid it; F07: the validation wrote off the stock (decision 114)
  if (execution.status === 'completed' && execution.reversed_at) {
    return `Estornada por ${execution.reversed_by_name ?? 'o administrador'} em ${moment(execution.reversed_at)}.`
  }
  if (execution.status === 'completed' && execution.validated_at) {
    return `Validada por ${execution.validated_by_name ?? 'o administrador'} em ${moment(execution.validated_at)}. O estoque foi baixado.`
  }
  if (execution.status === 'awaiting_validation') {
    return isResponsible
      ? 'Você enviou esta contagem. O administrador vai conferir e validar. Aqui você só consulta o resultado.'
      : 'Esta contagem foi enviada. O administrador vai conferir e validar. Aqui você só consulta o resultado.'
  }
  return null
})
const completed = computed(() => execution.status === 'completed')
const reversed = computed(() => completed.value && Boolean(execution.reversed_at))
// "Ver relatório" waits for the report route; the report has money, so admin only (Stock-Count 21 D4);
// a reversed count is no cut of CMV
const reportRoute = computed(() =>
  isAdmin && completed.value && !reversed.value && router.hasRoute(REPORT_ROUTE_NAME) ? { name: REPORT_ROUTE_NAME, params: { executionId: execution.id } } : null,
)
// F10: the correction stays in the header of a reversed count, as a button
const correctButton = computed(() => isAdmin && reversed.value && !execution.corrected_by)
</script>

<template>
  <header class="flex flex-col gap-3">
    <div class="flex flex-wrap items-start justify-between gap-4">
      <div class="flex flex-wrap items-center gap-3">
        <h1 id="result-title" class="text-2xl font-bold tracking-tight text-text">{{ title }}</h1>
        <span data-part="code" class="rounded-md border border-border bg-surface-muted px-2 py-0.5 font-mono text-xs text-text-body">{{ execution.code }}</span>
        <StatusBadge kind="execution" :status="execution.status" :reversed="reversed" />
      </div>
      <div class="flex w-full items-center gap-3 sm:w-auto">
        <BaseButton v-if="correctButton" variant="secondary" :leading-icon="ClipboardPlus" class="flex-1 sm:flex-none" @click="emit('correct')">
          Contagem corretiva
        </BaseButton>
        <BaseButton v-if="reportRoute" :leading-icon="FileText" class="flex-1 sm:flex-none" @click="router.push(reportRoute)">Ver relatório</BaseButton>
        <ExecutionMenu
          v-if="isAdmin && completed && !reversed"
          :execution="execution"
          is-admin
          @correct="emit('correct')"
          @reverse="emit('reverse')"
        />
      </div>
    </div>
    <p v-if="message" data-part="result-message" class="text-sm text-text-muted">{{ message }}</p>
    <BaseAlert v-if="!isAdmin" data-part="values-notice" tone="neutral" :icon="Info">
      Só o administrador confere e valida. Você vê o resultado em modo de leitura.
    </BaseAlert>
  </header>
</template>
