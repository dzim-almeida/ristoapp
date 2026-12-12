<script setup lang="ts">
import { Pencil, Tag } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { nextTick, ref, useId, watch } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseInput } from '@/shared/components'

import { useSaveCategory } from '../composables/useSaveCategory'
import { CATEGORY_NAME_MAX, categoryFormSchema } from '../schemas/category.schema'
import type { Category, CategoryFormValues } from '../types'
import { formatCategoryName } from '../utils'

const { category = null, suggestedName } = defineProps<{
  /** null = new category; otherwise rename this one (a GroupCategory row has no created_at: id and name are enough). */
  category?: Pick<Category, 'id' | 'name'> | null
  /** Confirm a category read from a spreadsheet. */
  suggestedName?: string
}>()

const open = defineModel<boolean>('open', { required: true })

// Autonomous (Inventory 06 D1): it saves and only tells the result, so the item registration
// (Inventory 07) opens the same dialog without repeating rules
const emit = defineEmits<{
  saved: [category: Category, created: boolean]
  /** The category being renamed no longer exists (D2). */
  gone: []
}>()

const suggestionMode = () => category === null && suggestedName !== undefined

const FORM_ID = `category-form-${useId()}`
const { save, pending, reset } = useSaveCategory()

const submitted = ref(false)
const apiFieldError = ref<string | null>(null)
const generalError = ref<string | null>(null)
const nameInput = ref<InstanceType<typeof BaseInput> | null>(null)

const form = useForm({
  defaultValues: { name: '' } as CategoryFormValues,
  validators: { onChange: categoryFormSchema, onSubmit: categoryFormSchema },
  onSubmit: async ({ value }) => {
    if (pending.value) return
    apiFieldError.value = null
    generalError.value = null
    const name = suggestionMode() ? formatCategoryName(value.name) : value.name.trim()
    try {
      const saved = await save(category?.id ?? null, name)
      emit('saved', saved, category === null)
      open.value = false
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'CATEGORY_NOT_FOUND') {
        emit('gone')
        open.value = false
        return
      }
      const fieldMessage =
        apiError.code === 'CATEGORY_ALREADY_EXISTS' ? apiError.message : (apiError.fields.name ?? null)
      if (fieldMessage) {
        apiFieldError.value = fieldMessage
        await nextTick()
        nameInput.value?.$el.querySelector('input')?.focus()
        return
      }
      // CATEGORY_LIMIT_REACHED, FORBIDDEN_ROLE, network, 5xx
      generalError.value = apiError.message
    }
  },
})

// Each opening starts from scratch: the current name to rename, empty for a new one
watch(
  open,
  (isOpen) => {
    if (!isOpen) return
    submitted.value = false
    apiFieldError.value = null
    generalError.value = null
    reset()
    form.reset({ name: category?.name ?? (suggestedName ? formatCategoryName(suggestedName) : '') })
  },
  { immediate: true },
)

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
  <BaseDialog
    v-model:open="open"
    :title="category ? 'Renomear Categoria' : suggestionMode() ? 'Confirmar nova categoria' : 'Nova Categoria'"
    :icon="category ? Pencil : Tag"
    size="sm"
  >
    <form :id="FORM_ID" novalidate class="flex flex-col gap-5" @submit.prevent="onSubmit">
      <p v-if="suggestionMode()" class="text-sm text-text-muted">Confirme para cadastrar esta categoria e atualizar a prévia da importação.</p>
      <BaseAlert v-if="generalError" tone="danger" live>{{ generalError }}</BaseAlert>

      <form.Field name="name">
        <template #default="{ field }">
          <BaseField label="Nome da categoria" :error="fieldError(field)" required>
            <BaseInput
              ref="nameInput"
              :model-value="field.state.value"
              name="name"
              autocomplete="off"
              :maxlength="CATEGORY_NAME_MAX"
              :readonly="suggestionMode()"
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

    <template #footer>
      <BaseButton variant="secondary" size="sm" :disabled="pending" @click="open = false">Cancelar</BaseButton>
      <BaseButton type="submit" :form="FORM_ID" size="sm" :loading="pending">{{ suggestionMode() ? 'Criar categoria' : 'Salvar' }}</BaseButton>
    </template>
  </BaseDialog>
</template>
