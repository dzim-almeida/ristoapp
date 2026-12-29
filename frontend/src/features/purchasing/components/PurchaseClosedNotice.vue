<script setup lang="ts">
import { BaseAlert } from '@/shared/components'

defineProps<{ text: string }>()
</script>

<template>
  <BaseAlert tone="neutral" data-part="closed-notice">{{ text }}</BaseAlert>
</template>
