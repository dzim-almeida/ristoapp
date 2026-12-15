<script setup lang="ts">
import { Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseDecimalInput, BaseIconButton, BaseSelect, type SelectOption } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS, UNITS_BY_BASE } from '../constants'
import type { MeasurementRowValues } from '../schemas/measurement-form.schema'
import type { BaseUnit, ItemPackage, Unit } from '../types'

const { row, baseUnit, packages, itemName, removable = true, disabled = false, error } = defineProps<{
  row: MeasurementRowValues
  baseUnit: BaseUnit
  /** The active packages of the item (read now by the API). */
  packages: ItemPackage[]
  /** For the accessible names of the fields. */
  itemName: string
  /** The only row of a measured item stays: zero is the way back (D4). */
  removable?: boolean
  disabled?: boolean
  error?: string
}>()

const emit = defineEmits<{ update: [row: MeasurementRowValues]; remove: [] }>()

// The units of the base, then the packages: "Caixa com 12 un" (§9.7)
const options = computed<SelectOption[]>(() => [
  ...UNITS_BY_BASE[baseUnit].map((unit) => ({ value: `unit:${unit}`, label: UNIT_LABELS[unit] })),
  ...packages.map((pack) => ({ value: `package:${pack.id}`, label: `${pack.name} com ${formatDecimal(pack.factor)} ${UNIT_LABELS[baseUnit]}` })),
])
const choice = computed(() => (row.packageId ? `package:${row.packageId}` : row.unit ? `unit:${row.unit}` : null))

function choose(value: string | null): void {
  if (!value) return
  const [kind, id] = value.split(':') as ['unit' | 'package', string]
  emit('update', kind === 'unit' ? { ...row, unit: id as Unit, packageId: null } : { ...row, unit: null, packageId: id })
}
</script>

<template>
  <div class="flex flex-col gap-1">
    <!-- flex-wrap: where the quantity (at least 7 rem), the unit (at least 10 rem with the trash) and the gaps do not
         fit in one line (a 360 px phone), the unit and the trash go under the quantity instead of squeezing it -->
    <div data-part="measurement-row" class="flex flex-wrap items-center gap-2">
      <BaseDecimalInput
        :model-value="row.quantity"
        :places="3"
        align-end
        inputmode="decimal"
        placeholder="Quantidade"
        :aria-label="`Quantidade de ${itemName}`"
        :invalid="Boolean(error)"
        :disabled="disabled"
        class="min-w-28 flex-1 sm:w-32 sm:flex-none"
        @update:model-value="emit('update', { ...row, quantity: $event })"
      />
      <div class="flex min-w-40 flex-1 items-center gap-2 sm:flex-none">
        <BaseSelect
          :model-value="choice"
          :options="options"
          :label="`Unidade ou embalagem de ${itemName}`"
          :disabled="disabled"
          class="min-w-0 flex-1 sm:w-48 sm:flex-none"
          @update:model-value="choose($event as string | null)"
        />
        <BaseIconButton :icon="Trash2" label="Remover medição" :disabled="disabled || !removable" @click="emit('remove')" />
      </div>
    </div>
    <p v-if="error" class="text-sm text-danger-text" role="alert">{{ error }}</p>
  </div>
</template>
