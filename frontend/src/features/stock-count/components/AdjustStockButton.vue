<script setup lang="ts">
import { ArrowLeftRight, EllipsisVertical } from '@lucide/vue'
import { computed } from 'vue'

import { BaseTooltip } from '@/shared/components'
import { useStockAdjustment } from '@/shared/composables/useStockAdjustment'

import type { ResultItem } from '../types'
import { adjustmentRequest } from '../utils'

const { item, code, completed, labeled = false } = defineProps<{
  item: Pick<ResultItem, 'item' | 'difference'>
  /** "CT-0031": the reason of the adjustment. */
  code: string
  /** Only a completed count is adjusted (decision 14). */
  completed: boolean
  /** A button with the text "Ajustar estoque" instead of the three dots: the card of a phone (frame 26). */
  labeled?: boolean
}>()

const emit = defineEmits<{ adjust: [] }>()

// Only while the movements panel can open on this screen (Stock-Count 14 §6.3)
const { available } = useStockAdjustment()
const shown = computed(() => completed && available.value && adjustmentRequest(item, code) !== null)
const HINT = 'Ajustar estoque: abre a Nova Movimentação aqui mesmo, com o insumo, a direção, a quantidade e o motivo "Contagem {código}" preenchidos.'
</script>

<template>
  <!-- Nothing is sent by this click: the movements panel opens filled and the person confirms there (D2) -->
  <button
    v-if="shown && labeled"
    type="button"
    data-part="adjust-stock"
    :aria-label="`Ajustar estoque de ${item.item.name}`"
    class="inline-flex h-11 w-full items-center justify-center gap-2 rounded-xl border border-border bg-surface px-4 text-sm font-semibold text-text transition-colors hover:bg-surface-muted focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
    @click="emit('adjust')"
  >
    <ArrowLeftRight class="size-4" aria-hidden="true" />Ajustar estoque
  </button>
  <BaseTooltip v-else-if="shown" :text="HINT.replace('{código}', code)">
    <button
      type="button"
      data-part="adjust-stock"
      :aria-label="`Ajustar estoque de ${item.item.name}`"
      class="inline-flex size-9 items-center justify-center rounded-lg text-text-muted transition-colors hover:bg-surface-muted hover:text-text focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
      @click="emit('adjust')"
    >
      <EllipsisVertical class="size-5" aria-hidden="true" />
    </button>
  </BaseTooltip>
</template>
