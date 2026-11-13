<script setup lang="ts">
import { ShieldAlert } from '@lucide/vue'

import { BaseEmptyState, BaseSkeleton } from '@/shared/components'

import type { SecurityAlert } from '../types'
import { describeAlert, formatDateTime } from '../utils'

const { alerts, loading = false, error = null } = defineProps<{
  alerts: SecurityAlert[]
  loading?: boolean
  error?: string | null
}>()
</script>

<template>
  <section aria-labelledby="security-alerts-title" class="flex flex-col gap-3">
    <div>
      <h2 id="security-alerts-title" class="text-base font-semibold text-text">Alertas de bloqueio</h2>
      <p class="text-sm text-text-muted">PINs bloqueados por excesso de erros nos últimos 7 dias.</p>
    </div>
    <div v-if="loading" class="flex flex-col gap-2" aria-busy="true">
      <BaseSkeleton v-for="index in 2" :key="index" shape="block" height="h-14" />
    </div>
    <p v-else-if="error" class="text-sm text-danger-text">{{ error }}</p>
    <div v-else-if="alerts.length === 0" class="rounded-2xl border border-border/90 bg-surface p-4">
      <BaseEmptyState title="Nenhum bloqueio nos últimos 7 dias" description="Os bloqueios de PIN de cozinheiros e de aparelhos aparecem aqui." as="h3" />
    </div>
    <ul v-else class="flex flex-col gap-2">
      <li
        v-for="(alert, index) in alerts"
        :key="index"
        class="flex items-start gap-3 rounded-xl border border-amber-border bg-amber-soft p-4"
      >
        <ShieldAlert class="mt-0.5 size-5 shrink-0 text-amber" aria-hidden="true" />
        <div class="min-w-0">
          <p class="text-sm font-semibold break-words text-text">{{ describeAlert(alert) }}</p>
          <p class="text-xs text-text-body">
            {{ formatDateTime(alert.created_at) }}<template v-if="alert.type === 'operator_blocked'"> · {{ alert.device_name }}</template>
          </p>
        </div>
      </li>
    </ul>
  </section>
</template>
