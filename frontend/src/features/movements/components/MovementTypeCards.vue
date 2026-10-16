<script setup lang="ts">
import { ArrowDown, ArrowUp, Scale, Trash2 } from '@lucide/vue'
import type { Component } from 'vue'

import { BaseOptionCard, BaseOptionCardGroup } from '@/shared/components'

import { KIND_CARDS } from '../constants'
import type { MovementKind } from '../schemas/movement-form.schema'

const model = defineModel<MovementKind>({ required: true })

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
      :description="card.description"
      :icon="ICONS[card.value]"
      :tone="card.tone"
    />
  </BaseOptionCardGroup>
</template>
