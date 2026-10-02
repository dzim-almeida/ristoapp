<script setup lang="ts">
import { BaseBadge } from '@/shared/components'

import type { MemberStatus } from '../types'
import { STATUS_PRESENTATION } from './role-presentation'

const { status } = defineProps<{ status: MemberStatus }>()
</script>

<template>
  <BaseBadge data-part="status" shape="pill" uppercase dot :tone="STATUS_PRESENTATION[status].tone">
    <!-- Written normally and uppercased by CSS: screen readers read words, not letters -->
    {{ STATUS_PRESENTATION[status].label }}
  </BaseBadge>
</template>
