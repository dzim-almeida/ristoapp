<script setup lang="ts">
import { Clock } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import { FREQUENCY_WORDS } from '../constants'
import type { SalesStatus } from '../types'
import { dayMonth, daysAgoLabel } from '../utils'

const { status } = defineProps<{ status: SalesStatus }>()
// The page navigates: a component never does (frontend rule §2)
const emit = defineEmits<{ post: [] }>()

// Shown when overdue, and also when nothing was posted yet: then the backend says overdue = false and
// the screen decides (D3). days_behind already leaves out the days marked as without sales (Sales 40)
const reminder = computed(() => {
  if (status.posted_until === null) {
    return { title: 'Nenhuma venda lançada', body: 'Lance o primeiro período para acompanhar o faturamento.' }
  }
  if (!status.overdue) return null
  return {
    title: `Vendas lançadas até ${dayMonth(status.posted_until)}, ${daysAgoLabel(status.days_behind ?? 0)}`,
    body: `Sua frequência é ${FREQUENCY_WORDS[status.rhythm]}. Lance o período que falta.`,
  }
})
</script>

<template>
  <BaseAlert v-if="reminder" tone="warning" :icon="Clock" data-part="reminder">
    <!-- The action sits in the body: BaseAlert has no action slot yet (UI-14 adds one) -->
    <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
      <div class="min-w-0 flex-1">
        <p data-part="reminder-title" class="font-semibold">{{ reminder.title }}</p>
        <p class="text-xs text-text-body">{{ reminder.body }}</p>
      </div>
      <BaseButton variant="secondary" size="sm" class="self-start sm:self-auto" @click="emit('post')">Lançar vendas</BaseButton>
    </div>
  </BaseAlert>
</template>
