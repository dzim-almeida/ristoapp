<script setup lang="ts">
import { BaseAvatar, BaseBadge } from '@/shared/components'

import { ROLE_LABELS } from '../constants'

const {
  name,
  role = null,
  description = 'Identificação do operador autenticado, registrada na ordem de produção',
} = defineProps<{
  /** The signed-in user on a new order (decision 17), or the responsible of an order (decision 48). */
  name: string
  /** Role of the signed-in user; the responsible of an order has none. */
  role?: string | null
  description?: string
}>()
</script>

<template>
  <!-- "Responsável" of the Figma (480:286). The job title does not exist yet: the role stands in -->
  <section data-part="operator" aria-labelledby="operator-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <h2 id="operator-title" class="text-base font-semibold text-text">Responsável</h2>
    <p class="text-xs text-text-muted">{{ description }}</p>
    <div class="mt-4 flex items-center gap-3 rounded-xl border border-border p-4">
      <BaseAvatar :name="name" size="md" tone="brand" />
      <span class="min-w-0 font-semibold break-words text-text">{{ name }}</span>
      <BaseBadge v-if="role" shape="pill">{{ ROLE_LABELS[role] ?? role }}</BaseBadge>
    </div>
  </section>
</template>
