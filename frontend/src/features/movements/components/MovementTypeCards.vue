<script setup lang="ts">
import { ArrowDown, ArrowUp, Scale, Trash2 } from '@lucide/vue'
import type { Component } from 'vue'

import { BaseOptionCard, BaseOptionCardGroup } from '@/shared/components'

import { KIND_CARDS, PURCHASE_DISABLED_HINT } from '../constants'
import type { MovementKind } from '../schemas/movement-form.schema'

const model = defineModel<MovementKind>({ required: true })

const { purchaseDisabled = false } = defineProps<{
  /** The chosen item is semi-prepared: it never receives a purchase (Inventory 13 §6.5). */
  purchaseDisabled?: boolean
}>()

const ICONS: Record<MovementKind, Component> = {
  purchase: ArrowDown,
  production_use: ArrowUp,
  waste: Trash2,
  stock_adjustment: Scale,
}
</script>

<template>
  <BaseOptionCardGroup
    :model-value="model"
    :columns="2"
    size="compact"
    legend="Tipo de movimentação"
    @update:model-value="(value) => value && (model = value as MovementKind)"
  >
    <BaseOptionCard
      v-for="card in KIND_CARDS"
      :key="card.value"
      :value="card.value"
      :title="card.title"
      :description="card.value === 'purchase' && purchaseDisabled ? PURCHASE_DISABLED_HINT : card.description"
      :icon="ICONS[card.value]"
      :tone="card.tone"
      :disabled="card.value === 'purchase' && purchaseDisabled"
    />
  </BaseOptionCardGroup>
</template>
