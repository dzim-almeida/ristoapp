<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseField, BaseSelect, BaseSkeleton, type SelectOption } from '@/shared/components'

import { useGroupCategoryChoices } from '../composables/useGroupCategoryChoices'
import { useGroupOptions } from '../composables/useGroupOptions'
import { GROUP_DETAIL_ROUTE_NAME } from '../route'
import type { CategoryRef } from '../types'

// Group and category are two cells of the three-column grid of the details section: a fragment, no wrapper
const {
  groupError,
  categoryError,
  canManageGroups,
  disabled = false,
  locked = false,
  currentCategory = null,
} = defineProps<{
  groupError?: string
  categoryError?: string
  /** The admin follows the link to the group; the others read the text only. */
  canManageGroups: boolean
  /** The cook reads the detail only. */
  disabled?: boolean
  /** A semi-prepared item takes both from its recipe (Inventory 47 decision 10). */
  locked?: boolean
  /** Category of the saved item: still an option while chosen, even inactive or out of the group (§8.1). */
  currentCategory?: CategoryRef | null
}>()

const groupId = defineModel<string | null>('groupId', { required: true })
const categoryId = defineModel<string | null>('categoryId', { required: true })

const emit = defineEmits<{ edited: [field: 'groupId' | 'categoryId'] }>()

const groups = useGroupOptions()
const choices = useGroupCategoryChoices(groupId)

const readonly = computed(() => disabled || locked)

// --- group -----------------------------------------------------------------------------------

const groupOptions = computed<SelectOption[]>(() => (groups.data.value ?? []).map((group) => ({ value: group.id, label: group.name })))

// A single group is already chosen (decision 18): nothing to ask
watch(
  () => groups.data.value,
  (options) => {
    if (options?.length === 1 && groupId.value === null && !readonly.value) {
      groupId.value = options[0]!.id
      emit('edited', 'groupId')
    }
  },
  { immediate: true },
)

/** The user changed the group: only then a category that does not belong to the new one is cleared. */
const groupChanged = ref(false)
const cleared = ref(false)

function onGroup(value: string | null): void {
  groupChanged.value = true
  groupId.value = value
  emit('edited', 'groupId')
}

// The category is the group's (decision 18): when the new group's categories arrive, the chosen one stays if linked
watch(
  [() => choices.data.value, groupId],
  ([detail, id]) => {
    if (!groupChanged.value || !detail || detail.id !== id || categoryId.value === null) return
    if (detail.categories.some((category) => category.id === categoryId.value)) return
    categoryId.value = null
    cleared.value = true
    emit('edited', 'categoryId')
  },
)

// --- category --------------------------------------------------------------------------------

const noGroupYet = computed(() => groupId.value === null)
const detail = computed(() => (choices.data.value?.id === groupId.value ? choices.data.value : null))

const categoryOptions = computed<SelectOption[]>(() => {
  const linked = detail.value?.categories ?? []
  if (noGroupYet.value) return [{ value: null, label: 'Escolha o grupo primeiro' }]
  const options: SelectOption[] = [
    { value: null, label: 'Sem categoria' },
    ...linked.filter((category) => category.is_active).map((category) => ({ value: category.id, label: category.name })),
  ]
  // The saved category stays an option while it is the chosen one, even inactive or no longer in the group
  const current = currentCategory
  if (current && categoryId.value === current.id && !options.some((option) => option.value === current.id)) {
    const inGroup = linked.some((category) => category.id === current.id)
    const suffix = inGroup && !current.is_active ? ' (inativa)' : !inGroup && detail.value ? ' (fora do grupo)' : ''
    options.push({ value: current.id, label: `${current.name}${suffix}` })
  }
  return options
})

const groupHasNoCategories = computed(() => detail.value !== null && detail.value.categories.length === 0)
const categoryDisabled = computed(() => readonly.value || noGroupYet.value)

function onCategory(value: string | null): void {
  cleared.value = false
  categoryId.value = value
  emit('edited', 'categoryId')
}
</script>

<template>
  <div data-field="groupId" class="flex flex-col gap-1.5">
    <BaseField label="Grupo" :error="groupError" required>
      <BaseSkeleton v-if="groups.isPending.value" width="w-full" height="h-11" />
      <BaseSelect
        v-else
        :model-value="groupId"
        :options="groupOptions"
        placeholder="Escolha o grupo"
        :invalid="Boolean(groupError)"
        :disabled="readonly"
        @update:model-value="onGroup"
      />
    </BaseField>
    <p v-if="locked" data-part="locked-note" class="text-xs text-text-muted">Definido pela ficha técnica.</p>
  </div>

  <div data-field="categoryId" class="flex flex-col gap-1.5">
    <BaseField label="Categoria" hint="Opcional" :error="categoryError">
      <BaseSkeleton v-if="groups.isPending.value" width="w-full" height="h-11" />
      <BaseSelect
        v-else
        :model-value="categoryId"
        :options="categoryOptions"
        :invalid="Boolean(categoryError)"
        :disabled="categoryDisabled"
        @update:model-value="onCategory"
      />
    </BaseField>
    <p v-if="groupHasNoCategories && !readonly" data-part="no-categories" class="text-xs text-text-muted">
      Este grupo não tem categorias. Cadastre-as em
      <RouterLink v-if="canManageGroups && groupId" :to="{ name: GROUP_DETAIL_ROUTE_NAME, params: { groupId } }" class="font-semibold text-primary hover:underline">Grupos</RouterLink>
      <template v-else>Grupos</template>.
    </p>
    <p v-if="cleared" data-part="category-cleared" role="status" class="text-xs text-text-muted">
      A categoria foi removida: não pertence ao novo grupo.
    </p>
  </div>
</template>
