<script setup lang="ts">
import { BaseBadge, BaseNavCard, type NavCardStatus } from '@/shared/components'

import type { HomeCard } from '../constants'

defineProps<{
  title: string
  cards: HomeCard[]
  /** Status line of each card by route name; null or absent: no line. */
  statuses: Record<string, NavCardStatus | null>
  /** "Admin" badge next to the title (Restaurante). */
  adminOnly?: boolean
}>()
</script>

<template>
  <section :aria-label="title" class="flex flex-col gap-3">
    <h2 class="flex items-center gap-2 text-base font-semibold text-text">
      {{ title }}
      <BaseBadge v-if="adminOnly" size="sm">Admin</BaseBadge>
    </h2>
    <ul class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <li v-for="card in cards" :key="card.route">
        <BaseNavCard
          :to="{ name: card.route }"
          :title="card.title"
          :description="card.description"
          :icon="card.icon"
          :status="statuses[card.route] ?? null"
        />
      </li>
    </ul>
  </section>
</template>
