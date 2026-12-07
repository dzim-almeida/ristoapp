<script setup lang="ts">
// "Lidas agora" of the device (A03, Operational 10 §11.3; Operational 13 §10.3): each reading is a
// "Porção baixada" or a "Pote baixado". The list only has readings: no return, no leftover, no
// quantity (decision 151). Nothing of the list left the stock before the PIN.
import { Trash2, X } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseIconButton } from '@/shared/components'

import { dayAndTime } from '../label-reading'
import { entryLabel, readingText, type DraftEntry } from './label-batch'

const { entries, mode = 'qr', disabled = false } = defineProps<{ entries: DraftEntry[]; mode?: 'qr' | 'code'; disabled?: boolean }>()

const emit = defineEmits<{ remove: [key: string] }>()

const valid = computed(() => entries.filter((entry) => entry.kind !== 'refused').length)

function title(entry: DraftEntry): string {
  return entry.kind === 'refused' ? entry.label : entryLabel(entry.info)
}

function detail(entry: DraftEntry): string {
  if (entry.kind === 'refused') return entry.title ? `${entry.title} ${entry.text}` : entry.text
  return `vence ${dayAndTime(entry.info.lot.expires_at)}`
}

function badge(entry: DraftEntry): { tone: 'danger' | 'danger-solid'; text: string } {
  return entry.kind === 'refused' ? { tone: 'danger-solid', text: 'Recusada' } : { tone: 'danger', text: readingText(entry.info) }
}
</script>

<template>
  <section data-part="device-read-list" aria-labelledby="device-read-list-title" class="flex flex-col gap-3">
    <header>
      <h3 id="device-read-list-title" class="text-sm font-semibold text-text">Lidas agora · {{ valid }}</h3>
      <p class="text-xs text-text-muted">Nada sai do estoque até o PIN.</p>
    </header>
    <ul v-if="entries.length > 0" class="flex flex-col divide-y divide-divider rounded-xl border border-border">
      <li
        v-for="entry in entries"
        :key="entry.key"
        data-part="device-read-row"
        :data-kind="entry.kind"
        :class="['flex flex-wrap items-center gap-3 px-4 py-3', entry.kind === 'refused' && 'bg-danger-soft']"
      >
        <BaseBadge :tone="badge(entry).tone" size="sm">{{ badge(entry).text }}</BaseBadge>
        <div class="min-w-0 flex-1">
          <p class="truncate text-sm font-semibold text-text">{{ title(entry) }}</p>
          <p data-part="row-detail" :class="['text-xs', entry.kind === 'refused' ? 'text-danger-text' : 'text-text-muted']">{{ detail(entry) }}</p>
        </div>
        <div class="flex items-center gap-2">
          <BaseIconButton
            :label="`Remover ${title(entry)}`"
            :icon="entry.kind === 'refused' ? X : Trash2"
            :disabled="disabled"
            @click="!disabled && emit('remove', entry.key)"
          />
        </div>
      </li>
    </ul>
    <p v-else data-part="device-read-empty" class="rounded-xl border border-dashed border-border px-4 py-6 text-center text-sm text-text-muted">
      {{ mode === 'code' ? 'Digite o código da primeira etiqueta.' : 'Aponte a câmera para a primeira etiqueta.' }}
    </p>
  </section>
</template>
