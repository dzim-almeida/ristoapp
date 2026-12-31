<script setup lang="ts">
// The frame of a block of the count report (Stock-Count 67): each one loads and fails by itself.
import { RefreshCw } from '@lucide/vue'
import { useId } from 'vue'

import { BaseAlert, BaseButton, BaseSkeleton } from '@/shared/components'

const { title, subtitle, loading = false, error = false } = defineProps<{
  title: string
  subtitle?: string
  loading?: boolean
  error?: boolean
}>()
const emit = defineEmits<{ retry: [] }>()

const titleId = `report-block-${useId()}`
</script>

<template>
  <section :aria-labelledby="titleId" :aria-busy="loading" class="flex flex-col gap-5 rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
    <header class="flex flex-col gap-0.5">
      <h2 :id="titleId" class="font-semibold text-text">{{ title }}</h2>
      <p v-if="subtitle" class="text-xs text-text-muted">{{ subtitle }}</p>
    </header>
    <BaseAlert v-if="error" data-part="block-error" tone="danger">
      Não foi possível carregar esta parte do relatório.
      <template #actions>
        <BaseButton variant="secondary" size="sm" :leading-icon="RefreshCw" @click="emit('retry')">Tentar novamente</BaseButton>
      </template>
    </BaseAlert>
    <BaseSkeleton v-else-if="loading" width="w-full" height="h-40" />
    <slot v-else />
  </section>
</template>
