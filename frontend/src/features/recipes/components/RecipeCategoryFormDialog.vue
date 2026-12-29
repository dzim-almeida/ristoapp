<script setup lang="ts">
import { Pencil, Tag } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { nextTick, ref, useId, watch } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseInput } from '@/shared/components'

import { useSaveRecipeCategory } from '../composables/useSaveRecipeCategory'
import { RECIPE_CATEGORY_NAME_MAX, recipeCategoryFormSchema } from '../schemas/category.schema'
import type { RecipeCategory, RecipeCategoryFormValues, RecipeGroup } from '../types'

const { category = null, group, otherGroupNotice = false } = defineProps<{
  /** null = new category; otherwise rename this one. */
  category?: RecipeCategory | null
  /** The group a new category is born in (Tech-spec 21 §9); ignored when renaming. */
  group: RecipeGroup
  /** Renaming a category that is in both groups: says the name changes in both. */
  otherGroupNotice?: boolean
}>()

const open = defineModel<boolean>('open', { required: true })

// Autonomous (Tech-spec 05 §4): it saves and only tells the result, so the recipe form
// (Tech-spec 07) opens the same dialog from its category select
const emit = defineEmits<{
  saved: [category: RecipeCategory, created: boolean]
  /** The category being renamed no longer exists. */
  gone: []
}>()

const FORM_ID = `recipe-category-form-${useId()}`
const { save, pending, reset } = useSaveRecipeCategory()

const submitted = ref(false)
const apiFieldError = ref<string | null>(null)
const generalError = ref<string | null>(null)
const nameInput = ref<InstanceType<typeof BaseInput> | null>(null)

const form = useForm({
  defaultValues: { name: '' } as RecipeCategoryFormValues,
  validators: { onChange: recipeCategoryFormSchema, onSubmit: recipeCategoryFormSchema },
  onSubmit: async ({ value }) => {
    if (pending.value) return
    apiFieldError.value = null
    generalError.value = null
    const name = value.name.trim()
    try {
      const saved = await save(category?.id ?? null, name, group)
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
      // RECIPE_GROUP_CATEGORY_LIMIT_REACHED, CATEGORY_LIMIT_REACHED, FORBIDDEN_ROLE, network, 5xx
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
    form.reset({ name: category?.name ?? '' })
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
    :title="category ? 'Renomear categoria' : 'Nova categoria'"
    :icon="category ? Pencil : Tag"
    size="sm"
  >
    <form :id="FORM_ID" novalidate class="flex flex-col gap-5" @submit.prevent="onSubmit">
      <BaseAlert v-if="generalError" tone="danger" live>{{ generalError }}</BaseAlert>
      <BaseAlert v-if="category && otherGroupNotice" tone="info">
        Esta categoria está em Pratos e em Produção: o novo nome vale nos dois grupos.
      </BaseAlert>

      <form.Field name="name">
        <template #default="{ field }">
          <BaseField label="Nome da categoria" :error="fieldError(field)" required>
            <BaseInput
              ref="nameInput"
              :model-value="field.state.value"
              name="name"
              autocomplete="off"
              :maxlength="RECIPE_CATEGORY_NAME_MAX"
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
      <BaseButton type="submit" :form="FORM_ID" size="sm" :loading="pending">Salvar</BaseButton>
    </template>
  </BaseDialog>
</template>
