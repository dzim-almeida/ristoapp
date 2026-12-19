<script setup lang="ts">
import { ChevronDown, ChevronUp, Trash2, User } from '@lucide/vue'
import { computed, toRef, watch } from 'vue'

import {
  BaseBadge,
  BaseButton,
  BaseDecimalInput,
  BaseField,
  BaseIconButton,
  BaseSelect,
  type SelectOption,
} from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { useItemPackages } from '../composables/useItemPackages'
import { useItemSuppliers } from '../composables/useItemSuppliers'
import { UNIT_LABELS, UNITS_BY_BASE } from '../constants'
import type { DraftLine, ItemSupplier } from '../types'
import {
  forecastText,
  lastPurchaseText,
  lineEstimate,
  measureOf,
  quantityText,
  referenceText,
  supplierOptionLabel,
} from '../utils'

const { line, open = false, errors = {}, phone = false, now = new Date() } = defineProps<{
  line: DraftLine
  open?: boolean
  /** Errors of this line by field: `item`, `quantity`, `measure`, `supplierId`. */
  errors?: Record<string, string>
  phone?: boolean
  now?: Date
}>()

const emit = defineEmits<{
  toggle: []
  remove: []
  update: [patch: Partial<DraftLine>]
  setSupplier: [supplier: ItemSupplier | null]
}>()

const lineRef = toRef(() => line)
const suppliers = useItemSuppliers(
  computed(() => lineRef.value.item.id),
  computed(() => open),
)

// A line that came from a suggestion does not know the packages of its item: read them when it opens (Purchasing 07 §8.4)
const packagesQuery = useItemPackages(
  computed(() => lineRef.value.item.id),
  computed(() => open && lineRef.value.packages === null),
)
const packages = computed(() => line.packages ?? packagesQuery.data.value ?? [])
const packagesFailed = computed(() => line.packages === null && packagesQuery.isError.value)

// ...and the price of its supplier arrives with the supplier list (Purchasing 06 §8.3)
watch(
  () => suppliers.query.data.value,
  (loaded) => {
    if (!loaded || line.packages !== null || line.referencePrice !== null || line.supplierId === null) return
    const current = suppliers.active.value.find((each) => each.supplier.id === line.supplierId)
    if (current) emit('setSupplier', current)
  },
)

const unitLabel = computed(() => UNIT_LABELS[line.item.unit])
const hasErrors = computed(() => Object.keys(errors).length > 0)
const estimate = computed(() => lineEstimate(line))
const quantity = computed(() => quantityText(line))
const forecast = computed(() => forecastText(line.stock, now))
const found = computed(() => measureOf(line.measure))
const places = computed(() => ('unit' in found.value && ['kg', 'l'].includes(found.value.unit) ? 3 : 0))
const suffix = computed(() =>
  'unit' in found.value
    ? UNIT_LABELS[found.value.unit as keyof typeof UNIT_LABELS]
    : (packages.value.find((each) => each.id === (found.value as { package_id: string }).package_id)?.name ?? ''),
)

const measureOptions = computed<SelectOption[]>(() => [
  ...UNITS_BY_BASE[line.item.base_unit].map((unit) => ({ value: `unit:${unit.value}`, label: unit.label })),
  ...packages.value.map((pack) => ({ value: `package:${pack.id}`, label: `1 ${pack.name}` })),
])

const NO_SUPPLIER = '__none__'
const supplierOptions = computed<SelectOption[]>(() => {
  const loaded = suppliers.active.value.map((each) => ({ value: each.supplier.id, label: supplierOptionLabel(each) }))
  const current =
    line.supplierId && !loaded.some((each) => each.value === line.supplierId)
      ? [{ value: line.supplierId, label: line.supplierName ?? 'Fornecedor' }]
      : []
  return [{ value: NO_SUPPLIER, label: 'Sem fornecedor' }, ...current, ...loaded]
})
const vendor = computed(() => suppliers.active.value.find((each) => each.supplier.id === line.supplierId)?.primary_vendor_name ?? null)

function chooseSupplier(value: string | null): void {
  const next = value === NO_SUPPLIER || value === null ? null : (suppliers.active.value.find((each) => each.supplier.id === value) ?? null)
  emit('setSupplier', next)
}
</script>

<template>
  <li
    class="border-b border-divider last:border-b-0"
    :class="hasErrors ? 'border-l-4 border-l-danger' : open ? 'border-l-4 border-l-primary-soft-border' : 'border-l-4 border-l-transparent'"
    :data-key="line.key"
  >
    <!-- Summary: a row on the desktop, a card on the phone -->
    <div
      class="grid items-center gap-3 px-4 py-3"
      :class="phone ? 'grid-cols-1' : 'grid-cols-[minmax(0,2.2fr)_1fr_1fr_minmax(0,1.4fr)_1fr_auto]'"
    >
      <div class="min-w-0">
        <p class="truncate font-semibold text-text" :title="line.item.name">{{ line.item.name }}</p>
        <p class="truncate text-xs text-text-muted">{{ [line.item.sku, line.category].filter(Boolean).join(' · ') }}</p>
        <p v-if="errors.item" class="mt-1 text-xs text-danger-text" role="alert">{{ errors.item }}</p>
      </div>
      <p class="text-sm text-text tabular-nums" data-part="stock">
        <span v-if="phone" class="mr-1 text-xs text-text-muted">Estoque</span>
        <template v-if="line.stock">{{ formatDecimal(line.stock.projected_balance ?? line.stock.balance) }} {{ unitLabel }}</template>
        <template v-else>—</template>
      </p>
      <div class="text-sm" data-part="quantity">
        <template v-if="quantity.main">
          <p class="font-medium text-text tabular-nums">{{ quantity.main }}</p>
          <p v-if="quantity.detail" class="text-xs text-text-muted">{{ quantity.detail }}</p>
        </template>
        <p v-else class="font-medium text-amber">Informe</p>
      </div>
      <p class="truncate text-sm" :class="line.supplierId ? 'text-text' : 'text-text-muted'" data-part="supplier">
        {{ line.supplierName ?? 'Sem fornecedor' }}
      </p>
      <div class="text-sm tabular-nums sm:text-right" data-part="estimate">
        <span v-if="estimate !== null" class="font-medium text-text">{{ formatMoney(estimate) }}</span>
        <span v-else-if="line.referencePrice === null" class="inline-flex items-center gap-2">
          <span class="text-text-muted">—</span>
          <BaseBadge tone="amber">Sem preço</BaseBadge>
        </span>
        <span v-else class="text-text-muted">—</span>
      </div>
      <div class="flex items-center justify-end gap-1">
        <BaseIconButton
          :label="`${open ? 'Fechar' : 'Abrir'} ${line.item.name}`"
          :icon="open ? ChevronUp : ChevronDown"
          :aria-expanded="open"
          @click="emit('toggle')"
        />
        <BaseIconButton :label="`Remover ${line.item.name}`" :icon="Trash2" @click="emit('remove')" />
      </div>
    </div>

    <!-- Open: stock strip, fields and reference price -->
    <div v-if="open" class="flex flex-col gap-4 px-4 pb-4" data-part="open">
      <dl v-if="line.stock" class="grid grid-cols-2 gap-3 rounded-xl bg-surface-subtle p-3 sm:grid-cols-4" data-part="strip">
        <div>
          <dt class="text-2xs font-semibold uppercase tracking-wide text-text-muted">Estoque</dt>
          <dd class="text-sm text-text tabular-nums">{{ formatDecimal(line.stock.projected_balance ?? line.stock.balance) }} {{ unitLabel }}</dd>
        </div>
        <div>
          <dt class="text-2xs font-semibold uppercase tracking-wide text-text-muted">Uso por dia</dt>
          <dd class="text-sm text-text tabular-nums">
            {{ line.stock.daily_consumption === null ? '—' : `${formatDecimal(line.stock.daily_consumption)} ${unitLabel}/dia` }}
          </dd>
        </div>
        <div>
          <dt class="text-2xs font-semibold uppercase tracking-wide text-text-muted">Previsão de acabar</dt>
          <dd class="text-sm tabular-nums" :class="forecast?.urgent ? 'text-danger-text' : 'text-text'" data-part="forecast">
            {{ forecast ? forecast.text : '—' }}
          </dd>
        </div>
        <div>
          <dt class="text-2xs font-semibold uppercase tracking-wide text-text-muted">Última compra</dt>
          <dd class="text-sm text-text tabular-nums">{{ lastPurchaseText(line.lastPurchase, line.item.unit) }}</dd>
        </div>
      </dl>

      <div class="grid gap-4" :class="phone ? 'grid-cols-1' : 'grid-cols-3'">
        <BaseField label="Quantidade" :error="errors.quantity" required>
          <BaseDecimalInput
            :model-value="line.quantity === '' ? null : line.quantity"
            :places="places"
            :suffix="suffix"
            :name="`quantity-${line.key}`"
            @update:model-value="emit('update', { quantity: $event ?? '' })"
          />
        </BaseField>
        <div class="flex flex-col gap-1.5">
          <BaseField label="Unidade ou embalagem" :error="errors.measure" required>
            <BaseSelect
              :model-value="line.measure"
              :options="measureOptions"
              @update:model-value="emit('update', { measure: $event ?? line.measure })"
            />
          </BaseField>
          <p v-if="packagesFailed" class="flex items-center gap-2 text-xs text-text-muted">
            Não foi possível carregar as embalagens.
            <BaseButton variant="ghost" size="sm" @click="packagesQuery.refetch()">Tentar novamente</BaseButton>
          </p>
        </div>
        <div class="flex flex-col gap-1.5">
          <BaseField label="Fornecedor" :error="errors.supplierId">
            <BaseSelect
              :model-value="line.supplierId ?? NO_SUPPLIER"
              :options="supplierOptions"
              :disabled="suppliers.query.isFetching.value && !suppliers.query.data.value"
              @update:model-value="chooseSupplier"
            />
          </BaseField>
          <p v-if="vendor" class="flex items-center gap-1.5 text-xs text-text-muted">
            <User class="size-3.5" aria-hidden="true" />Vendedor principal: {{ vendor }}
          </p>
          <p v-if="suppliers.query.isError.value" class="flex items-center gap-2 text-xs text-text-muted">
            Não foi possível carregar os fornecedores.
            <BaseButton variant="ghost" size="sm" @click="suppliers.query.refetch()">Tentar novamente</BaseButton>
          </p>
        </div>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-3 border-t border-divider pt-3 text-sm">
        <p class="text-text-muted">
          <span class="text-2xs font-semibold uppercase tracking-wide">Preço de referência</span>
          <span class="ml-2 text-text">{{ referenceText(line.referencePrice, line.referenceSource, line.item.unit) }}</span>
        </p>
        <p class="text-text-muted">
          <span class="text-2xs font-semibold uppercase tracking-wide">Subtotal</span>
          <span class="ml-2 font-semibold text-text tabular-nums">{{ estimate !== null ? formatMoney(estimate) : '—' }}</span>
        </p>
      </div>
    </div>
  </li>
</template>
