<script setup lang="ts">
import { Link2, Search } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseDialog, BaseEmptyState, BaseInput, BaseSkeleton } from '@/shared/components'

import { useLinkableRecipeCategories } from '../composables/useLinkableRecipeCategories'
import { RECIPE_GROUP_LABELS } from '../constants'
import { RECIPE_CATEGORY_NAME_MAX } from '../schemas/category.schema'
import type { RecipeCategory, RecipeGroup } from '../types'

const { group, link } = defineProps<{
  group: RecipeGroup
  /** Links the category (throws the ApiError); the screen announces and reloads. */
  link: (category: RecipeCategory) => Promise<void>
}>()

const open = defineModel<boolean>('open', { required: true })

const search = ref('')
const linkingId = ref<string | null>(null)
const error = ref<string | null>(null)

const groupRef = computed(() => group)
const options = useLinkableRecipeCategories(groupRef, search, open)
const rows = computed(() => options.data.value ?? [])
const label = computed(() => RECIPE_GROUP_LABELS[group])

// Each opening starts from scratch
watch(open, (isOpen) => {
  if (!isOpen) return
  search.value = ''
  error.value = null
  linkingId.value = null
})

async function choose(category: RecipeCategory): Promise<void> {
  if (linkingId.value) return
  error.value = null
  linkingId.value = category.id
  try {
    await link(category)
    open.value = false
  } catch (failure) {
    // CATEGORY_ALREADY_IN_RECIPE_GROUP, RECIPE_GROUP_CATEGORY_LIMIT_REACHED, CATEGORY_INACTIVE, network, 5xx
    error.value = toApiError(failure).message
    void options.refetch()
  } finally {
    linkingId.value = null
  }
}
</script>

<template>
  <BaseDialog v-model:open="open" :title="`Vincular categoria a ${label}`" :icon="Link2" size="md">
    <div class="flex flex-col gap-4">
      <p class="text-sm text-text-body">Escolha uma categoria ativa que ainda não está em {{ label }}.</p>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
      <BaseInput
        v-model="search"
        type="search"
        :leading-icon="Search"
        :maxlength="RECIPE_CATEGORY_NAME_MAX"
        placeholder="Buscar categoria..."
        aria-label="Buscar categoria para vincular"
        clearable
        clear-label="Limpar busca"
      />
      <div v-if="options.isPending.value" class="flex flex-col gap-2" aria-busy="true">
        <BaseSkeleton v-for="n in 3" :key="n" width="w-full" height="h-11" />
      </div>
      <BaseEmptyState
        v-else-if="options.isError.value"
        title="Não foi possível carregar as categorias"
        :description="toApiError(options.error.value).message"
        as="h3"
      >
        <template #actions>
          <BaseButton variant="secondary" @click="options.refetch()">Tentar novamente</BaseButton>
        </template>
      </BaseEmptyState>
      <BaseEmptyState
        v-else-if="rows.length === 0"
        :title="search.trim() ? 'Nenhuma categoria encontrada' : 'Nenhuma categoria para vincular'"
        :description="
          search.trim() ? 'Ajuste a busca.' : `Todas as categorias ativas já estão em ${label}. Crie uma nova categoria.`
        "
        as="h3"
      />
      <ul v-else class="flex max-h-80 flex-col gap-2 overflow-y-auto" :aria-label="`Categorias que podem entrar em ${label}`">
        <li
          v-for="category in rows"
          :key="category.id"
          class="flex items-center justify-between gap-3 rounded-xl border border-border/90 px-4 py-3"
        >
          <p class="min-w-0">
            <span class="block truncate text-sm font-semibold text-text" :title="category.name">{{ category.name }}</span>
            <span class="block text-xs text-text-muted">
              {{ category.recipe_count }} {{ category.recipe_count === 1 ? 'ficha' : 'fichas' }}
            </span>
          </p>
          <BaseButton
            size="sm"
            variant="secondary"
            :loading="linkingId === category.id"
            :disabled="linkingId !== null && linkingId !== category.id"
            :aria-label="`Vincular ${category.name} a ${label}`"
            @click="choose(category)"
          >
            Vincular
          </BaseButton>
        </li>
      </ul>
    </div>
    <template #footer>
      <BaseButton variant="secondary" size="sm" @click="open = false">Fechar</BaseButton>
    </template>
  </BaseDialog>
</template>
