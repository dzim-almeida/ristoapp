<script setup lang="ts">
import { Plus } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseAlert, BaseButton, BaseField, BaseSelect, BaseSkeleton, type SelectAction, type SelectOption } from '@/shared/components'

import { useRecipeCategoryOptions } from '../composables/useRecipeCategoryOptions'
import { useSuggestedRecipeCategories } from '../composables/useSuggestedRecipeCategories'
import type { RecipeCategory } from '../types'
import RecipeCategoryFormDialog from './RecipeCategoryFormDialog.vue'

const { error, canManage, disabled = false, current = null } = defineProps<{
  error?: string
  /** Admins create categories without leaving the form (decision 31, Tech-spec 05 §4). */
  canManage: boolean
  disabled?: boolean
  /** Category of the saved recipe: an inactive one stays an option while chosen. */
  current?: { id: string; name: string; is_active: boolean } | null
}>()

const model = defineModel<string | null>({ required: true })

const options = useRecipeCategoryOptions()
const suggested = useSuggestedRecipeCategories()
const dialogOpen = ref(false)
const notice = ref<{ message: string; tone: 'success' | 'danger' } | null>(null)

const selectOptions = computed<SelectOption[]>(() => {
  const active = (options.data.value ?? []).map((option) => ({ value: option.id, label: option.name }))
  const keepsInactive = current && model.value === current.id && !active.some((option) => option.value === current.id)
  return keepsInactive ? [...active, { value: current.id, label: `${current.name} (inativa)` }] : active
})
const empty = computed(() => options.isSuccess.value && selectOptions.value.length === 0)
const newCategory = computed<SelectAction | undefined>(() =>
  canManage && !disabled ? { label: 'Nova categoria', icon: Plus } : undefined,
)

function onSaved(category: RecipeCategory): void {
  // The new category is chosen at once; the options refetch after the invalidation
  model.value = category.id
}

async function useSuggested(): Promise<void> {
  notice.value = await suggested.suggest()
}
</script>

<template>
  <div class="flex flex-col gap-2" data-field="categoryId">
    <BaseField label="Categoria" :error="error" required>
      <BaseSkeleton v-if="options.isPending.value" width="w-full" height="h-11" />
      <div v-else-if="empty" class="rounded-xl border border-dashed border-border p-4 text-sm text-text-body">
        <template v-if="canManage">
          <p>Nenhuma categoria ativa.</p>
          <div class="mt-3 flex flex-wrap gap-2">
            <BaseButton size="sm" :loading="suggested.pending.value" @click="useSuggested">Usar categorias sugeridas</BaseButton>
            <BaseButton size="sm" variant="secondary" :leading-icon="Plus" @click="dialogOpen = true">Nova categoria</BaseButton>
          </div>
        </template>
        <p v-else>Nenhuma categoria ativa. Peça a um administrador para cadastrar.</p>
      </div>
      <BaseSelect
        v-else
        v-model="model"
        :options="selectOptions"
        placeholder="Escolha a categoria"
        :invalid="Boolean(error)"
        :disabled="disabled"
        :action="newCategory"
        @action="dialogOpen = true"
      />
    </BaseField>
    <BaseAlert v-if="notice" :tone="notice.tone" live>{{ notice.message }}</BaseAlert>
    <RecipeCategoryFormDialog v-if="canManage" v-model:open="dialogOpen" @saved="onSaved" />
  </div>
</template>
