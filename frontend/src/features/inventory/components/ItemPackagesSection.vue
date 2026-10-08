<script setup lang="ts">
import { Package, Plus } from '@lucide/vue'
import { computed, nextTick, useTemplateRef } from 'vue'

import { BaseAlert, BaseSectionHeader } from '@/shared/components'

import { fieldMessage, type ItemFieldErrors, type ItemForm } from '../composables/useItemForm'
import { BASE_UNIT_LABELS, DRAINED_WEIGHT_HINT, ITEM_LIMITS, UNIT_TO_BASE } from '../constants'
import type { BaseUnit } from '../types'
import PackageRow from './PackageRow.vue'

const { form, serverErrors, submitted } = defineProps<{
  form: ItemForm
  serverErrors: ItemFieldErrors
  submitted: boolean
}>()

const emit = defineEmits<{ edited: [field: string] }>()

const listElement = useTemplateRef<HTMLElement>('listElement')
const addButton = useTemplateRef<HTMLButtonElement>('addButton')

const unit = form.useStore((state) => state.values.unit)
const packages = form.useStore((state) => state.values.packages)
const listErrors = form.useStore((state) => state.fieldMeta.packages)

const base = computed<BaseUnit | null>(() => (unit.value ? UNIT_TO_BASE[unit.value].base : null))

/** Fixed conversions of the quantity, without registration (Figma). */
const FIXED: Record<BaseUnit, string[]> = {
  g: ['1 kg = 1.000 g', '1 g = 1 g'],
  ml: ['1 L = 1.000 ml', '1 ml = 1 ml'],
  un: ['1 un = 1 un'],
}

const full = computed(() => packages.value.length >= ITEM_LIMITS.packagesMax)
const listError = computed(() => fieldMessage(listErrors.value, serverErrors.packages, submitted))
const countText = computed(() => (packages.value.length === 1 ? '1 embalagem' : `${packages.value.length} embalagens`))

function focusRow(index: number): void {
  listElement.value?.querySelector<HTMLInputElement>(`[name="packages[${index}].name"]`)?.focus()
}

async function add(): Promise<void> {
  if (full.value || !unit.value) return
  form.pushFieldValue('packages', { name: '', factorQuantity: null, factorUnit: unit.value })
  emit('edited', 'packages')
  await nextTick()
  focusRow(packages.value.length - 1)
}

async function remove(index: number): Promise<void> {
  // The initial stock chosen in this package goes back to the unit of measure (§9.2)
  const choice = form.getFieldValue('initialUnit')
  if (choice?.kind === 'package') {
    if (choice.index === index && unit.value) form.setFieldValue('initialUnit', { kind: 'unit', unit: unit.value })
    else if (choice.index > index) form.setFieldValue('initialUnit', { kind: 'package', index: choice.index - 1 })
  }
  await form.removeFieldValue('packages', index)
  emit('edited', 'packages')
  await nextTick()
  if (index > 0) focusRow(index - 1)
  else addButton.value?.focus()
}
</script>

<template>
  <section class="flex flex-col gap-5" data-field="packages">
    <BaseSectionHeader
      title="Como este insumo é comprado?"
      description="Cadastre as embalagens de compra. Cada uma é convertida automaticamente para a unidade de estoque."
      :icon="Package"
    />

    <p v-if="!base" class="rounded-xl border border-dashed border-border p-4 text-sm text-text-muted">
      Escolha a unidade de medida para cadastrar embalagens.
    </p>
    <template v-else>
      <div class="flex flex-col gap-2 rounded-xl border border-border bg-surface-muted p-4 text-xs text-text-body md:flex-row md:items-center md:justify-between">
        <p>
          Unidade de estoque deste insumo: <strong class="font-semibold text-text">{{ BASE_UNIT_LABELS[base] }}</strong>
        </p>
        <p data-part="fixed-conversions" class="flex flex-wrap items-center gap-2">
          <span>Já funciona sem cadastro:</span>
          <span v-for="conversion in FIXED[base]" :key="conversion" class="rounded-md border border-border bg-surface px-2 py-0.5">
            {{ conversion }}
          </span>
        </p>
      </div>
      <p v-if="base !== 'un'" data-part="drained-hint" class="text-xs text-text-muted">{{ DRAINED_WEIGHT_HINT }}</p>

      <div class="flex items-center justify-between">
        <p class="text-xs font-semibold tracking-wider text-text-body uppercase">Embalagens de compra</p>
        <p class="text-xs text-text-muted">{{ countText }}</p>
      </div>
      <BaseAlert v-if="listError" tone="danger" live>{{ listError }}</BaseAlert>

      <ul ref="listElement" class="flex flex-col gap-3">
        <PackageRow
          v-for="(_, index) in packages"
          :key="index"
          :form="form"
          :index="index"
          :server-errors="serverErrors"
          :submitted="submitted"
          @remove="remove(index)"
          @edited="(field) => emit('edited', field)"
        />
      </ul>

      <!-- Dashed "add" button of the Figma -->
      <button
        ref="addButton"
        type="button"
        :disabled="full"
        class="flex h-11 items-center justify-center gap-2 rounded-xl border border-dashed border-border-strong text-sm font-semibold text-text-body transition-colors hover:border-primary hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-60"
        @click="add"
      >
        <Plus class="size-4" aria-hidden="true" />
        Adicionar embalagem
      </button>
    </template>
  </section>
</template>
