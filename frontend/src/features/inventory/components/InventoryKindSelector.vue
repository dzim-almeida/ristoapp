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
  <!-- wrap: the labels break into lines on phones instead of ending in "To..." / "Insumo ..." (audit ISSUE-002) -->
  <BaseSegmentedControl v-model="choice" :options="options" legend="Tipo de insumo" tone="brand" wrap />
</template>
