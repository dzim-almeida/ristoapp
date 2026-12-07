<script setup lang="ts">
// The label of the time a card shows, for the cards that do not follow a cycle ("Hoje", "Ficha atual")
import { BaseBadge } from '@/shared/components'

defineProps<{ text: string }>()
</script>

<template>
  <BaseBadge tone="neutral" size="sm">{{ text }}</BaseBadge>
</template>
