<script setup lang="ts">
import { CircleX } from '@lucide/vue'
import { computed } from 'vue'

import { BaseButton } from '@/shared/components'

import type { PostingDetail } from '../types'
import { formatDateAt, formatPeriod } from '../utils'
import PostingStatusBadge from './PostingStatusBadge.vue'

const { posting } = defineProps<{ posting: PostingDetail }>()

const emit = defineEmits<{ cancel: [] }>()

const confirmed = computed(() => posting.status === 'confirmed')
const subtitle = computed(() => {
  const period = formatPeriod(posting.period_start, posting.period_end)
  const when = formatDateAt(posting.confirmed_at)
  if (posting.source === 'manual') return `Registro manual de ${period} · lançado em ${when} por ${posting.created_by_name}`
  const file = posting.file ? ` · ${posting.file.name}` : ''
  return `Vendas de ${period} · lançado em ${when} por ${posting.created_by_name}${file}`
})
</script>

<template>
  <div class="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
    <div class="min-w-0">
      <div class="flex flex-wrap items-center gap-3">
        <h1 id="posting-title" tabindex="-1" class="text-3xl font-bold tracking-tight text-text outline-none"
          >Lançamento <span class="whitespace-nowrap">{{ posting.code }}</span></h1
        >
        <PostingStatusBadge :status="posting.status" />
      </div>
      <p data-part="subtitle" class="mt-1 text-sm break-words text-text-muted">{{ subtitle }}</p>
    </div>
    <!-- The frame K03: the only action, in sight (Sales 21 D2) -->
    <BaseButton v-if="confirmed" variant="secondary" :leading-icon="CircleX" class="self-start" data-part="cancel" @click="emit('cancel')">
      Cancelar lançamento
    </BaseButton>
  </div>
</template>
