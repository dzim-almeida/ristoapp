<script setup lang="ts">
import { RefreshCw } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton, BaseDialog } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { EXECUTION_STATUS_BADGES } from '../constants'
import type { Execution, ResultSummary } from '../types'
import { adjustmentTone, executionOriginText, formatSigned } from '../utils'
import AccuracyValue from './AccuracyValue.vue'

const { execution, summary, moved, accepted, pending = false, error = null } = defineProps<{
  execution: Execution
  summary: ResultSummary
  /** Moved items and how many were accepted on this screen. */
  moved: number
  accepted: number
  pending?: boolean
  error?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [] }>()

const subtitle = computed(
  () => `${execution.code} · ${EXECUTION_STATUS_BADGES[execution.status].label} · ${executionOriginText(execution)} · ${summary.items_counted} itens conferidos`,
)
const colors = { danger: 'text-danger-text', success: 'text-success-text', neutral: 'text-text' }
</script>

<template>
  <BaseDialog v-model:open="open" :title="`Validar a contagem ${execution.code}?`" :description="subtitle" :dismissible="!pending">
    <div class="flex flex-col gap-4">
      <dl data-part="validate-summary" class="grid grid-cols-3 gap-3 rounded-xl border border-border bg-surface-muted/40 p-4">
        <div>
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Acuracidade</dt>
          <dd class="text-lg font-bold">
            <AccuracyValue :accuracy="summary.accuracy" :text="summary.accuracy === null ? '—' : `${formatDecimal(summary.accuracy, { maxPlaces: 0 })}%`" />
          </dd>
        </div>
        <div v-if="summary.net_value !== undefined">
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Líquido</dt>
          <dd :class="['text-lg font-bold', colors[adjustmentTone(summary.net_value)]]">{{ formatSigned(summary.net_value, 'money') }}</dd>
        </div>
        <div>
          <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Movimentados aceitos</dt>
          <dd class="text-lg font-bold text-text">{{ accepted }} de {{ moved }}</dd>
        </div>
      </dl>
      <p class="text-sm text-text-body">Depois de validada, a contagem não muda mais. Se achar um erro, abra uma contagem corretiva.</p>
      <p class="text-sm text-text-muted">Validar não altera o saldo do estoque. Para corrigir o saldo, use "Ajustar estoque" no resultado.</p>
      <BaseAlert v-if="error" tone="danger" live>
        {{ error }}
        <template #actions>
          <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" @click="emit('confirm')">Tentar novamente</BaseButton>
        </template>
      </BaseAlert>
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Voltar</BaseButton>
      <BaseButton :loading="pending" @click="emit('confirm')">Validar contagem</BaseButton>
    </template>
  </BaseDialog>
</template>
