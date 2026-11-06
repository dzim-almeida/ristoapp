<script setup lang="ts">
import { CircleX, PackageCheck, TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseStatCard } from '@/shared/components'

import type { SeparationsSummary } from '../types'

const { summary, loading, error } = defineProps<{
  summary: SeparationsSummary | null
  loading: boolean
  error: boolean
}>()

const unavailable = computed(() => error || !summary)
</script>

<template>
  <div class="@container">
    <!-- Preview "Separação": three cards, as the other pages of Produções -->
    <ul data-part="separation-summary" class="grid grid-cols-1 gap-4 @3xl:grid-cols-3">
      <li>
        <BaseStatCard label="Insumos separados" :value="unavailable ? '—' : summary!.items_count" :icon="PackageCheck" tone="success" :loading="loading" />
      </li>
      <li>
        <BaseStatCard
          label="Faltam para as OPs pendentes"
          :value="unavailable ? '—' : summary!.short_items_count"
          :icon="TriangleAlert"
          tone="amber"
          :loading="loading"
        />
      </li>
      <li>
        <BaseStatCard label="Vencidos na separação" :value="unavailable ? '—' : summary!.expired_count" :icon="CircleX" tone="brand" :loading="loading" />
      </li>
    </ul>
  </div>
</template>
