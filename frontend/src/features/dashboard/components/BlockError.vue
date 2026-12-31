<script setup lang="ts">
// In place of what a route did not answer; the rest of the page goes on (D3)
import { RefreshCw, TriangleAlert } from '@lucide/vue'

import { BaseButton, BaseEmptyState } from '@/shared/components'

import BlockCard from './BlockCard.vue'

const { title = 'Não foi possível carregar este bloco', as = 'h3' } = defineProps<{
  title?: string
  as?: 'h2' | 'h3'
  /** Asking again: the button waits. */
  retrying?: boolean
}>()
defineEmits<{ retry: [] }>()
</script>

<template>
  <BlockCard role="alert" data-part="block-error" class="px-5">
    <BaseEmptyState :as="as" :icon="TriangleAlert" :title="title" description="Verifique sua conexão e tente novamente." class="py-11! sm:py-11!">
      <template #actions>
        <BaseButton variant="secondary" :leading-icon="RefreshCw" :loading="retrying" @click="$emit('retry')">Tentar novamente</BaseButton>
      </template>
    </BaseEmptyState>
  </BlockCard>
</template>
