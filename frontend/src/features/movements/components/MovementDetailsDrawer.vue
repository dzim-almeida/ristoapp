<script setup lang="ts">
import { RefreshCcw } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseButton, BaseDrawer } from '@/shared/components'

import {
  COUNT_NOT_REVERSIBLE,
  LOT_ROUTE_NAME,
  PRODUCTION_NOT_REVERSIBLE,
  PURCHASE_NOT_REVERSIBLE,
  SALE_NOT_REVERSIBLE,
  UNIT_LABELS,
} from '../constants'
import type { Movement } from '../types'
import {
  formatDateTime,
  formatQuantity,
  formatSignedQuantity,
  formatUnitCost,
  isCostAdjustment,
  itemLabel,
  movementQuantityText,
  movementValueText,
} from '../utils'
import MovementReference from './MovementReference.vue'
import MovementTypeBadge from './MovementTypeBadge.vue'

const { movement } = defineProps<{
  /** The row itself: there is no detail route (D4). Kept while the panel closes. */
  movement: Movement | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ reverse: [movement: Movement] }>()

const auth = useAuthStore()
const isAdmin = computed(() => auth.hasRole('admin'))
const canReverse = computed(() => Boolean(movement?.is_reversible) && isAdmin.value)

// Two panels on top of each other confuse the focus: this one closes first (D3 of Transactions 07)
function requestReversal(): void {
  if (!movement) return
  open.value = false
  emit('reverse', movement)
}

const notReversibleNote = computed(() => {
  if (movement?.origin === 'production') return PRODUCTION_NOT_REVERSIBLE
  if (movement?.origin === 'sales') return SALE_NOT_REVERSIBLE
  if (movement?.origin === 'stock_count') return COUNT_NOT_REVERSIBLE
  if (movement?.origin === 'purchasing') return PURCHASE_NOT_REVERSIBLE
  return null
})

const REFERENCE_LABELS = {
  sales: 'Lançamento de vendas',
  stock_count: 'Contagem',
  purchasing: 'Compra',
  production: 'Ordem de produção',
} as const
const referenceLabel = (origin: keyof typeof REFERENCE_LABELS): string => REFERENCE_LABELS[origin]

const description = computed(() => (movement ? `${movement.code} · ${formatDateTime(movement.effective_at)}` : ''))
const balanceAfter = computed(() =>
  movement?.balance_after != null ? formatQuantity(movement.balance_after, UNIT_LABELS[movement.item.unit] ?? '') : '—',
)
</script>

<template>
  <BaseDrawer
    v-model:open="open"
    variant="panel"
    side="right"
    width="lg"
    title="Detalhes do lançamento"
    :description="description"
  >
    <dl v-if="movement" data-part="details" class="grid grid-cols-[minmax(0,9rem)_minmax(0,1fr)] gap-x-4 gap-y-3 text-sm">
      <dt class="text-text-muted">Tipo</dt>
      <dd><MovementTypeBadge :type="movement.movement_type" :origin="movement.origin" :kind="movement.item.kind" /></dd>
      <dt class="text-text-muted">Insumo</dt>
      <dd class="font-semibold text-text">{{ itemLabel(movement) }}</dd>
      <dt class="text-text-muted">Categoria</dt>
      <dd class="text-text-body">{{ movement.item.category_name }}</dd>
      <dt class="text-text-muted">Quantidade</dt>
      <dd data-part="quantity" class="text-text-body tabular-nums">{{ movementQuantityText(movement) }}</dd>
      <!-- Inventory 60: a cost adjustment sets the cost; its value is the stock value difference -->
      <dt class="text-text-muted">{{ isCostAdjustment(movement) ? 'Custo médio novo' : 'Custo unitário' }}</dt>
      <dd class="text-text-body tabular-nums">{{ formatUnitCost(movement.unit_cost, movement.quantity_unit) ?? '—' }}</dd>
      <dt class="text-text-muted">{{ isCostAdjustment(movement) ? 'Diferença no estoque' : 'Valor total' }}</dt>
      <dd data-part="total-value" class="text-text-body tabular-nums">{{ movementValueText(movement) }}</dd>
      <dt class="text-text-muted">Saldo depois</dt>
      <dd data-part="balance-after" class="text-text-body tabular-nums">{{ balanceAfter }}</dd>
      <dt class="text-text-muted">Lançado por</dt>
      <dd class="text-text-body">{{ movement.actor_name }}</dd>
      <template v-if="movement.reference && movement.origin">
        <dt data-part="reference-label" class="text-text-muted">
          {{ referenceLabel(movement.origin) }}
        </dt>
        <dd>
          <MovementReference :reference="movement.reference" :origin="movement.origin" class="font-semibold" />
        </dd>
      </template>
      <!-- The lots the line touched, "Sem lote" first (Transactions 13) -->
      <template v-if="movement.lots && movement.lots.length > 0">
        <dt class="text-text-muted">Lotes</dt>
        <dd data-part="lots">
          <ul class="flex flex-col gap-1">
            <li v-for="(line, index) in movement.lots" :key="line.lot?.id ?? `none-${index}`" class="flex items-center justify-between gap-3">
              <RouterLink
                v-if="line.lot"
                :to="{ name: LOT_ROUTE_NAME, params: { lotId: line.lot.id } }"
                class="font-mono font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
              >
                {{ line.lot.code }}
              </RouterLink>
              <span v-else class="text-text-body">Sem lote</span>
              <span class="text-text-body tabular-nums">{{ formatSignedQuantity(line.quantity, UNIT_LABELS[movement.item.unit] ?? '') }}</span>
            </li>
          </ul>
        </dd>
      </template>
      <dt class="text-text-muted">Motivo</dt>
      <dd class="break-words text-text-body">{{ movement.reason ?? '—' }}</dd>
      <dt class="text-text-muted">Observações</dt>
      <dd class="break-words whitespace-pre-line text-text-body">{{ movement.notes || '—' }}</dd>
      <template v-if="movement.reversal_of">
        <dt class="text-text-muted">Estorno de</dt>
        <dd data-part="link" class="font-mono font-semibold text-primary">{{ movement.reversal_of.code }}</dd>
      </template>
      <template v-if="movement.reversed_by">
        <dt class="text-text-muted">Estornado por</dt>
        <dd data-part="link" class="font-mono font-semibold text-primary">{{ movement.reversed_by.code }}</dd>
      </template>
      <!-- Transactions 26: the line the system wrote to close the value of a reversal -->
      <template v-if="movement.compensates">
        <dt class="text-text-muted">Compensa o estorno</dt>
        <dd data-part="link" class="font-mono font-semibold text-primary">{{ movement.compensates.code }}</dd>
      </template>
    </dl>

    <template #footer>
      <!-- Lines with an origin are never reversed alone: the admin learns the way out (production
           decision 25, Transactions 16 D6) -->
      <p v-if="isAdmin && notReversibleNote" data-part="not-reversible" class="mb-3 text-xs text-text-muted">
        {{ notReversibleNote }}
      </p>
      <div class="flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
        <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
        <BaseButton v-if="canReverse" :leading-icon="RefreshCcw" @click="requestReversal">Estornar</BaseButton>
      </div>
    </template>
  </BaseDrawer>
</template>
