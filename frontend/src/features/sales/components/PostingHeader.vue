<script setup lang="ts">
import { Undo2 } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseButton } from '@/shared/components'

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
    <div v-if="confirmed && (showsShortfalls || canReverse)" class="flex flex-wrap gap-3">
      <RouterLink v-if="showsShortfalls" v-slot="{ navigate }" :to="{ name: SHORTFALLS_ROUTE_NAME }" custom>
        <BaseButton variant="secondary" size="sm" data-part="resolve" @click="navigate">Resolver divergências ({{ posting.shortfalls_pending }})</BaseButton>
      </RouterLink>
      <BaseButton v-if="canReverse" variant="secondary" size="sm" :leading-icon="Undo2" data-part="reverse" @click="emit('reverse')">Estornar lançamento</BaseButton>
    </div>
  </div>
</template>
