<script setup lang="ts">
import { Info, Pencil, Snowflake } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { ref, useId, watch } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseInput, BaseSelect, type SelectOption } from '@/shared/components'

import { useSaveConservationMode } from '../composables/useConservationModes'
import {
  CONSERVATION_MODE_TEXT_MAX,
  conservationModeFormSchema,
  toConservationModeBody,
  type ConservationModeFormValues,
} from '../schemas/conservation-mode.schema'
import type { ConservationMode } from '../types'

const { mode = null } = defineProps<{
  /** null = new mode; otherwise edit this one. */
  mode?: ConservationMode | null
}>()

const open = defineModel<boolean>('open', { required: true })

const emit = defineEmits<{
  saved: [mode: ConservationMode, created: boolean]
  /** The mode being edited no longer exists. */
  gone: []
}>()

type FieldName = keyof ConservationModeFormValues

const FORM_ID = `conservation-mode-form-${useId()}`
const UNIT_OPTIONS: SelectOption[] = [
  { value: 'hours', label: 'horas' },
  { value: 'days', label: 'dias' },
]
const { save, pending, reset } = useSaveConservationMode()

const submitted = ref(false)
const apiErrors = ref<Partial<Record<FieldName, string>>>({})
const generalError = ref<string | null>(null)
/** Recipes above a lower ceiling (SHELF_LIFE_CEILING_BELOW_RECIPES, decision 90). */
const blockingRecipes = ref<string[]>([])

const API_FIELDS: Record<string, FieldName> = {
  name: 'name',
  temperature_range: 'temperatureRange',
  default_shelf_life: 'defaultValue',
  max_shelf_life: 'maxValue',
}

function emptyValues(): ConservationModeFormValues {
  return { name: '', temperatureRange: '', defaultValue: '', defaultUnit: 'days', maxValue: '', maxUnit: 'days' }
}

function valuesOf(current: ConservationMode): ConservationModeFormValues {
  return {
    name: current.name,
    temperatureRange: current.temperature_range,
    defaultValue: String(current.default_shelf_life.value),
    defaultUnit: current.default_shelf_life.unit,
    maxValue: current.max_shelf_life ? String(current.max_shelf_life.value) : '',
    maxUnit: current.max_shelf_life?.unit ?? 'days',
  }
}

const form = useForm({
  defaultValues: emptyValues(),
  validators: { onChange: conservationModeFormSchema, onSubmit: conservationModeFormSchema },
  onSubmit: async ({ value }) => {
    if (pending.value) return
    apiErrors.value = {}
    generalError.value = null
    blockingRecipes.value = []
    try {
      const saved = await save(mode?.id ?? null, toConservationModeBody(value))
      emit('saved', saved, mode === null)
      open.value = false
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'CONSERVATION_MODE_NOT_FOUND') {
        emit('gone')
        open.value = false
        return
      }
      if (apiError.code === 'SHELF_LIFE_CEILING_BELOW_RECIPES') {
        generalError.value = apiError.message
        blockingRecipes.value = apiError.details.map((detail) => detail.message).filter((text) => text !== apiError.message)
        return
      }
      const fields: Partial<Record<FieldName, string>> = {}
      for (const [apiField, message] of Object.entries(apiError.fields)) {
        const field = API_FIELDS[apiField.split('.')[0]!]
        if (field) fields[field] ??= message
      }
      if (Object.keys(fields).length > 0) {
        apiErrors.value = fields
        return
      }
      // CONSERVATION_MODE_LIMIT_REACHED, FORBIDDEN_ROLE, network, 5xx
      generalError.value = apiError.message
    }
  },
})

// Each opening starts from scratch: the current values to edit, empty for a new one
watch(
  open,
  (isOpen) => {
    if (!isOpen) return
    submitted.value = false
    apiErrors.value = {}
    generalError.value = null
    blockingRecipes.value = []
    reset()
    form.reset(mode ? valuesOf(mode) : emptyValues())
  },
  { immediate: true },
)

interface FieldState {
  name: string
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

function fieldError(field: FieldState): string | undefined {
  const api = apiErrors.value[field.name as FieldName]
  if (api) return api
  const { isBlurred, errors } = field.state.meta
  if (!isBlurred && !submitted.value) return undefined
  const first = errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

function change(field: { name: string; handleChange: (value: string) => void }, value: string | null | undefined): void {
  const { [field.name as FieldName]: _removed, ...rest } = apiErrors.value
  apiErrors.value = rest
  field.handleChange(value ?? '')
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
    :title="mode ? 'Editar modo de conservação' : 'Novo modo de conservação'"
    description="Disponível para todas as fichas da empresa."
    :icon="mode ? Pencil : Snowflake"
  >
    <form :id="FORM_ID" novalidate class="flex flex-col gap-5" @submit.prevent="onSubmit">
      <BaseAlert v-if="generalError" tone="danger" live>
        <p>{{ generalError }}</p>
        <ul v-if="blockingRecipes.length" class="mt-2 list-disc pl-5">
          <li v-for="recipe in blockingRecipes" :key="recipe">{{ recipe }}</li>
        </ul>
      </BaseAlert>

      <form.Field name="name">
        <template #default="{ field }">
          <BaseField label="Nome" :error="fieldError(field)" required>
            <BaseInput
              :model-value="field.state.value"
              name="name"
              autocomplete="off"
              placeholder="Ex: Sob vácuo refrigerado"
              :maxlength="CONSERVATION_MODE_TEXT_MAX"
              @update:model-value="(value) => change(field, value)"
              @blur="field.handleBlur"
            />
          </BaseField>
        </template>
      </form.Field>

      <form.Field name="temperatureRange">
        <template #default="{ field }">
          <BaseField label="Faixa de temperatura" hint="Sai impressa na etiqueta" :error="fieldError(field)" required>
            <BaseInput
              :model-value="field.state.value"
              name="temperatureRange"
              autocomplete="off"
              placeholder="Ex: até 4 °C"
              :maxlength="CONSERVATION_MODE_TEXT_MAX"
              @update:model-value="(value) => change(field, value)"
              @blur="field.handleBlur"
            />
          </BaseField>
        </template>
      </form.Field>

      <div class="grid gap-5">
        <form.Field name="defaultValue">
          <template #default="{ field }">
            <BaseField label="Prazo padrão" hint="Sugestão para a ficha" :error="fieldError(field)" required>
              <div class="flex gap-2">
                <BaseInput
                  :model-value="field.state.value"
                  name="defaultValue"
                  inputmode="numeric"
                  mask="####"
                  autocomplete="off"
                  class="w-28 shrink-0"
                  @update:model-value="(value) => change(field, value)"
                  @blur="field.handleBlur"
                />
                <form.Field name="defaultUnit">
                  <template #default="{ field: unit }">
                    <BaseSelect
                      :model-value="unit.state.value"
                      :options="UNIT_OPTIONS"
                      label="Unidade do prazo padrão"
                      class="w-32 shrink-0"
                      @update:model-value="(value) => unit.handleChange(value === 'hours' ? 'hours' : 'days')"
                    />
                  </template>
                </form.Field>
              </div>
            </BaseField>
          </template>
        </form.Field>

        <form.Field name="maxValue">
          <template #default="{ field }">
            <BaseField label="Teto do prazo" hint="Opcional" :error="fieldError(field)">
              <div class="flex gap-2">
                <BaseInput
                  :model-value="field.state.value"
                  name="maxValue"
                  inputmode="numeric"
                  mask="####"
                  autocomplete="off"
                  placeholder="Sem teto"
                  class="w-28 shrink-0"
                  @update:model-value="(value) => change(field, value)"
                  @blur="field.handleBlur"
                />
                <form.Field name="maxUnit">
                  <template #default="{ field: unit }">
                    <BaseSelect
                      :model-value="unit.state.value"
                      :options="UNIT_OPTIONS"
                      label="Unidade do teto do prazo"
                      class="w-32 shrink-0"
                      @update:model-value="(value) => unit.handleChange(value === 'hours' ? 'hours' : 'days')"
                    />
                  </template>
                </form.Field>
              </div>
            </BaseField>
          </template>
        </form.Field>
      </div>

      <BaseAlert :icon="Info">As fichas podem usar um prazo diferente do padrão. O teto é opcional: com ele, o prazo de nenhuma ficha passa desse limite.</BaseAlert>
    </form>

    <template #footer>
      <BaseButton variant="secondary" size="sm" :disabled="pending" @click="open = false">Cancelar</BaseButton>
      <BaseButton type="submit" :form="FORM_ID" size="sm" :loading="pending">Salvar modo</BaseButton>
    </template>
  </BaseDialog>
</template>
