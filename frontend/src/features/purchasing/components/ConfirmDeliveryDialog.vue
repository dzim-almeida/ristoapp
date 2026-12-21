<script setup lang="ts">
import { CalendarDays, Check, Clock, Package, User } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseAlert, BaseButton, BaseDialog, BaseField, BaseInput } from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { DELIVERY_MODAL_SCROLL_ROWS, UNIT_LABELS } from '../constants'
import { deliveryWhenSchema } from '../schemas/delivery-form.schema'
import type { DeliveryLineValues, PurchaseItem, SupplierOrder } from '../types'
import { deliveryTotal, nowParts } from '../utils'

const { order, items, lines, withoutSupplier = false, submitting = false, error = null, whenError = null } = defineProps<{
  order: SupplierOrder
  items: PurchaseItem[]
  lines: DeliveryLineValues[]
  withoutSupplier?: boolean
  submitting?: boolean
  /** A general alert of the API (network, 5xx, 403). */
  error?: string | null
  /** The error of the date field from the API (`RECEIVED_AT_IN_FUTURE`). */
  whenError?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [when: { date: string; time: string }] }>()

const auth = useAuthStore()
const date = ref('')
const time = ref('')
const localError = ref<string | null>(null)

// "Agora" each time the modal opens
watch(open, (isOpen) => {
  if (!isOpen) return
  const now = nowParts()
  date.value = now.date
  time.value = now.time
  localError.value = null
})

const came = computed(() => lines.map((line, index) => ({ line, item: items[index]! })).filter((each) => !each.line.missed))
const missed = computed(() => lines.map((line, index) => ({ line, item: items[index]! })).filter((each) => each.line.missed))
const many = computed(() => lines.length > DELIVERY_MODAL_SCROLL_ROWS)
const total = computed(() => deliveryTotal(lines))
const supplierName = computed(() => order.supplier?.name ?? null)
const intro = computed(() =>
  supplierName.value
    ? `Confira a entrega de ${supplierName.value} antes de lançar no estoque.`
    : 'Confira a entrega dos insumos sem fornecedor antes de lançar no estoque.',
)
const counter = computed(() => {
  const parts = [`${lines.length} insumos`]
  if (missed.value.length > 0) parts.push(`${missed.value.length} ${missed.value.length === 1 ? 'fica pendente' : 'ficam pendentes'}`)
  return parts.join(' · ')
})
const pendingText = computed(() =>
  missed.value.length === 1
    ? `${missed.value[0]!.item.item.name} continua pendente e pode vir numa próxima entrega.`
    : `${missed.value.length} insumos continuam pendentes e podem vir numa próxima entrega.`,
)
const dateError = computed(() => localError.value ?? whenError ?? undefined)

function confirm(): void {
  const result = deliveryWhenSchema.safeParse({ date: date.value, time: time.value })
  if (!result.success) {
    localError.value = result.error.issues[0]!.message
    return
  }
  localError.value = null
  emit('confirm', { date: date.value, time: time.value })
}

const quantityOf = (item: PurchaseItem, line: DeliveryLineValues): string =>
  item.package ? `${formatDecimal(line.quantity)} ${item.package.name}` : `${formatDecimal(line.quantity)} ${UNIT_LABELS[item.unit ?? item.item.unit]}`
</script>

<template>
  <BaseDialog v-model:open="open" title="Confirmar entrega" :icon="Package" size="md" :dismissible="!submitting">
    <div class="flex flex-col gap-4">
      <p class="text-sm text-text-body" data-part="intro">{{ intro }}</p>
      <p v-if="many" class="text-xs font-medium text-text-muted" data-part="counter">{{ counter }}</p>

      <div class="overflow-hidden rounded-xl border border-border">
        <div class="overflow-y-auto" :class="many ? 'max-h-72' : ''" data-part="rows" :data-scroll="many">
          <table class="w-full text-sm">
            <thead class="sticky top-0 bg-surface-subtle">
              <tr class="text-left text-2xs font-semibold uppercase tracking-wide text-text-muted">
                <th class="px-3 py-2 font-semibold">Insumo</th>
                <th class="px-3 py-2 font-semibold">Quantidade</th>
                <th class="px-3 py-2 text-right font-semibold">Valor</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="each in came" :key="each.line.purchaseItemId" class="border-t border-divider" data-part="came">
                <td class="px-3 py-2 text-text">{{ each.item.item.name }}</td>
                <td class="px-3 py-2 tabular-nums text-text-body">{{ quantityOf(each.item, each.line) }}</td>
                <td class="px-3 py-2 text-right font-semibold text-text tabular-nums">{{ formatMoney(each.line.totalValue) }}</td>
              </tr>
              <tr v-for="each in missed" :key="each.line.purchaseItemId" class="border-t border-divider bg-surface-subtle text-text-muted" data-part="missed">
                <td class="px-3 py-2">{{ each.item.item.name }}</td>
                <td class="px-3 py-2"><span class="font-medium text-amber">Pendente</span></td>
                <td class="px-3 py-2 text-right">—</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="flex items-center justify-between border-t border-border bg-surface-subtle px-3 py-2 text-sm">
          <span class="font-semibold text-text">Total do recebimento</span>
          <span class="font-bold text-text tabular-nums" data-part="total">{{ formatMoney(total) }}</span>
        </div>
      </div>

      <BaseAlert v-if="missed.length > 0" tone="info" data-part="pending-alert">{{ pendingText }}</BaseAlert>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <BaseField label="Data do recebimento" :error="dateError" required>
          <BaseInput v-model="date" name="delivery-date" :leading-icon="CalendarDays" mask="##/##/####" inputmode="numeric" placeholder="DD/MM/AAAA" />
        </BaseField>
        <BaseField label="Hora" required>
          <BaseInput v-model="time" name="delivery-time" :leading-icon="Clock" mask="##:##" inputmode="numeric" placeholder="HH:MM" />
        </BaseField>
      </div>

      <p class="flex items-center gap-2 text-sm text-text-body" data-part="received-by">
        <User class="size-4 text-text-muted" aria-hidden="true" />Recebido por {{ auth.user?.name ?? '' }}
      </p>
      <p v-if="withoutSupplier" class="text-xs text-text-muted" data-part="without-supplier">
        Recebido sem fornecedor: o estoque entra e o preço do fornecedor não muda.
      </p>
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    </div>

    <template #footer>
      <BaseButton variant="secondary" :disabled="submitting" @click="open = false">Voltar</BaseButton>
      <BaseButton :leading-icon="Check" :loading="submitting" @click="confirm">Confirmar entrega</BaseButton>
    </template>
  </BaseDialog>
</template>
