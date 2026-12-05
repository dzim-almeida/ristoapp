<script setup lang="ts">
import { Check, CircleX } from '@lucide/vue'

import { BaseBadge, type BadgeTone } from '@/shared/components'

import type { PostingStatus } from '../types'

const { status } = defineProps<{ status: PostingStatus }>()

// The frames K01 and K05: confirmed in green with a check, cancelled in gray (Sales 21; the API keeps `reversed`, D1)
const TONES: Record<PostingStatus, BadgeTone> = { confirmed: 'success', reversed: 'neutral' }
const LABELS: Record<PostingStatus, string> = { confirmed: 'Confirmado', reversed: 'Cancelado' }
const ICONS = { confirmed: Check, reversed: CircleX }
</script>

<template>
  <BaseBadge :tone="TONES[status]" :icon="ICONS[status]" shape="pill" size="sm" data-part="status">{{ LABELS[status] }}</BaseBadge>
</template>
