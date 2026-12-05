<script setup lang="ts">
import { ScanLine, TriangleAlert, Undo2 } from '@lucide/vue'

import { BaseAlert, BaseButton } from '@/shared/components'

import type { LabelUse, OrderItem } from '../types'
import { formatQuantity, hourMinute } from '../utils'

const {
  uses,
  unread = [],
  canReturn = false,
  canRead = false,
  readToReturn = false,
  busy = false,
  error = null,
} = defineProps<{
  /** The readings still out of the order. */
  uses: LabelUse[]
  /** Semi-prepared items without any reading (C05, C06); the cancellation passes none. */
  unread?: OrderItem[]
  /** "Devolver": the app (the device returns through Operational 10). */
  canReturn?: boolean
  /** "Ler etiqueta" of an item without reading: the app with the reading host (D2). */
  canRead?: boolean
  /** The device gives a reading back by reading its label again (F6): one button under the list. */
  readToReturn?: boolean
  busy?: boolean
  /** The refusal of the last return. */
  error?: string | null
}>()

// The page gives back and opens the reading (frontend rule §2)
const emit = defineEmits<{ return: [use: LabelUse]; read: [] }>()
</script>

<template>
  <!-- "Confira as etiquetas lidas" (C05, C06) and the readings to give back (C07) -->
  <div data-part="label-check" class="flex flex-col gap-3">
    <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>

    <ul v-if="uses.length > 0" class="flex flex-col divide-y divide-divider rounded-xl border border-border">
      <li v-for="use in uses" :key="use.id" data-part="check-use" class="flex flex-wrap items-center gap-3 px-4 py-3">
        <div class="min-w-0 flex-1">
          <p class="text-sm font-semibold text-text">{{ use.lot.item_name }} · {{ use.portion_label }}</p>
          <p class="text-xs text-text-muted">
            <span class="font-mono">{{ use.lot.code }}</span> · {{ use.actor_name }}, {{ hourMinute(use.used_at) }}
          </p>
        </div>
        <span class="text-sm whitespace-nowrap text-text tabular-nums">{{ formatQuantity(use.remaining_quantity, use.unit) }}</span>
        <BaseButton v-if="canReturn && use.can_return" variant="secondary" size="sm" :leading-icon="Undo2" :disabled="busy" @click="emit('return', use)">
          Devolver
        </BaseButton>
      </li>
    </ul>
    <BaseButton
      v-if="readToReturn && canRead && uses.length > 0"
      data-part="read-to-return"
      variant="secondary"
      size="sm"
      class="self-start"
      :leading-icon="Undo2"
      :disabled="busy"
      @click="emit('read')"
    >
      Ler etiqueta para devolver
    </BaseButton>
    <p v-else-if="uses.length === 0 && unread.length === 0" data-part="no-uses" class="text-sm text-text-muted">Nenhuma etiqueta lida nesta ordem.</p>

    <div
      v-for="row in unread"
      :key="row.item.id"
      data-part="unread"
      role="status"
      class="flex items-start gap-2.5 rounded-xl border border-amber-border/70 bg-amber-soft p-4 text-xs leading-relaxed text-amber"
    >
      <TriangleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <div class="flex-1">
        <p class="font-semibold">{{ row.item.name }}: nenhuma etiqueta lida</p>
        <p>
          A receita pede {{ formatQuantity(row.required_quantity, row.item.unit) }}. Sem leitura, a produção é concluída com "Origem não
          informada".
        </p>
      </div>
      <BaseButton v-if="canRead" variant="secondary" size="sm" :leading-icon="ScanLine" :disabled="busy" @click="emit('read')">
        Ler etiqueta
      </BaseButton>
    </div>
  </div>
</template>
