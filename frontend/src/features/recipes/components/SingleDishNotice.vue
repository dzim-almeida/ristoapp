<script setup lang="ts">
import { computed } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'
import { compareDecimal } from '@/shared/utils/decimal'

import type { Recipe, SingleDishMode } from '../types'

const { recipe, locked } = defineProps<{
  /** A saved dish with more than 1 portion. */
  recipe: Recipe
  /** The form has changes: the conversion works on the saved recipe and would lose them (D2). */
  locked: boolean
}>()
const emit = defineEmits<{ answer: [mode: SingleDishMode] }>()

const portions = computed(() => recipe.portions)
/** The expected consumption is N times larger only when the yield is 1 dish (Tech-spec 28 §7). */
const consequence = computed(() =>
  recipe.yield_unit === 'un' && compareDecimal(recipe.yield_quantity, '1') === 0
    ? `Cada venda conta a receita inteira, e o consumo esperado sai ${portions.value} vezes maior.`
    : 'Agora toda ficha de prato é de 1 prato.',
)
</script>

<template>
  <BaseAlert tone="warning" :title="`Esta ficha está com ${portions} porções`" data-part="single-dish-notice">
    <p>{{ consequence }} As quantidades abaixo são de {{ portions }} pratos ou de 1?</p>
    <div class="mt-3 flex flex-col gap-2 sm:flex-row">
      <BaseButton size="sm" :disabled="locked" @click="emit('answer', 'divide')">São de {{ portions }}: dividir por {{ portions }}</BaseButton>
      <BaseButton variant="secondary" size="sm" :disabled="locked" @click="emit('answer', 'keep')">Já são de 1 prato</BaseButton>
    </div>
    <p v-if="locked" role="status" class="mt-2 text-xs">Salve ou descarte as alterações antes de responder.</p>
  </BaseAlert>
</template>
