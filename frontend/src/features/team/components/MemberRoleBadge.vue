<script setup lang="ts">
import { BaseBadge } from '@/shared/components'

import type { MemberRole } from '../types'
import { ROLE_PRESENTATION } from './role-presentation'

const { role, muted = false } = defineProps<{
  role: MemberRole
  /** Inactive row: grey, keeping the icon (the Figma shows it grey). */
  muted?: boolean
}>()
</script>

<template>
  <BaseBadge
    data-part="role"
    size="md"
    :tone="muted ? 'neutral' : ROLE_PRESENTATION[role].tone"
    :icon="ROLE_PRESENTATION[role].icon"
  >
    {{ ROLE_PRESENTATION[role].label }}
  </BaseBadge>
</template>
