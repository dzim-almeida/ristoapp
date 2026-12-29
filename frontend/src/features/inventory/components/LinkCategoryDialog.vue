<script setup lang="ts">
import { Tag } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { refDebounced } from '@vueuse/core'
import { computed, nextTick, ref, useId, watch } from 'vue'

import { toApiError } from '@/shared/api/errors'
import {
  BaseAlert,
  BaseBadge,
  BaseButton,
  BaseCombobox,
  BaseDialog,
  BaseField,
  BaseInput,
  BaseSegmentedControl,
  type ComboboxOption,
} from '@/shared/components'

import { useLinkGroupCategory } from '../composables/useLinkGroupCategory'
import { useLinkableCategories } from '../composables/useLinkableCategories'
import { CATEGORY_GONE_NOTICE, SEARCH_DEBOUNCE_MS } from '../constants'
import { CATEGORY_NAME_MAX, categoryFormSchema } from '../schemas/category.schema'
import type { Category, CategoryFormValues } from '../types'

const { groupId, linkedIds } = defineProps<{
  groupId: string
  /** Categories already in the group: they do not appear in "Vincular existente". */
  linkedIds: string[]
}>()

const open = defineModel<boolean>('open', { required: true })

// Autonomous (Inventory 48 D1): it saves and only tells the result
const emit = defineEmits<{
  saved: [name: string, mode: 'created' | 'linked']
  /** The group no longer exists. */
  groupGone: []
}>()

type Mode = 'create' | 'link'
const MODE_OPTIONS = [
  { value: 'create', label: 'Criar nova' },
  { value: 'link', label: 'Vincular existente' },
]
/** The text of the API for an inactive duplicate cites the screen that left (D4, D10). */
const ALREADY_EXISTS_TEXT = 'Já existe uma categoria com esse nome. Use "Vincular existente".'

const FORM_ID = `link-category-form-${useId()}`
const { createAndLink, link, pending, reset } = useLinkGroupCategory()

const mode = ref<Mode>('create')
const submitted = ref(false)
const apiFieldError = ref<string | null>(null)
const generalError = ref<string | null>(null)
const nameInput = ref<InstanceType<typeof BaseInput> | null>(null)

// --- "Criar nova" ----------------------------------------------------------------------------

const form = useForm({
  defaultValues: { name: '' } as CategoryFormValues,
  validators: { onChange: categoryFormSchema, onSubmit: categoryFormSchema },
  onSubmit: async ({ value }) => {
    if (pending.value) return
    apiFieldError.value = null
    generalError.value = null
    const name = value.name.trim()
    try {
      await createAndLink(groupId, name)
      emit('saved', name, 'created')
      open.value = false
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'GROUP_NOT_FOUND') return gone()
      const fieldMessage =
        apiError.code === 'CATEGORY_ALREADY_EXISTS' ? ALREADY_EXISTS_TEXT : (apiError.fields.name ?? null)
      if (fieldMessage) {
        apiFieldError.value = fieldMessage
        await nextTick()
        nameInput.value?.$el.querySelector('input')?.focus()
        return
      }
      // GROUP_CATEGORY_LIMIT_REACHED, CATEGORY_LIMIT_REACHED, GROUP_SYSTEM_LOCKED, FORBIDDEN_ROLE, network, 5xx
      generalError.value = apiError.message
    }
  },
})

// --- "Vincular existente" --------------------------------------------------------------------

const searchText = ref('')
const debouncedSearch = refDebounced(searchText, SEARCH_DEBOUNCE_MS)
/** The chosen option stays here: the combobox, in search mode, only holds the term. */
const selected = ref<ComboboxOption | null>(null)
const linkFieldError = ref<string | null>(null)

const linkable = useLinkableCategories(
  debouncedSearch,
  computed(() => open.value && mode.value === 'link'),
)

const linkableCategories = computed<Category[]>(() => {
  const linked = new Set(linkedIds)
  return (linkable.data.value?.data ?? []).filter((category) => !linked.has(category.id))
})
const categoryById = computed(() => new Map(linkableCategories.value.map((category) => [category.id, category])))
const options = computed<ComboboxOption[]>(() => linkableCategories.value.map((c) => ({ value: c.id, label: c.name })))

function onSelect(option: ComboboxOption | null): void {
  if (!option) return
  selected.value = option
  searchText.value = option.label
  linkFieldError.value = null
}

function onSearch(term: string): void {
  searchText.value = term
  // Typing over a chosen option starts a new search: the old choice no longer holds
  if (selected.value && term !== selected.value.label) selected.value = null
  linkFieldError.value = null
}

function itemsText(count: number): string {
  return count === 1 ? '1 insumo' : `${count} insumos`
}

async function submitLink(): Promise<void> {
  const choice = selected.value
  if (!choice || pending.value) return
  generalError.value = null
  linkFieldError.value = null
  try {
    await link(groupId, choice.value)
    emit('saved', choice.label, 'linked')
    open.value = false
  } catch (error) {
    const apiError = toApiError(error)
    if (apiError.code === 'GROUP_NOT_FOUND') return gone()
    if (apiError.code === 'CATEGORY_ALREADY_IN_GROUP') {
      linkFieldError.value = apiError.message
      void linkable.refetch()
      return
    }
    if (apiError.code === 'CATEGORY_NOT_FOUND') {
      generalError.value = CATEGORY_GONE_NOTICE
      selected.value = null
      void linkable.refetch()
      return
    }
    // CATEGORY_INACTIVE, GROUP_CATEGORY_LIMIT_REACHED, CATEGORY_LIMIT_REACHED, GROUP_SYSTEM_LOCKED, FORBIDDEN_ROLE, network, 5xx
    generalError.value = apiError.message
  }
}

function gone(): void {
  emit('groupGone')
  open.value = false
}

// --- state --------------------------------------------------------------------------------------

function clearState(): void {
  submitted.value = false
  apiFieldError.value = null
  generalError.value = null
  linkFieldError.value = null
  searchText.value = ''
  selected.value = null
  form.reset({ name: '' })
}

// Each opening starts from scratch, on the "Criar nova" tab
watch(
  open,
  (isOpen) => {
    if (!isOpen) return
    mode.value = 'create'
    reset()
    clearState()
  },
  { immediate: true },
)

// Changing tabs keeps the dialog open and clears what the other tab held
watch(mode, () => {
  reset()
  clearState()
})

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

function fieldError(field: FieldState): string | undefined {
  if (apiFieldError.value) return apiFieldError.value
  const { isBlurred, errors } = field.state.meta
  if (!isBlurred && !submitted.value) return undefined
  const first = errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

function onSubmit(): void {
  submitted.value = true
  if (pending.value) return
  void form.handleSubmit()
}
</script>

<template>
  <BaseDialog v-model:open="open" title="Adicionar Categoria" :icon="Tag" size="sm">
    <div class="flex flex-col gap-5">
      <BaseSegmentedControl v-model="mode" :options="MODE_OPTIONS" legend="Como adicionar" block />

      <BaseAlert v-if="generalError" tone="danger" live>{{ generalError }}</BaseAlert>

      <form v-if="mode === 'create'" :id="FORM_ID" novalidate class="flex flex-col gap-5" @submit.prevent="onSubmit">
        <form.Field name="name">
          <template #default="{ field }">
            <BaseField label="Nome da categoria" :error="fieldError(field)" required>
              <BaseInput
                ref="nameInput"
                :model-value="field.state.value"
                name="name"
                autocomplete="off"
                :maxlength="CATEGORY_NAME_MAX"
                placeholder="Ex.: Frios e Embutidos"
                @update:model-value="
                  (value) => {
                    apiFieldError = null
                    field.handleChange(value ?? '')
                  }
                "
                @blur="field.handleBlur"
              />
            </BaseField>
          </template>
        </form.Field>
      </form>

      <BaseField v-else label="Categoria" :error="linkFieldError ?? undefined" required>
        <!-- search-only: without a term the combobox lists nothing, and here the list opens at once.
             The choice is kept above and the term shows its name -->
        <BaseCombobox
          :model-value="null"
          :options="options"
          :search="searchText"
          :loading="linkable.isPending.value"
          placeholder="Buscar categoria..."
          empty-text="Nenhuma categoria encontrada."
          hint="Nenhuma categoria disponível para vincular."
          search-only
          @update:model-value="onSelect"
          @update:search="onSearch"
        >
          <template #option="{ option }">
            <div class="flex min-w-0 flex-1 items-center gap-2">
              <span class="min-w-0 flex-1 truncate">{{ option.label }}</span>
              <BaseBadge v-if="categoryById.get(option.value)?.is_active === false" size="sm">Inativa</BaseBadge>
              <span class="shrink-0 text-xs text-text-muted tabular-nums">
                {{ itemsText(categoryById.get(option.value)?.item_count ?? 0) }}
              </span>
            </div>
          </template>
        </BaseCombobox>
      </BaseField>
    </div>

    <template #footer>
      <BaseButton variant="secondary" size="sm" :disabled="pending" @click="open = false">Cancelar</BaseButton>
      <BaseButton v-if="mode === 'create'" type="submit" :form="FORM_ID" size="sm" :loading="pending">Adicionar</BaseButton>
      <BaseButton v-else size="sm" :disabled="selected === null" :loading="pending" @click="submitLink">Vincular</BaseButton>
    </template>
  </BaseDialog>
</template>
