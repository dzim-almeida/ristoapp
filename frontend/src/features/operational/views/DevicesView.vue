<script setup lang="ts">
import { Plus } from '@lucide/vue'
import { computed } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseConfirmDialog } from '@/shared/components'
import PageActions from '@/shared/layout/MainLayout/PageActions.vue'

import DeviceCreateDialog from '../components/DeviceCreateDialog.vue'
import DeviceTable from '../components/DeviceTable.vue'
import PairingCodeDialog from '../components/PairingCodeDialog.vue'
import SecurityAlerts from '../components/SecurityAlerts.vue'
import { useDeviceActions } from '../composables/useDeviceActions'
import { useDevices } from '../composables/useDevices'

const { devices, alerts } = useDevices()
const actions = useDeviceActions()

const loadError = computed(() => (devices.error.value ? toApiError(devices.error.value).message : null))
const alertsError = computed(() => (alerts.error.value ? toApiError(alerts.error.value).message : null))

const confirmOpen = computed({
  get: () => actions.confirmation.value !== null,
  set: (value) => {
    if (!value) actions.cancel()
  },
})
</script>

<template>
  <div class="flex flex-col gap-6">
    <!-- The title and the description come from the route, drawn by the settings layout (NAV-03 revision 2) -->
    <PageActions>
      <BaseButton :leading-icon="Plus" class="w-full sm:w-auto" @click="actions.openCreate">Cadastrar dispositivo</BaseButton>
    </PageActions>

    <div class="overflow-hidden rounded-2xl border border-border/90 bg-surface shadow-field">
      <DeviceTable
        :devices="loadError ? [] : (devices.data.value ?? [])"
        :loading="devices.isPending.value"
        :error="loadError"
        :actions-disabled="actions.busy.value"
        @request="actions.request"
        @retry="devices.refetch()"
      />
    </div>

    <SecurityAlerts :alerts="alerts.data.value ?? []" :loading="alerts.isPending.value" :error="alertsError" />

    <DeviceCreateDialog
      v-model:open="actions.createOpen.value"
      :name-error="actions.nameError.value"
      :error="actions.createError.value"
      :pending="actions.busy.value"
      @save="actions.create"
    />

    <PairingCodeDialog
      :code="actions.shown.value?.code ?? null"
      :device-name="actions.shown.value?.deviceName ?? ''"
      :pending="actions.busy.value"
      @close="actions.closeCode"
      @regenerate="actions.regenerate"
    />

    <BaseConfirmDialog
      v-model:open="confirmOpen"
      :title="actions.confirmation.value?.title ?? ''"
      :confirm-label="actions.confirmation.value?.confirmLabel ?? ''"
      :tone="actions.confirmation.value?.tone"
      :loading="actions.busy.value"
      @confirm="actions.confirm"
    >
      <p>{{ actions.confirmation.value?.body }}</p>
      <BaseAlert v-if="actions.dialogError.value" tone="danger" live class="mt-4">{{ actions.dialogError.value }}</BaseAlert>
    </BaseConfirmDialog>
  </div>
</template>
