<script setup lang="ts">
import { CircleCheck } from '@lucide/vue'
import { computed, ref } from 'vue'

import { BaseAlert, BaseButton, BaseField, BaseSelect, type SelectOption } from '@/shared/components'

import type { ColumnMapping, ImportColumns } from '../types'

const {
  columns,
  disabled = false,
  errors = {},
} = defineProps<{
  columns: ImportColumns
  /** While the file is read again: the fields wait (Sales 11 §9.3). */
  disabled?: boolean
  errors?: Partial<Record<keyof ColumnMapping, string>>
}>()

// The page reads the file again with the whole mapping (useImportFile.resend)
const emit = defineEmits<{ change: [mapping: ColumnMapping] }>()

// Saved columns are summarized; "Ajustar" opens the fields (§3, b)
const adjusting = ref(false)
const showFields = computed(() => columns.source !== 'profile' || adjusting.value)

const FIELDS: { key: Exclude<keyof ColumnMapping, 'value_confirmed'>; label: string; optional: boolean }[] = [
  { key: 'code_column', label: 'Código do produto', optional: false },
  { key: 'name_column', label: 'Nome do produto', optional: false },
  { key: 'quantity_column', label: 'Quantidade vendida', optional: false },
  { key: 'price_column', label: 'Valor unitário (opcional)', optional: true },
  { key: 'total_column', label: 'Total vendido (opcional)', optional: true },
]

const mapping = computed<ColumnMapping>(() => ({
  code_column: columns.code,
  name_column: columns.name,
  quantity_column: columns.quantity,
  price_column: columns.price ?? '',
  total_column: columns.total ?? '',
}))

const headerOptions = computed<SelectOption[]>(() => columns.headers.map((header) => ({ value: header, label: header })))
const optionsOf = (optional: boolean) => (optional ? [{ value: null, label: 'Nenhuma' }, ...headerOptions.value] : headerOptions.value)

/** The value columns as the summary says them (Sales 32 §8.2). */
const values = computed(() => {
  const { price, total } = columns
  if (price && total) return `valor unitário = ${price}, total = ${total}`
  if (price) return `valor unitário = ${price} (preço de cada unidade)`
  return total ? `total = ${total}` : 'sem coluna de valor'
})

type Field = Exclude<keyof ColumnMapping, 'value_confirmed'>

function choose(key: Field, value: string | null): void {
  const next: ColumnMapping = { ...mapping.value, [key]: value ?? '' }
  // Choosing the price or the total decides what they are (Sales 30); the name or the code do not
  const decided = columns.value_confirmed || key === 'price_column' || key === 'total_column'
  emit('change', decided ? { ...next, value_confirmed: 'true' } : next)
}
</script>

<template>
  <div class="flex flex-col gap-4">
    <template v-if="showFields">
      <BaseAlert v-if="columns.source !== 'profile'" tone="success" :icon="CircleCheck">
        Colunas reconhecidas pelo cabeçalho do arquivo. Confira e ajuste se precisar.
      </BaseAlert>
      <div class="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div v-for="field in FIELDS" :key="field.key" :data-field="field.key" class="flex flex-col gap-1.5">
          <BaseField :label="field.label" :error="errors[field.key]" :required="!field.optional">
            <BaseSelect
              :model-value="mapping[field.key] || null"
              :options="optionsOf(field.optional)"
              :disabled="disabled"
              :invalid="Boolean(errors[field.key])"
              @update:model-value="choose(field.key, $event)"
            />
          </BaseField>
          <p v-if="field.key === 'total_column'" class="text-xs text-text-muted">Sem o total, o faturamento é o valor unitário vezes a quantidade.</p>
        </div>
      </div>
    </template>
    <div v-else data-part="saved-columns" class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-surface-muted p-4">
      <p class="text-sm text-text-body">
        Usando as colunas salvas: código = {{ columns.code }}, nome = {{ columns.name }}, quantidade = {{ columns.quantity }}, {{ values }}.
      </p>
      <BaseButton variant="secondary" size="sm" @click="adjusting = true">Ajustar</BaseButton>
    </div>
  </div>
</template>
