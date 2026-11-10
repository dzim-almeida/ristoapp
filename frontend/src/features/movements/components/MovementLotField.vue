<script setup lang="ts">
import { ScanLine, TriangleAlert, X } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseBadge, BaseButton, BaseIconButton, BaseLotCodeInput } from '@/shared/components'
import { addDecimal } from '@/shared/utils/decimal'

import { findLot } from '../composables/useItemLots'
import { UNIT_LABELS } from '../constants'
import type { MovementLot, Unit } from '../types'
import { earlierExpiring, formatDateTime, formatQuantity } from '../utils'
import QrScanDialog from './QrScanDialog.vue'

const {
  itemId,
  unit,
  lots,
  outgoing,
  error = undefined,
} = defineProps<{
  itemId: string
  unit: Unit
  /** The lots of the item (D1). */
  lots: MovementLot[]
  /** Saída: an expired or depleted lot is refused here; Ajuste "Acrescentar" accepts it (Transactions 13 D2). */
  outgoing: boolean
  error?: string
}>()

/** The chosen lot; null = the automatic order (PVPS). */
const lotId = defineModel<string | null>({ required: true })

const lot = ref<MovementLot | null>(null)
const lookupError = ref<string | null>(null)
const searching = ref(false)
const qrOpen = ref(false)
const number = ref('')

// The lot set from outside (the lot page) shows its card
watch(
  [lotId, () => lots],
  async ([id]) => {
    if (!id) {
      lot.value = null
      return
    }
    if (lot.value?.id === id) return
    const known = lots.find((candidate) => candidate.id === id)
    if (known) {
      lot.value = known
      return
    }
    const found = await findLot({ id })
    if ('lot' in found) lot.value = found.lot
  },
  { immediate: true },
)

async function choose(by: { code: string } | { id: string }): Promise<void> {
  lookupError.value = null
  searching.value = true
  const found = await findLot(by)
  searching.value = false
  if ('error' in found) {
    lookupError.value = found.error.status === 404 ? 'Lote não encontrado.' : found.error.message
    return
  }
  if (found.lot.item.id !== itemId) {
    lookupError.value = 'Este lote é de outro insumo.'
    return
  }
  lot.value = found.lot
  lotId.value = found.lot.id
}

function clear(): void {
  lot.value = null
  lotId.value = null
  lookupError.value = null
  number.value = ''
}

const stored = computed(() => (lot.value ? addDecimal(lot.value.balance, `-${lot.value.separated_quantity}`, 3) : null))
/** A Saída never takes from an expired or depleted lot (decisions 66 and 70). */
const localError = computed(() => {
  if (!lot.value || !outgoing) return null
  if (lot.value.status === 'expired') return 'Este lote venceu: descarte-o em Lotes e Validade.'
  if (lot.value.status === 'depleted') return 'Este lote não tem saldo guardado.'
  return null
})
const earlier = computed(() => (lot.value && outgoing && !localError.value ? earlierExpiring(lot.value, lots) : null))
const shortDate = (iso: string) => formatDateTime(iso).slice(0, 5) + formatDateTime(iso).slice(10)
const fieldError = computed(() => lookupError.value ?? localError.value ?? error)

defineExpose({ blocked: computed(() => Boolean(localError.value)) })
</script>

<template>
  <section data-part="lot-field" class="flex flex-col gap-3">
    <BaseLotCodeInput v-if="!lot" v-model:number="number" :error="fieldError" @submit="(code) => choose({ code })">
      <template #append>
        <BaseButton variant="secondary" :loading="searching" :leading-icon="ScanLine" @click="qrOpen = true">QR</BaseButton>
      </template>
    </BaseLotCodeInput>
    <p v-if="!lot" class="-mt-1 text-xs text-text-muted">Opcional · sem lote, sai o que vence primeiro.</p>

    <div v-else data-part="lot-card" class="flex flex-col gap-2 rounded-xl border border-border p-3">
      <div class="flex items-start justify-between gap-2">
        <div>
          <p class="flex flex-wrap items-center gap-2 text-sm">
            <span class="text-xs font-semibold tracking-wider text-text-body uppercase">Lote</span>
            <span class="font-mono font-bold text-primary">{{ lot.code }}</span>
            <BaseBadge :tone="lot.status === 'expired' ? 'danger' : lot.status === 'expiring' ? 'amber' : lot.status === 'depleted' ? 'neutral' : 'success'" shape="pill" size="sm">
              {{ { valid: 'Válido', expiring: 'Vence em breve', expired: 'Vencido', depleted: 'Esgotado' }[lot.status] }}
            </BaseBadge>
          </p>
          <p class="text-xs text-text-muted">
            Validade {{ formatDateTime(lot.expires_at) }} · {{ lot.conservation_mode.name }} · {{ formatQuantity(stored ?? '0', UNIT_LABELS[unit]) }} guardados
          </p>
        </div>
        <BaseIconButton :icon="X" label="Limpar o lote" @click="clear" />
      </div>
      <p v-if="fieldError" data-part="lot-error" class="text-sm text-danger">{{ fieldError }}</p>
      <!-- Decision 68: informed, never blocked (Transactions 13 D3) -->
      <div
        v-if="earlier"
        data-part="earlier-warning"
        role="status"
        class="flex items-start gap-2 rounded-lg border border-amber-border/70 bg-amber-soft p-3 text-xs text-amber"
      >
        <TriangleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <p>
          <strong>{{ earlier.code }}</strong> vence antes ({{ shortDate(earlier.expires_at) }}). A saída vai tirar do {{ lot.code }}
          ({{ shortDate(lot.expires_at) }}, {{ formatQuantity(stored ?? '0', UNIT_LABELS[unit]) }} guardados), como informado.
        </p>
      </div>
    </div>

    <QrScanDialog v-model:open="qrOpen" @read="(id) => choose({ id })" />
  </section>
</template>
