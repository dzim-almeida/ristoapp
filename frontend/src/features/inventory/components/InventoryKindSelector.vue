<script setup lang="ts">
import { computed } from 'vue'

import { BaseSegmentedControl, type SegmentedOption } from '@/shared/components'

import { ITEM_KIND_OPTIONS } from '../constants'
import type { ItemKind } from '../types'

/** null = every kind; the view of the cards and of the table (Inventory 13 §6.1, D1). */
const model = defineModel<ItemKind | null>({ required: true })

const ALL = 'all'
const options: SegmentedOption[] = [{ value: ALL, label: 'Todos' }, ...ITEM_KIND_OPTIONS]

const choice = computed({
  get: () => model.value ?? ALL,
  set: (value: string) => {
    model.value = value === ALL ? null : (value as ItemKind)
  },
})
</script>

<template>
  <!-- Phone: the three options wrap inside their buttons instead of ending in "To..." / "Insumo ..."
       (audit ISSUE-002). Overrides the segmented control's one-line truncation from this feature only -->
  <div
    class="max-w-full [&_[role=radio]]:h-auto [&_[role=radio]]:min-h-9 [&_[role=radio]]:px-3 [&_[role=radio]]:py-1.5 [&_[role=radio]]:leading-tight [&_[role=radio]]:whitespace-normal [&_[role=radio]]:overflow-visible sm:[&_[role=radio]]:px-5"
  >
    <BaseSegmentedControl v-model="choice" :options="options" legend="Tipo de insumo" tone="brand" />
  </div>
</template>
