<script setup lang="ts">
import { CircleCheck } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseField, BaseSelect, type SelectOption } from '@/shared/components'

import type { ColumnMapping, ImportColumns } from '../types'

const {
  columns,
  disabled = false,
  errors = {},
  pick = false,
} = defineProps<{
  columns: ImportColumns
  /** While the file is read again: the fields wait (Sales 11 §9.3). */
  disabled?: boolean
  errors?: Partial<Record<keyof ColumnMapping, string>>
  /** The file was refused: the admin chooses all of them and then asks to read it (Sales 37 §8.3). */
  pick?: boolean
}>()

// The page reads the file again with the whole mapping (useImportFile.resend)
const emit = defineEmits<{ change: [mapping: ColumnMapping] }>()

type Field = Exclude<keyof ColumnMapping, 'value_confirmed'>

const FIELDS: { key: Field; label: string; optional: boolean }[] = [
  { key: 'code_column', label: 'Código do produto', optional: false },
  { key: 'name_column', label: 'Nome do produto', optional: false },
  { key: 'quantity_column', label: 'Quantidade vendida', optional: false },
  { key: 'price_column', label: 'Valor unitário (opcional)', optional: true },
  { key: 'total_column', label: 'Total vendido (opcional)', optional: true },
]

const saved = computed<ColumnMapping>(() => ({
  code_column: columns.code,
  name_column: columns.name,
  quantity_column: columns.quantity,
  price_column: columns.price ?? '',
  total_column: columns.total ?? '',
}))

// The choice of a refused file, started from what the server recognized
const picked = ref<ColumnMapping>({ ...saved.value })
watch(saved, (next) => (picked.value = { ...next }))
const mapping = computed(() => (pick ? picked.value : saved.value))
const complete = computed(() => Boolean(mapping.value.code_column && mapping.value.name_column && mapping.value.quantity_column))

const headerOptions = computed<SelectOption[]>(() => columns.headers.map((header) => ({ value: header, label: header })))
const optionsOf = (optional: boolean) => (optional ? [{ value: null, label: 'Nenhuma' }, ...headerOptions.value] : headerOptions.value)

/** The value columns as the summary says them (Sales 32 §8.2). */
const values = computed(() => {
  const { price, total } = columns
  if (price && total) return `valor unitário = ${price}, total = ${total}`
  if (price) return `valor unitário = ${price} (preço de cada unidade)`
  return total ? `total = ${total}` : 'sem coluna de valor'
})

function choose(key: Field, value: string | null): void {
  const next: ColumnMapping = { ...mapping.value, [key]: value ?? '' }
  if (pick) {
    picked.value = next
    return
  }
  // Choosing the price or the total decides what they are (Sales 30); the name or the code do not
  const decided = columns.value_confirmed || key === 'price_column' || key === 'total_column'
  emit('change', decided ? { ...next, value_confirmed: 'true' } : next)
}

/** A column left without a choice is not sent: the server looks for it again, instead of reading none. */
function read(): void {
  const chosen = picked.value
  const changed = chosen.price_column !== saved.value.price_column || chosen.total_column !== saved.value.total_column
  const sent: Partial<ColumnMapping> = { ...chosen }
  for (const key of ['price_column', 'total_column'] as const) {
    if (!chosen[key] && !saved.value[key]) delete sent[key]
  }
  emit('change', { ...(sent as ColumnMapping), ...(changed ? { value_confirmed: 'true' } : {}) })
}
</script>

<template>
  <div class="flex flex-col gap-4">
    <template v-if="!pick">
      <p v-if="columns.source === 'profile'" data-part="saved-columns" class="text-sm text-text-body">
        Usando as colunas salvas: código = {{ columns.code }}, nome = {{ columns.name }}, quantidade = {{ columns.quantity }}, {{ values }}.
      </p>
      <BaseAlert v-else tone="success" :icon="CircleCheck">
        Colunas reconhecidas pelo cabeçalho do arquivo. Confira e ajuste se precisar.
      </BaseAlert>
    </template>
    <div class="grid grid-cols-1 gap-4 md:grid-cols-3">
      <div v-for="field in FIELDS" :key="field.key" :data-field="field.key" class="flex flex-col gap-1.5">
        <BaseField :label="field.label" :error="errors[field.key]" :required="!field.optional">
          <BaseSelect
            :model-value="mapping[field.key] || null"
            :options="optionsOf(field.optional)"
            :disabled="disabled"
            placeholder="Escolha a coluna"
            :invalid="Boolean(errors[field.key])"
            @update:model-value="choose(field.key, $event)"
          />
        </BaseField>
        <p v-if="field.key === 'total_column'" class="text-xs text-text-muted">Sem o total, o faturamento é o valor unitário vezes a quantidade.</p>
      </div>
    </div>
    <div v-if="pick">
      <BaseButton class="w-full sm:w-auto" :disabled="!complete || disabled" @click="read">Ler o relatório</BaseButton>
    </div>
  </div>
</template>
