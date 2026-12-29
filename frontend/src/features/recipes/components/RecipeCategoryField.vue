<script setup lang="ts">
import { Plus } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseField, BaseSelect, BaseSkeleton, type SelectAction, type SelectOption } from '@/shared/components'

import { useRecipeCategoryOptions } from '../composables/useRecipeCategoryOptions'
import { useSuggestedRecipeCategories } from '../composables/useSuggestedRecipeCategories'
import { RECIPE_GROUP_LABELS } from '../constants'
import type { RecipeCategory, RecipeGroup } from '../types'
import RecipeCategoryFormDialog from './RecipeCategoryFormDialog.vue'

const { error, group, canManage, disabled = false, current = null } = defineProps<{
  error?: string
  /** The group of the type of the recipe: only its categories are options (Tech-spec 21 §8). */
  group: RecipeGroup
  /** Admins create categories without leaving the form (decision 31, Tech-spec 05 §4). */
  canManage: boolean
  disabled?: boolean
  /** Category of the saved recipe: an inactive one, or one taken out of the group, stays an option while chosen. */
  current?: { id: string; name: string; is_active: boolean } | null
}>()

const model = defineModel<string | null>({ required: true })

const options = useRecipeCategoryOptions(() => group)
const suggested = useSuggestedRecipeCategories()
const dialogOpen = ref(false)
const notice = ref<{ message: string; tone: 'success' | 'danger' } | null>(null)

const selectOptions = computed<SelectOption[]>(() => {
  const active = (options.data.value ?? []).map((option) => ({ value: option.id, label: option.name }))
  const keepsInactive = current && model.value === current.id && !active.some((option) => option.value === current.id)
  if (!keepsInactive) return active
  // The API only checks the group again when the category changes (Tech-spec 20 §4.7)
  return [...active, { value: current.id, label: `${current.name} ${current.is_active ? '(fora do grupo)' : '(inativa)'}` }]
})
const empty = computed(() => options.isSuccess.value && selectOptions.value.length === 0)
const newCategory = computed<SelectAction | undefined>(() =>
  canManage && !disabled ? { label: 'Nova categoria', icon: Plus } : undefined,
)

// Changing the type moves to the other group: a category that does not belong to it goes away, and
// the notice says why (§8). The saved category of an edition stays (it is kept as an option above).
const removedNotice = ref<string | null>(null)
watch(
  () => options.data.value,
  (loaded) => {
    if (!loaded || options.isFetching.value || !model.value) return
    if (loaded.some((option) => option.id === model.value) || model.value === current?.id) return
    model.value = null
    removedNotice.value = `A categoria foi removida: não pertence ao grupo de ${RECIPE_GROUP_LABELS[group]}.`
  },
)
watch(model, (value) => {
  if (value) removedNotice.value = null
})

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
    <BaseAlert v-if="removedNotice" tone="warning" live>{{ removedNotice }}</BaseAlert>
    <BaseAlert v-if="notice" :floating="notice.tone === 'success'" :tone="notice.tone" live>{{ notice.message }}</BaseAlert>
    <RecipeCategoryFormDialog v-if="canManage" v-model:open="dialogOpen" :group="group" @saved="onSaved" />
  </div>
</template>
