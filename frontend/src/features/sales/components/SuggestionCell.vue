<script setup lang="ts">
import { Check } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, type BadgeTone } from '@/shared/components'

import type { PairingProduct } from '../types'

// Under the "Ligar a" field, with its own "Aceitar" (Sales 17: the suggestion column left the table)
const { product, disabled = false } = defineProps<{ product: PairingProduct; disabled?: boolean }>()
const emit = defineEmits<{ accept: [product: PairingProduct] }>()

const badge = computed<{ label: string; tone: BadgeTone } | null>(() => {
  const suggestion = product.suggestion
  if (!suggestion) return null
  if (suggestion.kind === 'ignore') return { label: 'Ignorar', tone: 'neutral' }
  return suggestion.confidence === 'high' ? { label: 'Alta', tone: 'success' } : { label: 'Revisar', tone: 'amber' }
})

const TEXTS = {
  PLACEHOLDER_PRICE: 'Marcador de opção (valor R$ 0,01)',
  PLACEHOLDER_NAME: 'Marcador (nome entre parênteses)',
}

const text = computed(() => {
  const suggestion = product.suggestion
  if (!suggestion) return 'Sem sugestão de ficha'
  if (suggestion.reason === 'PLACEHOLDER_PRICE' || suggestion.reason === 'PLACEHOLDER_NAME') return TEXTS[suggestion.reason]
  return suggestion.recipe ? `Ficha: ${suggestion.recipe.name} (${suggestion.recipe.code})` : 'Sem sugestão de ficha'
})
</script>

<template>
  <div v-if="badge" data-part="suggestion" class="flex items-center gap-2">
    <BaseBadge :tone="badge.tone" shape="pill" size="sm" uppercase dot>{{ badge.label }}</BaseBadge>
    <span class="min-w-0 flex-1 text-xs text-text-body">{{ text }}</span>
    <BaseButton variant="secondary" size="sm" :leading-icon="Check" :disabled="disabled" @click="emit('accept', product)">Aceitar</BaseButton>
  </div>
</template>
