<script setup lang="ts">
import { Package, Pencil } from '@lucide/vue'
import { useForm } from '@tanstack/vue-form'
import { computed, nextTick, ref, useId, watch } from 'vue'

import {
  BaseAlert,
  BaseButton,
  BaseDecimalInput,
  BaseDialog,
  BaseField,
  BaseInput,
  BaseSelect,
  type SelectOption,
} from '@/shared/components'
import { multiplyDecimal } from '@/shared/utils/decimal'

import { usePackageSave, type PackageOutcome } from '../composables/usePackageActions'
import { FACTOR_CHANGE_HINT, ITEM_LIMITS, UNIT_LABELS, UNIT_OPTIONS, UNIT_TO_BASE } from '../constants'
import { packageFormSchema } from '../schemas/package-form.schema'
import { sameQuantity } from '../schemas/item-form.schema'
import type { Item, ItemPackage, PackageFormRow, Unit } from '../types'
import { basePreview } from '../utils'

const { item, current = null } = defineProps<{
  item: Item
  /** null = new package; otherwise edit this one. */
  current?: ItemPackage | null
}>()

const open = defineModel<boolean>('open', { required: true })

// Autonomous, as CategoryFormDialog: it saves and only tells the page what to say
const emit = defineEmits<{ saved: [notice: string]; ended: [outcome: PackageOutcome] }>()

const FORM_ID = `package-form-${useId()}`
const { save, pending } = usePackageSave()

const submitted = ref(false)
const serverErrors = ref<Partial<Record<keyof PackageFormRow, string>>>({})
const generalError = ref<string | null>(null)
const nameInput = ref<InstanceType<typeof BaseInput> | null>(null)

const schema = computed(() =>
  packageFormSchema({
    unit: item.unit,
    otherNames: item.packages.filter((other) => other.id !== current?.id).map((other) => other.name),
  }),
)

const emptyRow = (): PackageFormRow => ({ name: '', factorQuantity: null, factorUnit: item.unit })

const form = useForm({
  defaultValues: emptyRow(),
  validators: { onChange: ({ value }) => fieldErrors(value), onSubmit: ({ value }) => fieldErrors(value) },
  onSubmit: async ({ value }) => {
    if (pending.value) return
    serverErrors.value = {}
    generalError.value = null
    const result = await save(item, current, value)
    if ('item' in result) {
      emit('saved', `Embalagem ${value.name.trim()} ${current ? 'alterada' : 'cadastrada'}.`)
      open.value = false
    } else if ('fields' in result) {
      serverErrors.value = result.fields
      await nextTick()
      nameInput.value?.$el.querySelector('input')?.focus()
    } else if ('error' in result) {
      generalError.value = result.error // PACKAGE_LIMIT_REACHED and the like
    } else {
      emit('ended', result.outcome)
      open.value = false
    }
  },
})

/** The zod issues by field, in the shape of TanStack form-level errors. */
function fieldErrors(value: PackageFormRow) {
  const parsed = schema.value.safeParse(value)
  if (parsed.success) return undefined
  const fields: Record<string, string> = {}
  for (const issue of parsed.error.issues) {
    const key = String(issue.path[0])
    fields[key] ??= issue.message
  }
  return { fields }
}

// Each opening starts from the package being edited, or empty
watch(
  open,
  (isOpen) => {
    if (!isOpen) return
    submitted.value = false
    serverErrors.value = {}
    generalError.value = null
    form.reset(current ? { name: current.name, factorQuantity: current.factor_display, factorUnit: item.unit } : emptyRow())
  },
  { immediate: true },
)

const unitOptions = computed<SelectOption[]>(() =>
  UNIT_OPTIONS.filter((option) => sameQuantity(option.value, item.unit)).map((option) => ({
    value: option.value,
    label: UNIT_LABELS[option.value],
  })),
)

const row = form.useStore((state) => state.values)
const preview = computed(() => {
  const { factorQuantity, factorUnit } = row.value
  if (!factorQuantity || !factorUnit) return null
  const factor = multiplyDecimal(factorQuantity, UNIT_TO_BASE[factorUnit].factor, 4)
  return `= ${basePreview('1', factor, item.base_unit)} no estoque`
})

interface FieldState {
  state: { meta: { isBlurred: boolean; errors: unknown[] } }
}

function message(field: FieldState, name: keyof PackageFormRow): string | undefined {
  const server = serverErrors.value[name]
  if (server) return server
  const { isBlurred, errors } = field.state.meta
  if (!isBlurred && !submitted.value) return undefined
  const first = errors[0] as { message?: string } | string | undefined
  return typeof first === 'string' ? first : first?.message
}

function edited(name: keyof PackageFormRow): void {
  if (!serverErrors.value[name]) return
  const { [name]: _removed, ...rest } = serverErrors.value
  serverErrors.value = rest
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
    :title="current ? 'Editar embalagem' : 'Nova embalagem'"
    :icon="current ? Pencil : Package"
    size="md"
  >
    <form :id="FORM_ID" novalidate class="flex flex-col gap-5" @submit.prevent="onSubmit">
      <BaseAlert v-if="generalError" tone="danger" live>{{ generalError }}</BaseAlert>

      <form.Field name="name">
        <template #default="{ field }">
          <BaseField label="Nome da embalagem" :error="message(field, 'name')" required>
            <BaseInput
              ref="nameInput"
              :model-value="field.state.value"
              name="name"
              autocomplete="off"
              :maxlength="ITEM_LIMITS.packageNameMax"
              placeholder="Ex: Lata"
              @update:model-value="
                (value) => {
                  edited('name')
                  field.handleChange(value ?? '')
                }
              "
              @blur="field.handleBlur"
            />
          </BaseField>
        </template>
      </form.Field>

      <div class="flex items-start gap-3">
        <span class="pt-9 text-sm text-text-muted">contém</span>
        <form.Field name="factorQuantity">
          <template #default="{ field }">
            <div class="min-w-0 flex-1">
              <BaseField label="Quantidade" :error="message(field, 'factorQuantity')" required>
                <BaseDecimalInput
                  :model-value="field.state.value"
                  name="factorQuantity"
                  :places="3"
                  align-end
                  placeholder="0"
                  @update:model-value="
                    (value) => {
                      edited('factorQuantity')
                      field.handleChange(value)
                    }
                  "
                  @blur="field.handleBlur"
                />
              </BaseField>
            </div>
          </template>
        </form.Field>
        <form.Field name="factorUnit">
          <template #default="{ field }">
            <div class="w-28 shrink-0">
              <BaseField label="Unidade" :error="message(field, 'factorUnit')" required>
                <BaseSelect
                  :model-value="field.state.value"
                  :options="unitOptions"
                  :invalid="Boolean(message(field, 'factorUnit'))"
                  @update:model-value="
                    (value) => {
                      edited('factorUnit')
                      field.handleChange(value as Unit | null)
                      field.handleBlur()
                    }
                  "
                />
              </BaseField>
            </div>
          </template>
        </form.Field>
      </div>
      <p v-if="preview" data-part="package-preview" class="text-sm font-semibold text-text">{{ preview }}</p>
      <!-- The factor of a used package changes only the next entries (plan §4) -->
      <BaseAlert v-if="current?.in_use" tone="neutral">{{ FACTOR_CHANGE_HINT }}</BaseAlert>
    </form>

    <template #footer>
      <BaseButton variant="secondary" size="sm" :disabled="pending" @click="open = false">Cancelar</BaseButton>
      <BaseButton type="submit" :form="FORM_ID" size="sm" :loading="pending">Salvar</BaseButton>
    </template>
  </BaseDialog>
</template>
