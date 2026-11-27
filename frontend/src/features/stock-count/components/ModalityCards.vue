<script setup lang="ts">
import { Eye, EyeOff } from '@lucide/vue'

import { BaseOptionCard, BaseOptionCardGroup } from '@/shared/components'

import type { Modality } from '../types'

const { disabled = false } = defineProps<{
  /** Both cards focusable and never chosen: a locked routine (decision 35) or the stockist. */
  disabled?: boolean
}>()

const modality = defineModel<Modality>({ required: true })
</script>

<template>
  <!-- The option cards of the recipe type (Stock-Count 14 §6.7): brand tone, strong border -->
  <BaseOptionCardGroup
    :model-value="modality"
    :columns="2"
    legend="Modalidade"
    @update:model-value="(value) => value && (modality = value as Modality)"
  >
    <BaseOptionCard
      value="blind"
      tone="brand"
      emphasis="strong"
      title="Contagem cega"
      description="Quem conta não vê saldo, custo nem diferença."
      :icon="EyeOff"
      :disabled="disabled"
    />
    <BaseOptionCard
      value="open"
      tone="brand"
      emphasis="strong"
      title="Contagem aberta"
      description="O saldo esperado aparece durante a contagem."
      :icon="Eye"
      :disabled="disabled"
    />
  </BaseOptionCardGroup>
</template>
