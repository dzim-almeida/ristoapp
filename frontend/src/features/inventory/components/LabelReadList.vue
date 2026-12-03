<script setup lang="ts">
// "Lidas agora" (D08, D09; Inventory 32 §11.8): each reading already left the stock.
import { CircleCheck, Undo2 } from '@lucide/vue'

import { BaseButton } from '@/shared/components'

import type { ReadEntry } from '../composables/useLabelReading'
import { shortDay } from '../label-reading'
import { formatQuantity } from '../utils'

const { entries, disabled = false } = defineProps<{ entries: ReadEntry[]; disabled?: boolean }>()

const emit = defineEmits<{ leftover: [entry: ReadEntry]; undo: [entry: ReadEntry] }>()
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
            <template v-if="entry.leftover"> · sobra de {{ formatQuantity(entry.leftover, entry.use.unit) }}</template>
          </p>
        </div>
        <div class="flex gap-2">
          <BaseButton
            v-if="entry.use.can_label_leftover && !entry.leftover && !entry.whole"
            variant="secondary"
            size="sm"
            :disabled="disabled"
            @click="emit('leftover', entry)"
          >
            Sobra
          </BaseButton>
          <BaseButton v-if="entry.use.can_return" variant="ghost" size="sm" :leading-icon="Undo2" :disabled="disabled" @click="emit('undo', entry)">
            Desfazer
          </BaseButton>
        </div>
      </li>
    </ul>
  </section>
</template>
