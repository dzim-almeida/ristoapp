<script setup lang="ts">
import { Pencil } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseBadge, BaseButton } from '@/shared/components'

import { RECIPE_TYPE_LABELS } from '../constants'
import { RECIPE_EDIT_ROUTE_NAME } from '../route'
import type { Recipe, RecipeAction, RecipeRef } from '../types'
import RecipeActionsMenu from './RecipeActionsMenu.vue'
import RecipeHealthBadge from './RecipeHealthBadge.vue'
import RecipeStatusBadge from './RecipeStatusBadge.vue'

const { recipe, showValues, canEdit, canDelete, disabled = false } = defineProps<{
  recipe: Recipe
  /** Health is a value: hidden from the cook (decision 31). */
  showValues: boolean
  canEdit: boolean
  canDelete: boolean
  /** Another action is running. */
  disabled?: boolean
}>()

const emit = defineEmits<{ request: [action: RecipeAction, recipe: RecipeRef] }>()

const health = computed(() => (recipe.financials && 'health' in recipe.financials ? recipe.financials.health : null))
</script>

<template>
  <header class="flex flex-wrap items-start justify-between gap-4">
    <div class="min-w-0">
      <h1 id="recipe-detail-title" tabindex="-1" class="text-2xl font-bold tracking-tight break-words text-text outline-none">{{ recipe.name }}</h1>
      <p data-part="support-line" class="mt-1 text-sm text-text-muted">
        <span class="font-mono">{{ recipe.code }}</span> · {{ recipe.category.name }}
      </p>
      <div data-part="badges" class="mt-3 flex flex-wrap items-center gap-2">
        <RecipeStatusBadge :active="recipe.is_active" />
        <BaseBadge>{{ RECIPE_TYPE_LABELS[recipe.recipe_type].name }}</BaseBadge>
        <RecipeHealthBadge v-if="showValues && (health || recipe.missing_cost)" :recipe="{ health, missing_cost: recipe.missing_cost }" />
      </div>
    </div>
    <div v-if="canEdit" class="flex items-center gap-2">
      <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
      <RouterLink v-slot="{ navigate }" :to="{ name: RECIPE_EDIT_ROUTE_NAME, params: { recipeId: recipe.id } }" custom>
        <BaseButton :leading-icon="Pencil" @click="navigate">Editar</BaseButton>
      </RouterLink>
      <RecipeActionsMenu
        :recipe="recipe"
        can-edit
        :can-delete="canDelete"
        :disabled="disabled"
        in-detail
        @request="(action, target) => emit('request', action, target)"
      />
    </div>
  </header>
</template>
