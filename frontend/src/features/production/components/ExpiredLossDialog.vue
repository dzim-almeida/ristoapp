<script setup lang="ts">
import { BaseConfirmDialog } from '@/shared/components'

import type { SeparationEntry, SeparationGroup } from '../types'
import ExpiredLossReview from './ExpiredLossReview.vue'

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
    <ExpiredLossReview :group="group" :entry="entry" :error="error" />
  </BaseConfirmDialog>
</template>
