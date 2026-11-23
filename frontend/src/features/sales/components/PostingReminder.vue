<script setup lang="ts">
import { Clock } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import type { SalesStatus } from '../types'
import { daysAgoLabel, formatDay } from '../utils'

const { status } = defineProps<{ status: SalesStatus }>()
// The page navigates: a component never does (frontend rule §2)
const emit = defineEmits<{ post: [] }>()

// Shown when overdue, and also when nothing was posted yet: then the backend says
// overdue = false and the screen decides (D3)
const reminder = computed(() => {
  if (status.posted_until === null) {
    return {
      title: 'Nenhuma venda lançada ainda',
      body: 'O saldo do estoque não considera as vendas. Lance o primeiro período para começar.',
    }
  }
  if (!status.overdue) return null
  return {
    title: `Última venda lançada ${daysAgoLabel(status.days_behind ?? 0)}`,
    body: `As vendas estão lançadas até ${formatDay(status.posted_until)}. Até lá, o saldo do estoque pode estar desatualizado.`,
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
