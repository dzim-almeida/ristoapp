<script setup lang="ts">
import { ChevronDown, TriangleAlert, Undo2 } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { BaseButton, BaseDropdownMenu, BaseDropdownMenuItem } from '@/shared/components'

import { SHORTFALLS_ROUTE_NAME } from '../constants'
import type { PostingDetail } from '../types'
import { formatDateAt, formatPeriod } from '../utils'
import PostingStatusBadge from './PostingStatusBadge.vue'

const { posting, canReverse = false } = defineProps<{
  posting: PostingDetail
  /** The reversal dialog arrives with Sales 15: until then the button is not drawn (D7). */
  canReverse?: boolean
}>()

const emit = defineEmits<{ reverse: [] }>()

const router = useRouter()
const confirmed = computed(() => posting.status === 'confirmed')
const showsShortfalls = computed(() => confirmed.value && posting.shortfalls_pending > 0 && router.hasRoute(SHORTFALLS_ROUTE_NAME))
const subtitle = computed(() => {
  const period = formatPeriod(posting.period_start, posting.period_end)
  const when = formatDateAt(posting.confirmed_at)
  return posting.source === 'file'
    ? `Vendas de ${period} · enviado em ${when} por ${posting.created_by_name}`
    : `Registro manual de ${period} · lançado em ${when} por ${posting.created_by_name}`
})
</script>

<template>
  <div class="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
    <div class="min-w-0">
      <div class="flex flex-wrap items-center gap-3">
        <h1 id="posting-title" class="text-3xl font-bold tracking-tight text-text">Lançamento {{ posting.code }}</h1>
        <PostingStatusBadge :status="posting.status" />
      </div>
      <p data-part="subtitle" class="mt-1 text-sm text-text-muted">{{ subtitle }}</p>
    </div>
    <!-- One "Ações" menu, as the item detail of the stock (user review 2026-11-20) -->
    <BaseDropdownMenu v-if="confirmed && (showsShortfalls || canReverse)" align="end" width="md">
      <template #trigger>
        <BaseButton variant="secondary" :trailing-icon="ChevronDown" data-part="actions">Ações</BaseButton>
      </template>
      <BaseDropdownMenuItem v-if="showsShortfalls" :icon="TriangleAlert" :to="{ name: SHORTFALLS_ROUTE_NAME }">
        Resolver divergências ({{ posting.shortfalls_pending }})
      </BaseDropdownMenuItem>
      <BaseDropdownMenuItem v-if="canReverse" :icon="Undo2" @select="emit('reverse')">Estornar lançamento</BaseDropdownMenuItem>
    </BaseDropdownMenu>
  </div>
</template>
