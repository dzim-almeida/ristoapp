<script setup lang="ts">
// "Minhas movimentações" of the cook (B11; Inventory 34): what the person registered in the last
// 7 days. The loss dialogs are this feature's; the label reading comes through the bridge.
import { ScanLine, TriangleAlert } from '@lucide/vue'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BasePagination } from '@/shared/components'
import type { DeclaredLossRequest } from '@/shared/composables/useDeclaredLoss'
import { isLabelReadingAvailable, requestLabelReading, type LabelReadingRequest } from '@/shared/composables/useLabelReading'

import CancelLossDialog, { type CancellableLoss } from '../components/CancelLossDialog.vue'
import DeclaredLossDialog from '../components/DeclaredLossDialog.vue'
import type { MyMovementAction } from '../components/MyMovementActionsMenu.vue'
import MyMovementsTable from '../components/MyMovementsTable.vue'
import { useMyMovements } from '../composables/useMyMovements'
import { LOTS_ROUTE_NAME, MY_MOVEMENTS_PAGE_SIZE, movementsKeys } from '../constants'
import type { MyMovement, SavedLoss } from '../types'
import { savedLossText, toKitchenLossDraft } from '../utils'

const route = useRoute()
const router = useRouter()
const queryClient = useQueryClient()

// The page comes from the URL (?pagina=), as the Movimentações
const page = computed(() => {
  const value = Number(Array.isArray(route.query.pagina) ? route.query.pagina[0] : route.query.pagina)
  return Number.isInteger(value) && value > 1 ? value : 1
})

function setPage(next: number): void {
  const query = { ...route.query }
  if (next > 1) query.pagina = String(next)
  else delete query.pagina
  void router.replace({ query })
}

const movements = useMyMovements(page)
const result = computed(() => movements.data.value)
const loadError = computed(() => (movements.error.value ? toApiError(movements.error.value).message : null))

const notice = ref<string | null>(null)

function reload(): void {
  void queryClient.invalidateQueries({ queryKey: movementsKeys.all })
}

// --- label reading, through the bridge (Inventory 32) -------------------------------------------
async function read(request?: LabelReadingRequest): Promise<void> {
  const answer = await requestLabelReading(request)
  if (answer.status === 'closed' && answer.changed) reload()
}

// --- declare, correct and cancel a loss (Transactions 20) ---------------------------------------
const lossRequest = shallowRef<DeclaredLossRequest | null>(null)
const lossOpen = ref(false)
const cancelling = ref<CancellableLoss | null>(null)
const cancelOpen = ref(false)

function declareLoss(): void {
  lossRequest.value = { mode: 'declare' }
  lossOpen.value = true
}

function onLossSaved(loss: SavedLoss, mode: 'declare' | 'edit'): void {
  const text = savedLossText(loss)
  notice.value = mode === 'edit' ? `Perda corrigida: ${text}.` : `Perda declarada: ${text}.`
  reload()
}

function onCancelled(): void {
  notice.value = 'Perda cancelada.'
  reload()
}

function onRequest(action: MyMovementAction, row: MyMovement): void {
  notice.value = null
  if (action === 'lot') {
    const code = row.kind === 'production' ? row.reference_code : row.lot_code
    void router.push({ name: LOTS_ROUTE_NAME, query: { busca: code } })
  } else if (action === 'return') {
    if (row.lot_code && row.label) void read({ lotCode: row.lot_code, portionLabel: row.label })
  } else if (action === 'edit') {
    lossRequest.value = { mode: 'edit', loss: toKitchenLossDraft(row) }
    lossOpen.value = true
  } else {
    cancelling.value = { id: row.loss_id ?? row.id, item: row.item, quantity: row.quantity, unit: row.item.unit, occurred_at: row.occurred_at }
    cancelOpen.value = true
  }
}
</script>

<template>
  <section aria-labelledby="my-movements-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 id="my-movements-title" class="text-2xl font-bold tracking-tight text-text">Minhas movimentações</h1>
        <p class="mt-1 text-sm text-text-muted">O que você registrou nos últimos 7 dias.</p>
      </div>
      <div data-part="header-actions" class="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
        <BaseButton variant="secondary" :leading-icon="TriangleAlert" @click="declareLoss">Declarar perda</BaseButton>
        <BaseButton v-if="isLabelReadingAvailable()" :leading-icon="ScanLine" @click="read()">Ler etiqueta</BaseButton>
      </div>
    </header>

    <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>

    <MyMovementsTable
      :rows="loadError ? [] : (result?.data ?? [])"
      :loading="movements.isPending.value"
      :error="loadError"
      @request="onRequest"
      @retry="movements.refetch()"
    />

    <BasePagination
      v-if="result && !loadError && result.meta.total_pages > 1"
      :page="page"
      :page-size="MY_MOVEMENTS_PAGE_SIZE"
      :total="result.meta.total_items"
      @update:page="setPage"
    />

    <DeclaredLossDialog v-model:open="lossOpen" :request="lossRequest" @saved="onLossSaved" />
    <CancelLossDialog v-model:open="cancelOpen" :loss="cancelling" @cancelled="onCancelled" />
  </section>
</template>
