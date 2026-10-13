<script setup lang="ts">
import { RefreshCcw } from '@lucide/vue'

import { BaseCard, BaseIconTile } from '@/shared/components'

import { REVERSAL_HELP_TEXT, REVERSAL_HELP_TITLE } from '../constants'
</script>

<template>
  <BaseCard as="aside" aria-labelledby="reversal-help-title">
    <div class="flex items-start gap-4">
      <BaseIconTile :icon="RefreshCcw" tone="amber" />
      <div>
        <h2 id="reversal-help-title" class="text-sm font-semibold text-text">{{ REVERSAL_HELP_TITLE }}</h2>
        <p class="mt-1 text-sm text-text-muted">{{ REVERSAL_HELP_TEXT }}</p>
      </div>
    </div>
  </BaseCard>
</template>
