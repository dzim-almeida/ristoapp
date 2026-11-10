<script setup lang="ts">
import { BaseAlert, BaseConfirmDialog } from '@/shared/components'

import type { SeparationEntry, SeparationGroup } from '../types'
import { formatQuantity } from '../utils'

const { group, entry, busy = false, error = null } = defineProps<{
  group: SeparationGroup
  entry: SeparationEntry
  busy?: boolean
  error?: string | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ confirm: [] }>()
</script>

<template>
  <BaseConfirmDialog v-model:open="open" title="Registrar perda do separado vencido?" confirm-label="Registrar perda" tone="danger" :loading="busy" @confirm="emit('confirm')">
    <p>
      Lançar perda de {{ formatQuantity(entry.quantity, group.item.unit) }} do {{ group.item.name }}
      <template v-if="entry.lot">({{ entry.lot.code }})</template> com o motivo "Validade vencida"?
    </p>
    <BaseAlert v-if="error" tone="danger" live class="mt-4">{{ error }}</BaseAlert>
  </BaseConfirmDialog>
</template>
