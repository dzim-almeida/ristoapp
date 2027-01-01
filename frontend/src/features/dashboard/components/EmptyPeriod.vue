<script setup lang="ts">
// In place of what depends on the period, when it has nothing
import { CalendarX } from '@lucide/vue'

import { BaseButton, BaseEmptyState } from '@/shared/components'

import type { PeriodChoice } from '../types'
import BlockCard from './BlockCard.vue'

defineProps<{ title: string; description?: string; /** There is a complete cycle to go to. */ lastCycle: boolean }>()
defineEmits<{ select: [choice: PeriodChoice] }>()
</script>

<template>
  <BlockCard data-part="empty" class="px-5">
    <BaseEmptyState :icon="CalendarX" :title="title" :description="description" class="py-11! sm:py-11!">
      <template v-if="lastCycle" #actions>
        <BaseButton variant="secondary" @click="$emit('select', { period: 'last_cycle' })">Ver último ciclo</BaseButton>
      </template>
    </BaseEmptyState>
  </BlockCard>
</template>
