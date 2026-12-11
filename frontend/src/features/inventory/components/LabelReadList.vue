<script setup lang="ts">
// "Lidas agora" (Inventory 41 §10.3): each reading already left the stock. No undo and no leftover
// here: a reading is reversed by the admin on the lot (Production 23).
import { CircleCheck } from '@lucide/vue'

import type { ReadEntry } from '../composables/useLabelReading'
import { formatQuantity } from '../utils'
import { shortDay } from '../label-reading'

const { entries } = defineProps<{ entries: ReadEntry[]; disabled?: boolean }>()
</script>

<template>
  <section v-if="entries.length > 0" data-part="read-list" aria-labelledby="label-read-list-title" class="flex flex-col gap-3">
    <header>
      <h3 id="label-read-list-title" class="text-sm font-semibold text-text">Lidas agora · {{ entries.length }}</h3>
      <p class="text-xs text-text-muted">Cada leitura já sai do estoque.</p>
    </header>
    <ul class="flex flex-col divide-y divide-divider rounded-xl border border-border">
      <li v-for="entry in entries" :key="entry.key" data-part="read-row" class="flex flex-wrap items-center gap-3 px-4 py-3">
        <CircleCheck class="size-4 shrink-0 text-success" aria-hidden="true" />
        <div class="min-w-0 flex-1">
          <p class="truncate text-sm font-semibold text-text">
            {{ entry.itemName }} · {{ entry.whole ? 'Lote inteiro' : entry.use.portion_label }}
          </p>
          <p class="text-xs text-text-muted">
            <span class="font-mono text-primary">{{ entry.use.lot.code }}</span>
            · {{ formatQuantity(entry.use.quantity, entry.use.unit) }} · vence {{ shortDay(entry.use.lot.expires_at) }}
          </p>
        </div>
      </li>
    </ul>
  </section>
</template>
