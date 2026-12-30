<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue'

import type { Recipe, SingleDishMode } from '../types'
import SingleDishDialog from './SingleDishDialog.vue'
import SingleDishNotice from './SingleDishNotice.vue'

// The notice of an old dish with several portions and its dialog, the same on the page of the
// recipe and on the form (Tech-spec 30 and 38). Nothing is drawn for any other recipe.
const { recipe, locked = false } = defineProps<{
  recipe: Recipe
  /** The form has changes: they would be lost. */
  locked?: boolean
}>()
const emit = defineEmits<{
  /** `message` is what to tell the person. */
  applied: [recipe: Recipe, message: string]
  /** Someone changed the recipe since it was opened. */
  changed: [message: string]
  gone: []
}>()

const severalPortions = computed(() => recipe.recipe_type === 'final_dish' && recipe.portions > 1)
/** What the dialog is about; it keeps the recipe as it was while it closes. */
const asked = shallowRef<{ recipe: Recipe; mode: SingleDishMode } | null>(null)
const open = ref(false)

function answer(mode: SingleDishMode): void {
  asked.value = { recipe, mode }
  open.value = true
}

function onApplied(converted: Recipe): void {
  const { recipe: before, mode } = asked.value!
  emit('applied', converted, mode === 'divide' ? `Ficha dividida por ${before.portions}.` : 'Ficha corrigida para 1 prato.')
}
</script>

<template>
  <SingleDishNotice v-if="severalPortions" :recipe="recipe" :locked="locked" @answer="answer" />
  <SingleDishDialog
    v-if="asked"
    v-model:open="open"
    :recipe="asked.recipe"
    :mode="asked.mode"
    @applied="onApplied"
    @changed="(message) => emit('changed', message)"
    @gone="emit('gone')"
  />
</template>
