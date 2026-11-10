<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge } from '@/shared/components'

import type { LotStatus } from '../types'
import { LOT_STATUS_PRESENTATION } from './lot-presentation'

const { status } = defineProps<{ status: LotStatus }>()

const presentation = computed(() => LOT_STATUS_PRESENTATION[status])
</script>

<template>
  <BaseBadge :tone="presentation.tone" :icon="presentation.icon" shape="pill" class="font-semibold whitespace-nowrap">
    {{ presentation.label }}
  </BaseBadge>
</template>
