<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge } from '@/shared/components'

import type { OrderStatus } from '../types'
import { ORDER_STATUS_PRESENTATION } from './order-status-presentation'

const { status } = defineProps<{ status: OrderStatus }>()

const presentation = computed(() => ORDER_STATUS_PRESENTATION[status])
</script>

<template>
  <BaseBadge :tone="presentation.tone" :icon="presentation.icon" shape="pill" class="font-semibold">{{ presentation.label }}</BaseBadge>
</template>
