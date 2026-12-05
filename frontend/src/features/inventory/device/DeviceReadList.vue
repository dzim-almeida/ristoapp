<script setup lang="ts">
// "Lidas agora" of the device (A03, Operational 10 §11.3): nothing of the list left the stock yet.
import { Tag, Trash2, X } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseIconButton } from '@/shared/components'

import { dayAndTime, shortDay } from '../label-reading'
import { formatQuantity } from '../utils'
import { entryLabel, type DraftEntry } from './label-batch'

const { entries, mode = 'qr', disabled = false } = defineProps<{ entries: DraftEntry[]; mode?: 'qr' | 'code'; disabled?: boolean }>()

const emit = defineEmits<{ leftover: [key: string]; remove: [key: string] }>()

const TIME = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit' })
const valid = computed(() => entries.filter((entry) => entry.kind !== 'refused').length)

function title(entry: DraftEntry): string {
  return entry.kind === 'refused' ? entry.label : entryLabel(entry.info)
}

function detail(entry: DraftEntry): string {
  switch (entry.kind) {
    case 'use': {
      const unit = entry.info.item.unit
      const amount = entry.quantity ?? entry.info.quantity
      const parts = [amount ? formatQuantity(amount, unit) : null, `vence ${dayAndTime(entry.info.lot.expires_at)}`].filter(Boolean)
      const text = parts.join(' · ')
      return entry.leftover ? `${text} · sobra de ${formatQuantity(entry.leftover, unit)}` : text
    }
    case 'return': {
      const amount = entry.quantity ?? entry.use.quantity
      return `${formatQuantity(amount, entry.use.unit)} · lida por ${entry.use.actor_name} às ${TIME.format(new Date(entry.use.used_at))}`
    }
    case 'leftover':
      return `Sobra de ${formatQuantity(entry.quantity, entry.use.unit)} · lida por ${entry.use.actor_name} em ${shortDay(entry.use.used_at)}`
    case 'refused':
      return entry.title ? `${entry.title} ${entry.text}` : entry.text
  }
}

const BADGES = {
  use: { tone: 'danger', text: 'Tirar' },
  return: { tone: 'info', text: 'Devolver' },
  leftover: { tone: 'amber', text: 'Sobra' },
  refused: { tone: 'danger-solid', text: 'Recusada' },
} as const

const canLeftover = (entry: DraftEntry) => entry.kind === 'use' && entry.info.portioning !== 'whole' && !entry.leftover && entry.info.quantity !== null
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
        <BaseBadge :tone="BADGES[entry.kind].tone" size="sm">{{ BADGES[entry.kind].text }}</BaseBadge>
        <div class="min-w-0 flex-1">
          <p class="truncate text-sm font-semibold text-text">{{ title(entry) }}</p>
          <p data-part="row-detail" :class="['text-xs', entry.kind === 'refused' ? 'text-danger-text' : 'text-text-muted']">{{ detail(entry) }}</p>
        </div>
        <div class="flex items-center gap-2">
          <BaseButton v-if="canLeftover(entry)" variant="secondary" size="sm" :leading-icon="Tag" :disabled="disabled" @click="emit('leftover', entry.key)">
            Sobra
          </BaseButton>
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
