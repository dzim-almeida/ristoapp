<script setup lang="ts">
import { BaseBadge } from '@/shared/components'

const { active } = defineProps<{ active: boolean }>()
</script>

<template>
  <BaseBadge :tone="active ? 'success' : 'neutral'" dot>{{ active ? 'Ativa' : 'Inativa' }}</BaseBadge>
</template>
