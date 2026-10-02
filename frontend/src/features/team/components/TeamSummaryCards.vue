<script setup lang="ts">
import { Users } from '@lucide/vue'

import { BaseStatCard } from '@/shared/components'

import type { TeamSummary } from '../types'
import { ROLE_PRESENTATION } from './role-presentation'

const { summary, loading, error } = defineProps<{
  summary: TeamSummary | null
  loading: boolean
  /** The error itself shows once, in place of the table: the cards only show "—". */
  error: boolean
}>()

const CARDS = [
  { key: 'total', label: 'Total de Colaboradores', icon: Users, tone: 'neutral' },
  { key: 'admin', label: 'Administradores', icon: ROLE_PRESENTATION.admin.icon, tone: ROLE_PRESENTATION.admin.tone },
  { key: 'stockist', label: 'Estoquistas', icon: ROLE_PRESENTATION.stockist.icon, tone: ROLE_PRESENTATION.stockist.tone },
  { key: 'cook', label: 'Cozinheiros', icon: ROLE_PRESENTATION.cook.icon, tone: ROLE_PRESENTATION.cook.tone },
] as const
</script>

<template>
  <ul data-part="summary" class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
    <!-- Active members, pending included, of the whole company (team agreement, decision 20) -->
    <li v-for="card in CARDS" :key="card.key">
      <BaseStatCard
        :label="card.label"
        :value="error || !summary ? '—' : summary[card.key]"
        :icon="card.icon"
        :tone="card.tone"
        :loading="loading"
      />
    </li>
  </ul>
</template>
