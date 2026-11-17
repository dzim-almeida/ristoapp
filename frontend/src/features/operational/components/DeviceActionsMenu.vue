<script setup lang="ts">
import { Ban, EllipsisVertical, KeyRound } from '@lucide/vue'

import { BaseDropdownMenu, BaseDropdownMenuItem, BaseIconButton } from '@/shared/components'

import type { Device, DeviceAction } from '../types'

const { device, disabled = false } = defineProps<{ device: Device; disabled?: boolean }>()

// The menu only asks: the screen confirms and calls the API
const emit = defineEmits<{ request: [action: DeviceAction, device: Device] }>()
</script>

<template>
  <BaseDropdownMenu align="end" width="md">
    <template #trigger>
      <BaseIconButton :icon="EllipsisVertical" :label="`Ações para ${device.name}`" :disabled="disabled" />
    </template>
    <!-- Every status: it also reactivates a revoked device (decision 54) -->
    <BaseDropdownMenuItem :icon="KeyRound" @select="emit('request', 'new-code', device)">Gerar novo código</BaseDropdownMenuItem>
    <BaseDropdownMenuItem v-if="device.status !== 'revoked'" :icon="Ban" @select="emit('request', 'revoke', device)">
      Revogar
    </BaseDropdownMenuItem>
  </BaseDropdownMenu>
</template>
