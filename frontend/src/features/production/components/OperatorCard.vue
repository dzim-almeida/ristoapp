<script setup lang="ts">
import { BaseAvatar, BaseBadge } from '@/shared/components'

import { ROLE_LABELS } from '../constants'

const { name, role } = defineProps<{
  /** The signed-in user: the order records who opened it (decision 17). */
  name: string
  role: string
}>()
</script>

<template>
  <!-- "Responsável" of the Figma (480:286). The job title does not exist yet: the role stands in -->
  <section data-part="operator" aria-labelledby="operator-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <h2 id="operator-title" class="text-base font-semibold text-text">Responsável</h2>
    <p class="text-xs text-text-muted">Identificação do operador autenticado, registrada na ordem de produção</p>
    <div class="mt-4 flex items-center gap-3 rounded-xl border border-border p-4">
      <BaseAvatar :name="name" size="md" tone="brand" />
      <span class="font-semibold text-text">{{ name }}</span>
      <BaseBadge shape="pill">{{ ROLE_LABELS[role] ?? role }}</BaseBadge>
    </div>
  </section>
</template>
