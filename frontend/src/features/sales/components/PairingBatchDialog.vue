<script setup lang="ts">
import { computed, ref } from 'vue'

import { BaseConfirmDialog } from '@/shared/components'

import type { PairingProduct } from '../types'
import { countLinkSuggestions, formatPercent } from '../utils'

// Ignoring or undoing many always asks first (Sales 17 D5; Sales 19 D5)
const {
  revenuePercent = null,
  loading = false,
} = defineProps<{
  /** The share of the revenue with a recipe or a resale item: ignoring never changes it. */
  revenuePercent?: string | null
  loading?: boolean
}>()

const emit = defineEmits<{ confirm: [products: PairingProduct[], kind: BatchKind] }>()

type BatchKind = 'ignore' | 'rest' | 'undo'
const batch = ref<{ products: PairingProduct[]; kind: BatchKind } | null>(null)
const open = computed({
  get: () => batch.value !== null,
  set: (next) => {
    if (!next) batch.value = null
  },
})
const size = computed(() => batch.value?.products.length ?? 0)
const title = computed(() => {
  const n = size.value
  if (batch.value?.kind === 'undo') return n === 1 ? 'Desfazer 1 ligação?' : `Desfazer ${n} ligações?`
  if (batch.value?.kind === 'rest') return n === 1 ? 'Ignorar o produto restante?' : `Ignorar os ${n} produtos restantes?`
  return n === 1 ? 'Ignorar 1 produto?' : `Ignorar ${n} produtos?`
})
const CONFIRM_LABELS: Record<BatchKind, string> = { ignore: 'Ignorar selecionados', rest: 'Ignorar restantes', undo: 'Desfazer selecionados' }
/** Rows whose suggestion of a dish or a resale item stops counting (Sales 17 D1; Sales 34). */
const withSuggestion = computed(() => countLinkSuggestions(batch.value?.products ?? []))
const coverageText = computed(() =>
  revenuePercent === null ? null : `O faturamento com ficha ou revenda continua em ${formatPercent(revenuePercent)}.`,
)

function ask(products: PairingProduct[], kind: BatchKind): void {
  if (products.length > 0) batch.value = { products, kind }
}
const close = () => (batch.value = null)

function confirm(): void {
  if (batch.value) emit('confirm', batch.value.products, batch.value.kind)
}

defineExpose({ ask, close })
</script>

<template>
  <BaseConfirmDialog v-model:open="open" :title="title" :confirm-label="CONFIRM_LABELS[batch?.kind ?? 'ignore']" :loading="loading" tone="neutral" @confirm="confirm">
    <ul v-if="batch?.kind === 'undo'" data-part="batch-consequences" class="flex list-disc flex-col gap-1 pl-5">
      <li>{{ size === 1 ? 'O produto volta a “A ligar”, com a sugestão do sistema.' : 'Os produtos voltam a “A ligar”, com a sugestão do sistema.' }}</li>
      <li>{{ size === 1 ? 'Até ser ligado de novo, fica fora do consumo esperado.' : 'Até serem ligados de novo, ficam fora do consumo esperado.' }}</li>
    </ul>
    <ul v-else data-part="batch-consequences" class="flex list-disc flex-col gap-1 pl-5">
      <li>{{ size === 1 ? 'Ele fica fora do consumo esperado' : 'Eles ficam fora do consumo esperado' }}, neste e nos próximos lançamentos.</li>
      <li v-if="withSuggestion > 0">
        {{ withSuggestion === 1 ? '1 tem sugestão de ligação, que deixa de valer.' : `${withSuggestion} têm sugestão de ligação, que deixa de valer.` }}
      </li>
      <li v-if="coverageText">{{ coverageText }}</li>
      <li>{{ size === 1 ? 'Você pode desfazer em “Ignorados”.' : 'Você pode desfazer cada um em “Ignorados”.' }}</li>
    </ul>
  </BaseConfirmDialog>
</template>
