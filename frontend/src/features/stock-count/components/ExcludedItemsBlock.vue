<script setup lang="ts">
import { Ban } from '@lucide/vue'

import { BaseBadge } from '@/shared/components'

import type { ExecutionItem } from '../types'

defineProps<{ items: ExecutionItem[] }>()
</script>

<template>
  <section v-if="items.length > 0" aria-labelledby="excluded-title" class="flex flex-col gap-3 rounded-2xl border border-border/90 bg-surface p-5 shadow-field">
    <h2 id="excluded-title" class="flex flex-wrap items-center gap-2 text-sm">
      <Ban class="size-4 text-text-muted" aria-hidden="true" />
      <span class="font-semibold text-text">Itens excluídos ({{ items.length }})</span>
      <span class="text-text-muted">· ficam fora dos totais e do envio</span>
    </h2>
    <ul class="flex flex-col gap-2">
      <li
        v-for="item in items"
        :key="item.id"
        data-part="excluded-item"
        class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border bg-surface-muted/40 px-4 py-2.5 text-sm"
      >
        <span>
          <span class="font-semibold text-text">{{ item.item.name }}</span>
          <span class="ml-2 text-text-muted">Excluído por {{ item.excluded?.by }}: "{{ item.excluded?.reason }}"</span>
        </span>
        <BaseBadge tone="neutral" shape="pill" size="sm" uppercase dot>Excluído</BaseBadge>
      </li>
    </ul>
  </section>
</template>
