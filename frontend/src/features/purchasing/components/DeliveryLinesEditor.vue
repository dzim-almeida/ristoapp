<script setup lang="ts">
import { Check } from '@lucide/vue'
import { computed, nextTick, ref } from 'vue'
import { RouterLink } from 'vue-router'

import { BaseAlert, BaseButton, BaseCheckbox, BaseDecimalInput, BaseField } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { DELIVERY_COLUMNS, UNIT_LABELS } from '../constants'
import { deliveryLinesSchema } from '../schemas/delivery-form.schema'
import { SUPPLIER_EDIT_ROUTE_NAME } from '../route'
import type { DeliveryLineValues, PurchaseItem, SupplierOrder } from '../types'
import { deliveryLineShape, deliveryTotal, itemQuantityText } from '../utils'

const { order, items, lines, errors = {}, supplierProblem = null, problemItemId = null, withoutSupplier = false, phone = false } = defineProps<{
  order: SupplierOrder
  /** The pending lines, in the order of `lines`. */
  items: PurchaseItem[]
  lines: DeliveryLineValues[]
  /** Errors of the API by line: `{purchaseItemId: {quantity|totalValue|item: message}}`. */
  errors?: Record<string, Record<string, string>>
  supplierProblem?: 'inactive' | 'not_linked' | null
  problemItemId?: string | null
  withoutSupplier?: boolean
  phone?: boolean
}>()

const emit = defineEmits<{
  update: [index: number, patch: Partial<DeliveryLineValues>]
  'update:withoutSupplier': [value: boolean]
  register: []
  cancel: []
}>()

const local = ref<Record<number, Record<string, string>>>({})
const general = ref<string | null>(null)

const total = computed(() => deliveryTotal(lines))
const inactive = computed(() => order.supplier !== null && !order.supplier.is_active)
const showsSupplierAlert = computed(() => order.supplier !== null && (inactive.value || supplierProblem !== null))
const problemName = computed(() => items.find((each) => each.id === problemItemId)?.item.name ?? null)
const supplierAlertText = computed(() => {
  const tail = 'o estoque entra e o preço do fornecedor não muda.'
  if (supplierProblem === 'not_linked' && problemName.value) {
    return `Este fornecedor não está mais vinculado a ${problemName.value}. Vincule em Fornecedores ou receba sem fornecedor: ${tail}`
  }
  return `Este fornecedor está inativo. Reative em Fornecedores ou receba sem fornecedor: ${tail}`
})

function errorOf(index: number, field: string): string | undefined {
  return local.value[index]?.[field] ?? errors[items[index]?.id ?? '']?.[field]
}

function edit(index: number, patch: Partial<DeliveryLineValues>): void {
  const { [index]: _gone, ...rest } = local.value
  local.value = rest
  general.value = null
  emit('update', index, patch)
}

async function register(): Promise<void> {
  const result = deliveryLinesSchema(items.map(deliveryLineShape)).safeParse(lines)
  local.value = {}
  general.value = null
  if (result.success) {
    emit('register')
    return
  }
  for (const issue of result.error.issues) {
    if (issue.path.length === 0) general.value ??= issue.message
    else {
      const [index, field] = issue.path as [number, string]
      local.value[index] = { ...local.value[index], [field]: local.value[index]?.[field] ?? issue.message }
    }
  }
  await nextTick()
  const first = Object.keys(local.value).map(Number).sort((a, b) => a - b)[0]
  if (first !== undefined) {
    const field = local.value[first]!.quantity ? 'quantity' : 'value'
    document.querySelector<HTMLElement>(`[data-key="${items[first]!.id}"] input[name="${field}-${items[first]!.id}"]`)?.focus()
  }
}

function placesOf(index: number): number {
  const shape = deliveryLineShape(items[index]!)
  return shape.whole ? 0 : 3
}

function suffixOf(index: number): string {
  const item = items[index]!
  return item.package ? item.package.name : UNIT_LABELS[item.unit ?? item.item.unit]
}

</script>

<template>
  <div class="flex flex-col gap-4" data-part="editor">
    <BaseAlert v-if="showsSupplierAlert" tone="warning" live>
      <div class="flex flex-col gap-3">
        <p>{{ supplierAlertText }}</p>
        <div class="flex flex-wrap items-center gap-4">
          <RouterLink
            v-slot="{ navigate }"
            :to="{ name: SUPPLIER_EDIT_ROUTE_NAME, params: { supplierId: order.supplier!.id } }"
            custom
          >
            <BaseButton variant="secondary" size="sm" @click="navigate">Ir para Fornecedores</BaseButton>
          </RouterLink>
          <BaseCheckbox :model-value="withoutSupplier" @update:model-value="emit('update:withoutSupplier', $event)">Receber sem fornecedor</BaseCheckbox>
        </div>
      </div>
    </BaseAlert>

    <p v-if="general" class="text-sm text-danger-text" role="alert" data-part="general-error">{{ general }}</p>

    <div class="flex flex-col">
      <!-- The names of the columns, once; on a phone each field carries its own label -->
      <div
        v-if="!phone"
        class="mb-2 grid gap-3 px-4 text-2xs font-semibold tracking-wider text-text-muted uppercase"
        :class="DELIVERY_COLUMNS"
        data-part="columns"
        aria-hidden="true"
      >
        <span>Insumo</span>
        <span>Quantidade recebida</span>
        <span>Valor total pago (R$)</span>
        <span>Situação</span>
      </div>
    <ul class="flex flex-col divide-y divide-divider rounded-xl border border-border" aria-label="Insumos da entrega">
      <li v-for="(line, index) in lines.filter((_, at) => items[at])" :key="line.purchaseItemId" class="px-4 py-3" :class="line.missed ? 'bg-surface-subtle opacity-70' : ''" :data-key="items[index]!.id">
        <div class="grid items-start gap-3" :class="phone ? 'grid-cols-1' : DELIVERY_COLUMNS">
          <div class="min-w-0">
            <p class="truncate font-semibold text-text">{{ items[index]!.item.name }}</p>
            <p class="truncate text-xs text-text-muted">{{ [items[index]!.item.sku, `Pedido: ${itemQuantityText(items[index]!)}`].filter(Boolean).join(' · ') }}</p>
          </div>
          <BaseField label="Quantidade recebida" :error="errorOf(index, 'quantity')" :class="phone ? '' : '[&>div:first-child>label]:sr-only'">
            <BaseDecimalInput
              :model-value="line.quantity === '' ? null : line.quantity"
              :places="placesOf(index)"
              :suffix="suffixOf(index)"
              :name="`quantity-${items[index]!.id}`"
              :disabled="line.missed"
              @update:model-value="edit(index, { quantity: $event ?? '' })"
            />
          </BaseField>
          <BaseField label="Valor total pago" :error="errorOf(index, 'totalValue')" :class="phone ? '' : '[&>div:first-child>label]:sr-only'">
            <BaseDecimalInput
              :model-value="line.totalValue === '' ? null : line.totalValue"
              :places="2"
              fixed
              suffix="R$"
              :name="`value-${items[index]!.id}`"
              :disabled="line.missed"
              @update:model-value="edit(index, { totalValue: $event ?? '' })"
            />
          </BaseField>
          <div class="flex flex-col gap-1 pt-1">
            <BaseCheckbox
              :model-value="line.missed"
              :aria-label="`Não veio: ${items[index]!.item.name}`"
              @update:model-value="edit(index, { missed: $event })"
            >
              Não veio
            </BaseCheckbox>
            <p v-if="line.missed" class="text-xs text-text-muted">Fica pendente para outra entrega.</p>
          </div>
        </div>
        <p v-if="errorOf(index, 'item')" class="mt-1 text-xs text-danger-text" role="alert">{{ errorOf(index, 'item') }}</p>
      </li>
    </ul>
    </div>

    <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <p class="text-sm text-text-body">
        Total da entrega <span class="ml-2 text-lg font-bold text-text tabular-nums" data-part="delivery-total">{{ formatMoney(total) }}</span>
      </p>
      <div class="flex flex-col-reverse gap-3 sm:flex-row">
        <BaseButton variant="secondary" size="sm" class="w-full sm:w-auto" @click="emit('cancel')">Cancelar</BaseButton>
        <BaseButton size="sm" class="w-full sm:w-auto" :leading-icon="Check" @click="register">Registrar entrega</BaseButton>
      </div>
    </div>
  </div>
</template>
