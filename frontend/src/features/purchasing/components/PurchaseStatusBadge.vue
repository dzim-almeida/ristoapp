<script setup lang="ts">
import { computed } from 'vue'

import { BaseBadge } from '@/shared/components'

import { PURCHASE_STATUS_BADGES } from '../constants'
import type { PurchaseStatus } from '../types'
import { purchaseStatusKey } from '../utils'

const { purchase } = defineProps<{ purchase: { status: PurchaseStatus; receiving: boolean } }>()

const badge = computed(() => PURCHASE_STATUS_BADGES[purchaseStatusKey(purchase)])
</script>

<template>
  <BaseBadge :tone="badge.tone" dot>{{ badge.label }}</BaseBadge>
</template>
