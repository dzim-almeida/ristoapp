<script setup lang="ts">
import { CircleX } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert } from '@/shared/components'

import { CANCEL_KIND_LABELS, LOSS_CATEGORY_LABELS } from '../constants'
import type { Order } from '../types'
import { joinLabels } from '../utils'

const { order } = defineProps<{ order: Order }>()

/** Raw items the ledger did not have when the loss was registered: names only (decision 122). */
const shortNames = computed(() => joinLabels(order.loss_short.map((row) => row.name)))

const kind = computed(() => {
  if (!order.cancel_kind) return ''
  const label = CANCEL_KIND_LABELS[order.cancel_kind]
  return order.cancel_kind === 'loss' && order.loss_category ? `${label} · ${LOSS_CATEGORY_LABELS[order.loss_category]}` : label
})
</script>

<template>
  <!-- No frame (decision 7): what happened and why, as recorded -->
  <section data-part="cancellation" aria-labelledby="cancellation-title" class="rounded-2xl border border-border/90 bg-surface p-6 shadow-field">
    <header class="flex items-center gap-3">
      <span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-surface-subtle text-text-body">
        <CircleX class="size-5" aria-hidden="true" />
      </span>
      <h2 id="cancellation-title" class="text-base font-semibold text-text">Cancelamento</h2>
    </header>
    <p data-part="kind" class="mt-4 text-sm font-semibold text-text">{{ kind }}</p>
    <p data-part="justification" class="mt-1 text-sm break-words whitespace-pre-line text-text-body">{{ order.justification }}</p>
    <BaseAlert v-if="order.loss_short.length > 0" data-part="loss-short" tone="warning" class="mt-4">
      <p>
        A perda foi registrada até o estoque que havia. Não havia estoque registrado de: {{ shortNames }}. A diferença aparece na
        próxima contagem.
      </p>
    </BaseAlert>
  </section>
</template>
