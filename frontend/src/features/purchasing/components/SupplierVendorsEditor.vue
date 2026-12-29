<script setup lang="ts">
import { Plus, Trash2 } from '@lucide/vue'
import { computed, nextTick, reactive, useId, useTemplateRef, watch } from 'vue'

import { BaseField, BaseIconButton, BaseInput, BaseTooltip } from '@/shared/components'
import { PHONE_MASK } from '@/shared/utils/phone'

import { vendorRowErrors } from '../schemas/supplier-form.schema'
import { VENDOR_NAME_MAX, VENDORS_PER_SUPPLIER_MAX } from '../schemas/supplier.schema'
import type { VendorFormRow, VendorRowErrors } from '../types'
import { newVendorRow } from '../utils'
import VendorPrimaryRadio from './VendorPrimaryRadio.vue'

const { errors = [], showErrors = false, disabled = false } = defineProps<{
  /** Errors answered by the server, by line. They hold until the user edits that field. */
  errors?: VendorRowErrors
  /** The form already tried to submit: the errors of the client show without a blur. */
  showErrors?: boolean
  disabled?: boolean
}>()

const vendors = defineModel<VendorFormRow[]>('vendors', { required: true })

const radioName = `vendor-primary-${useId()}`
const list = useTemplateRef<HTMLElement>('list')
const addButton = useTemplateRef<HTMLButtonElement>('addButton')

const full = computed(() => vendors.value.length >= VENDORS_PER_SUPPLIER_MAX)
const counterText = computed(() => `${vendors.value.length} de ${VENDORS_PER_SUPPLIER_MAX} vendedores`)
const clientErrors = computed(() => vendorRowErrors(vendors.value))

// Which fields the user already left (blur) and which were edited after the server answered
const blurred = reactive(new Set<string>())
const edited = reactive(new Set<string>())
watch(() => errors, () => edited.clear())

type Field = 'name' | 'phone'

function errorOf(row: VendorFormRow, index: number, field: Field): string | undefined {
  const server = errors[index]?.[field]
  if (server && !edited.has(`${row.key}:${field}`)) return server
  if (showErrors || blurred.has(`${row.key}:${field}`)) return clientErrors.value[index]?.[field]
  return undefined
}

function update(index: number, changes: Partial<VendorFormRow>): void {
  vendors.value = vendors.value.map((row, at) => (at === index ? { ...row, ...changes } : row))
}

function onEdit(row: VendorFormRow, index: number, field: Field, value: string): void {
  edited.add(`${row.key}:${field}`)
  update(index, { [field]: value })
}

async function add(): Promise<void> {
  if (full.value) return
  vendors.value = [...vendors.value, newVendorRow(vendors.value.length === 0)]
  await nextTick()
  const lines = list.value?.querySelectorAll<HTMLElement>('[data-part="vendor-line"]')
  lines?.[lines.length - 1]?.querySelector<HTMLInputElement>('input')?.focus()
}

function makePrimary(index: number): void {
  vendors.value = vendors.value.map((row, at) => ({ ...row, is_primary: at === index }))
}

async function remove(index: number): Promise<void> {
  const removed = vendors.value[index]
  const rest = vendors.value.filter((_, at) => at !== index)
  // The primary only goes when it is the last vendor, so a primary always remains
  vendors.value = rest
  if (removed) for (const field of ['name', 'phone']) blurred.delete(`${removed.key}:${field}`)
  await nextTick()
  addButton.value?.focus()
}

/** The trash of the primary is off while other vendors exist (D3). */
function removeBlocked(row: VendorFormRow): boolean {
  return row.is_primary && vendors.value.length > 1
}

defineExpose({ focusFirstInvalid })

/** Focus of the first field with an error, for the form after a refused submit. */
async function focusFirstInvalid(): Promise<void> {
  await nextTick()
  list.value?.querySelector<HTMLInputElement>('[aria-invalid="true"]')?.focus()
}
</script>

<template>
  <div class="flex flex-col gap-4">
    <div class="flex items-center justify-between gap-3">
      <p class="text-xs font-semibold tracking-wider text-text-body uppercase">Vendedores do fornecedor</p>
      <p class="text-xs text-text-muted" aria-live="polite">{{ counterText }}</p>
    </div>

    <p v-if="vendors.length === 0" class="text-sm text-text-muted">Nenhum vendedor cadastrado.</p>
    <ul v-else ref="list" role="radiogroup" aria-label="Vendedor principal" class="flex flex-col gap-3">
      <li
        v-for="(row, index) in vendors"
        :key="row.key"
        data-part="vendor-line"
        class="flex flex-col gap-3 rounded-xl border border-border bg-surface p-4 md:flex-row md:items-start"
      >
        <div class="min-w-0 md:flex-1">
          <BaseField label="Nome do vendedor" :error="errorOf(row, index, 'name')">
            <BaseInput
              :model-value="row.name"
              :name="`vendors-${index}-name`"
              autocomplete="off"
              :maxlength="VENDOR_NAME_MAX"
              placeholder="Ex.: Mariana Souza"
              :aria-label="`Nome do vendedor ${index + 1}`"
              :disabled="disabled"
              @update:model-value="onEdit(row, index, 'name', $event ?? '')"
              @blur="blurred.add(`${row.key}:name`)"
            />
          </BaseField>
        </div>
        <div class="md:w-56">
          <BaseField label="Telefone" :error="errorOf(row, index, 'phone')">
            <BaseInput
              :model-value="row.phone"
              :name="`vendors-${index}-phone`"
              type="tel"
              inputmode="tel"
              autocomplete="off"
              :mask="PHONE_MASK"
              placeholder="(11) 91234-5678"
              :aria-label="`Telefone do vendedor ${index + 1}`"
              :disabled="disabled"
              @update:model-value="onEdit(row, index, 'phone', $event ?? '')"
              @blur="blurred.add(`${row.key}:phone`)"
            />
          </BaseField>
        </div>
        <div class="flex flex-col gap-2 md:w-52">
          <!-- Column title of the frame; the radio below carries the accessible name -->
          <p aria-hidden="true" class="hidden text-xs font-semibold tracking-wider text-text-body uppercase md:block">Principal</p>
          <div class="flex items-center justify-between gap-3 md:h-11">
          <VendorPrimaryRadio
            :name="radioName"
            :checked="row.is_primary"
            :label="row.is_primary ? 'Principal' : 'Tornar principal'"
            :disabled="disabled"
            @select="makePrimary(index)"
          />
          <BaseTooltip v-if="removeBlocked(row)" text="Escolha outro vendedor principal antes de remover este.">
            <span class="inline-flex">
              <BaseIconButton :icon="Trash2" :label="`Remover vendedor ${row.name || index + 1}`" disabled />
            </span>
          </BaseTooltip>
          <BaseIconButton
            v-else
            :icon="Trash2"
            :label="`Remover vendedor ${row.name || index + 1}`"
            :disabled="disabled"
            @click="remove(index)"
          />
          </div>
        </div>
      </li>
    </ul>

    <!-- Dashed "add" button of the Figma, as in the item packages -->
    <button
      ref="addButton"
      type="button"
      :disabled="full || disabled"
      class="flex h-11 items-center justify-center gap-2 rounded-xl border border-dashed border-border-strong text-sm font-semibold text-text-body transition-colors hover:border-primary hover:text-primary focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-60"
      @click="add"
    >
      <Plus class="size-4" aria-hidden="true" />
      Adicionar vendedor
    </button>
    <p v-if="full" class="text-xs text-text-muted">Limite de {{ VENDORS_PER_SUPPLIER_MAX }} vendedores atingido.</p>
  </div>
</template>
