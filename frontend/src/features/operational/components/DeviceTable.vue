<script setup lang="ts">
import { BaseBadge, BaseButton, BaseEmptyState, BaseSkeleton, BaseTable, type BadgeTone, type TableColumn } from '@/shared/components'

import { DEVICE_STATUS_LABELS } from '../constants'
import type { Device, DeviceAction, DeviceStatus } from '../types'
import { formatDateTime } from '../utils'
import DeviceActionsMenu from './DeviceActionsMenu.vue'

const { devices, loading = false, error = null, actionsDisabled = false } = defineProps<{
  devices: Device[]
  loading?: boolean
  /** Message of the failed load. */
  error?: string | null
  actionsDisabled?: boolean
}>()

const emit = defineEmits<{ request: [action: DeviceAction, device: Device]; retry: [] }>()

const COLUMNS: TableColumn[] = [
  { key: 'name', label: 'Dispositivo' },
  { key: 'status', label: 'Situação' },
  { key: 'pairedAt', label: 'Pareado em' },
  { key: 'lastSeenAt', label: 'Último uso' },
  { key: 'actions', label: 'Ações', hideLabel: true, align: 'end' },
]

const TONES: Record<DeviceStatus, BadgeTone> = { pending: 'info', active: 'success', revoked: 'neutral' }
const NEVER_USED = 'Nunca usado'
</script>

<template>
  <div>
    <!-- Tablet and desktop: a table with the "⋯" menu per row -->
    <div class="hidden md:block [&>div]:rounded-none [&>div]:border-0">
      <BaseTable
        :columns="COLUMNS"
        :rows="devices"
        :row-key="(device: Device) => device.id"
        caption="Dispositivos operacionais"
        :loading="loading"
        :row-muted="(device: Device) => device.status === 'revoked'"
      >
        <template #cell-name="{ row }">
          <span class="font-semibold text-text">{{ row.name }}</span>
        </template>
        <template #cell-status="{ row }">
          <BaseBadge :tone="TONES[row.status]">{{ DEVICE_STATUS_LABELS[row.status] }}</BaseBadge>
        </template>
        <template #cell-pairedAt="{ row }">
          <span class="text-xs font-medium text-text-muted">{{ formatDateTime(row.paired_at) }}</span>
        </template>
        <template #cell-lastSeenAt="{ row }">
          <span class="text-xs font-medium text-text-muted">{{ formatDateTime(row.last_seen_at, NEVER_USED) }}</span>
        </template>
        <template #cell-actions="{ row }">
          <div class="flex justify-end">
            <DeviceActionsMenu :device="row" :disabled="actionsDisabled" @request="(action, device) => emit('request', action, device)" />
          </div>
        </template>
        <template #empty>
          <BaseEmptyState v-if="error" title="Não foi possível carregar os dispositivos" :description="error" as="h3">
            <template #actions><BaseButton variant="secondary" @click="emit('retry')">Tentar de novo</BaseButton></template>
          </BaseEmptyState>
          <BaseEmptyState
            v-else
            title="Nenhum dispositivo cadastrado"
            description="Cadastre o tablet ou o celular da cozinha para os cozinheiros usarem o Modo Operacional."
            as="h3"
          />
        </template>
      </BaseTable>
    </div>

    <!-- Phone: stacked cards, the menu always visible (decision 37) -->
    <div class="md:hidden">
      <div v-if="loading" class="flex flex-col gap-3 p-4" aria-busy="true">
        <BaseSkeleton v-for="index in 3" :key="index" shape="block" />
      </div>
      <div v-else-if="devices.length === 0" class="p-4">
        <BaseEmptyState v-if="error" title="Não foi possível carregar os dispositivos" :description="error" as="h3">
          <template #actions><BaseButton variant="secondary" @click="emit('retry')">Tentar de novo</BaseButton></template>
        </BaseEmptyState>
        <BaseEmptyState v-else title="Nenhum dispositivo cadastrado" description="Cadastre o tablet ou o celular da cozinha." as="h3" />
      </div>
      <ul v-else class="divide-y divide-divider" aria-label="Dispositivos operacionais">
        <li
          v-for="device in devices"
          :key="device.id"
          data-testid="device-card"
          class="flex items-start gap-3 p-4"
          :class="{ 'opacity-70': device.status === 'revoked' }"
        >
          <div class="flex min-w-0 flex-1 flex-col gap-2">
            <div class="flex flex-wrap items-center gap-2">
              <span class="min-w-0 font-semibold break-words text-text">{{ device.name }}</span>
              <BaseBadge :tone="TONES[device.status]">{{ DEVICE_STATUS_LABELS[device.status] }}</BaseBadge>
            </div>
            <dl class="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
              <dt class="text-text-muted">Pareado em</dt>
              <dd class="font-medium text-text-body">{{ formatDateTime(device.paired_at) }}</dd>
              <dt class="text-text-muted">Último uso</dt>
              <dd class="font-medium text-text-body">{{ formatDateTime(device.last_seen_at, NEVER_USED) }}</dd>
            </dl>
          </div>
          <DeviceActionsMenu :device="device" :disabled="actionsDisabled" @request="(action, item) => emit('request', action, item)" />
        </li>
      </ul>
    </div>
  </div>
</template>
