<script setup lang="ts">
import { Layers, Pencil } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { nextTick, ref, useId, watch } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseInput } from '@/shared/components'

import { useSaveGroup } from '../composables/useSaveGroup'
import { GROUP_NAME_MAX, groupFormSchema } from '../schemas/group.schema'
import type { Group, GroupFormValues } from '../types'

const { group = null } = defineProps<{
  /** null = new group; otherwise rename this one. */
  group?: Pick<Group, 'id' | 'name'> | null
}>()

const open = defineModel<boolean>('open', { required: true })

// Autonomous (Inventory 06 D1, Inventory 48 D1): it saves and only tells the result, so the
// list, the detail and the item registration (Inventory 49) open the same dialog
const emit = defineEmits<{
  saved: [group: Group, created: boolean]
  /** The group being renamed no longer exists. */
  gone: []
}>()

const FORM_ID = `group-form-${useId()}`
const { save, pending, reset } = useSaveGroup()

const submitted = ref(false)
const apiFieldError = ref<string | null>(null)
const generalError = ref<string | null>(null)
const nameInput = ref<InstanceType<typeof BaseInput> | null>(null)

const form = useForm({
  defaultValues: { name: '' } as GroupFormValues,
  validators: { onChange: groupFormSchema, onSubmit: groupFormSchema },
  onSubmit: async ({ value }) => {
    if (pending.value) return
    apiFieldError.value = null
    generalError.value = null
    try {
      const saved = await save(group?.id ?? null, value.name.trim())
      emit('saved', saved, group === null)
      open.value = false
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'GROUP_NOT_FOUND') {
        emit('gone')
        open.value = false
        return
      }
      // GROUP_NAME_ALREADY_EXISTS (the reserved name too) or a 422 on the name
      const fieldMessage = apiError.code === 'GROUP_NAME_ALREADY_EXISTS' ? apiError.message : (apiError.fields.name ?? null)
      if (fieldMessage) {
        apiFieldError.value = fieldMessage
        await nextTick()
        nameInput.value?.$el.querySelector('input')?.focus()
        return
      }
      // GROUP_LIMIT_REACHED, GROUP_SYSTEM_LOCKED, FORBIDDEN_ROLE, network, 5xx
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
    form.reset({ name: group?.name ?? '' })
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
  <BaseDialog v-model:open="open" :title="group ? 'Renomear Grupo' : 'Novo Grupo'" :icon="group ? Pencil : Layers" size="sm">
    <form :id="FORM_ID" novalidate class="flex flex-col gap-5" @submit.prevent="onSubmit">
      <BaseAlert v-if="generalError" tone="danger" live>{{ generalError }}</BaseAlert>

      <form.Field name="name">
        <template #default="{ field }">
          <BaseField label="Nome do grupo" :error="fieldError(field)" required>
            <BaseInput
              ref="nameInput"
              :model-value="field.state.value"
              name="name"
              autocomplete="off"
              :maxlength="GROUP_NAME_MAX"
              placeholder="Ex.: Carnes e Aves"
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
      <BaseButton type="submit" :form="FORM_ID" size="sm" :loading="pending">{{ group ? 'Salvar' : 'Criar Grupo' }}</BaseButton>
    </template>
  </BaseDialog>
</template>
