<script setup lang="ts">
import { useTemplateRef } from 'vue'

import { BaseFilterBar } from '@/shared/components'

import { useManualLines } from '../composables/useManualLines'
import type { ProductOption } from '../types'
import ManualLinesTable from './ManualLinesTable.vue'
import ProductSearch from './ProductSearch.vue'

// The period and the footer stay in the page, shared with the import (D6)
const manual = useManualLines()
const table = useTemplateRef<InstanceType<typeof ManualLinesTable>>('table')

async function add(option: ProductOption): Promise<void> {
  const key = await manual.add(option)
  // The cursor goes to the quantity of the new line (§9.2)
  if (key) await table.value?.focusQuantity(key)
}
</script>

<template>
  <section aria-label="Itens vendidos" class="overflow-hidden rounded-2xl border border-border bg-surface shadow-field">
    <!-- The same bar as the other lists (UI 15): the search takes the free width (user review 2026-11-20) -->
    <BaseFilterBar data-part="toolbar" class="rounded-t-2xl border-b border-divider bg-surface-muted/40 p-5">
      <template #search>
        <ProductSearch :lines="manual.lines.value" :marking="manual.marking.value" :error="manual.markError.value" @add="add" />
      </template>
    </BaseFilterBar>
    <ManualLinesTable
      ref="table"
      :lines="manual.lines.value"
      @update:quantity="manual.setQuantity"
      @remove="manual.remove"
    />
    <!-- The count goes to the table footer, as in the other lists (UI 15); the lines have no pages -->
    <footer v-if="manual.lines.value.length > 0" class="border-t border-divider px-6 py-3">
      <p data-part="added-count" class="text-xs text-text-muted" aria-live="polite">
        Exibindo <strong class="font-bold text-text">{{ manual.lines.value.length }}</strong>
        {{ manual.lines.value.length === 1 ? 'item adicionado' : 'itens adicionados' }}
      </p>
    </footer>
  </section>
</template>
