<script setup lang="ts">
// Error card of a section (Dashboard 07 §7.3, frame S5): retries that section only
import { CircleAlert, RotateCw } from '@lucide/vue'

import { BaseButton, BaseIconTile } from '@/shared/components'

defineProps<{ errorTitle: string; loading?: boolean }>()
defineEmits<{ retry: [] }>()
</script>

<template>
  <div class="flex flex-col gap-4 rounded-xl border border-danger-border bg-surface p-4 sm:flex-row sm:items-center sm:justify-between">
    <div class="flex items-start gap-3">
      <!-- Tone amber: BaseIconTile has no "danger" tone yet (divergence registered in the spec) -->
      <BaseIconTile :icon="CircleAlert" tone="amber" />
      <div class="flex flex-col gap-1">
        <p class="font-semibold text-text">Não foi possível carregar {{ errorTitle }}</p>
        <p class="text-sm text-text-muted">Os outros blocos continuam atualizados. Verifique a conexão e tente de novo.</p>
      </div>
    </div>
    <BaseButton variant="primary" size="sm" :leading-icon="RotateCw" :loading="loading" @click="$emit('retry')">
      Tentar novamente
    </BaseButton>
  </div>
</template>
