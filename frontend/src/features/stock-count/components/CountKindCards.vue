<script setup lang="ts">
import { ListChecks, ListFilter } from '@lucide/vue'

import { BaseOptionCard, BaseOptionCardGroup } from '@/shared/components'

export type CountKind = 'complete' | 'partial'

const { disabled = false } = defineProps<{
  /** Both cards focusable and never chosen: a locked form. */
  disabled?: boolean
}>()

const kind = defineModel<CountKind>({ required: true })
</script>

<template>
  <!-- The option cards of the recipe type and of the modality: strong border; green marks the one that closes the cycle (Stock-Count 37 D2) -->
  <BaseOptionCardGroup
    :model-value="kind"
    :columns="2"
    legend="Tipo de contagem"
    @update:model-value="(value) => value && (kind = value as CountKind)"
  >
    <BaseOptionCard
      value="complete"
      tone="success"
      emphasis="strong"
      title="Completa"
      description="Todos os insumos dos grupos que contam no CMV. Fecha o ciclo do CMV."
      :icon="ListChecks"
      :disabled="disabled"
    />
    <BaseOptionCard
      value="partial"
      tone="brand"
      emphasis="strong"
      title="Parcial"
      description="Você escolhe os insumos. Atualiza o estoque, mas não fecha o ciclo."
      :icon="ListFilter"
      :disabled="disabled"
    />
  </BaseOptionCardGroup>
</template>
