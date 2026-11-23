<script setup lang="ts">
import { computed, useSlots } from 'vue'

import BasePagination from '../BasePagination/BasePagination.vue'

const {
  pageSize,
  count,
  total,
  noun,
  label = 'Paginação',
} = defineProps<{
  /** Rows per page. */
  pageSize: number
  /** Rows on the current page. */
  count: number
  /** Rows in all (meta.total_items of CORE-01). */
  total: number
  /** What the table lists, by the total: the itemsNoun of the screen ('insumo' or 'insumos'). */
  noun: (total: number) => string
  /** Name of the pagination <nav>. */
  label?: string
}>()

defineSlots<{
  /** A note at the left ("Ordenado por validade..."); the range then goes beside the pagination. */
  note?(): unknown
}>()

const page = defineModel<number>('page', { default: 1 })
const slots = useSlots()

/** "Exibindo 11 a 17 de 17 insumos", as the footer of Production 04 (the numbers in bold). */
const shown = computed(() => {
  if (total === 0 || count === 0) return null
  const from = (page.value - 1) * pageSize + 1
  return { from, to: from + count - 1 }
})
</script>

<template>
  <footer
    v-if="shown"
    class="flex flex-col gap-3 border-t border-divider px-6 py-3 md:flex-row md:items-center md:justify-between"
  >
    <!-- Screen readers hear the range when a filter or a page changes it -->
    <div v-if="slots.note" data-part="note"><slot name="note" /></div>
    <div :class="['flex flex-col gap-3 md:flex-row md:items-center md:justify-between', !slots.note && 'md:flex-1']">
      <p data-part="range" class="text-xs text-text-muted" aria-live="polite">
        Exibindo <strong class="font-bold text-text">{{ shown.from }}</strong> a
        <strong class="font-bold text-text">{{ shown.to }}</strong> de
        <strong class="font-bold text-text">{{ total }}</strong> {{ noun(total) }}
      </p>
      <BasePagination v-model:page="page" :page-size="pageSize" :total="total" :label="label" />
    </div>
  </footer>
</template>
