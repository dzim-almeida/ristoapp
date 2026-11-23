<script setup lang="ts">
import { BaseBadge, type BadgeTone } from '@/shared/components'

import type { PostingStatus } from '../types'

const { status } = defineProps<{ status: PostingStatus }>()

// Reversed in amber, the tone of "Estorno" in Movimentações (Sales 10 §9.5)
const TONES: Record<PostingStatus, BadgeTone> = { confirmed: 'success', reversed: 'amber' }
const LABELS: Record<PostingStatus, string> = { confirmed: 'Confirmado', reversed: 'Estornado' }
</script>

<template>
  <BaseBadge :tone="TONES[status]" shape="pill" size="sm" uppercase dot data-part="status">{{ LABELS[status] }}</BaseBadge>
</template>
