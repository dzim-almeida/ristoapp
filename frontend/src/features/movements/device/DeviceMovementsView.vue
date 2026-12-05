<script setup lang="ts">
// "Movimentações" of the shared device (B09, B10; Operational 10 §11.8): what the kitchen did in
// the last 12 hours, every cook's lines, filtered by name. Reading asks for no PIN.
import { ScanLine, TriangleAlert } from '@lucide/vue'
import { keepPreviousData, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { toApiError } from '@/shared/api/errors'
import { operatorsService } from '@/shared/api/operators'
import { BaseAlert, BaseButton, BaseChipGroup, BasePagination, type ChipOption } from '@/shared/components'
import type { DeclaredLossRequest } from '@/shared/composables/useDeclaredLoss'
import { isLabelReadingAvailable, requestLabelReading, type LabelReadingRequest } from '@/shared/composables/useLabelReading'

import type { MyMovementAction } from '../components/MyMovementActionsMenu.vue'
import MyMovementsTable from '../components/MyMovementsTable.vue'
import { DEVICE_LOTS_ROUTE_NAME, MY_MOVEMENTS_PAGE_SIZE } from '../constants'
import type { MyMovement, SavedLoss } from '../types'
import { savedLossText, toKitchenLossDraft } from '../utils'
import DeviceDeclaredLossDialog from './DeviceDeclaredLossDialog.vue'
import { deviceMovementsService } from './service'

/** The list reloads by itself while the tab is visible (§10). */
const REFRESH_MS = 60_000
const ALL = ''

const route = useRoute()
const router = useRouter()
const queryClient = useQueryClient()

const first = (value: unknown) => (Array.isArray(value) ? value[0] : value)

// The cook and the page come from the URL (?quem=, ?pagina=)
const actorName = computed(() => {
  const value = first(route.query.quem)
  return typeof value === 'string' && value.trim() ? value.trim() : null
})
const page = computed(() => {
  const value = Number(first(route.query.pagina))
  return Number.isInteger(value) && value > 1 ? value : 1
})

function setQuery(patch: { quem?: string | null; pagina?: number }): void {
  const query = { ...route.query }
  if ('quem' in patch) {
    if (patch.quem) query.quem = patch.quem
    else delete query.quem
    delete query.pagina
  }
  if (patch.pagina !== undefined) {
    if (patch.pagina > 1) query.pagina = String(patch.pagina)
    else delete query.pagina
  }
  void router.replace({ query })
}

const movements = useQuery({
  queryKey: computed(() => ['device', 'kitchen-movements', actorName.value, page.value]),
  queryFn: () => deviceMovementsService.listKitchenMovements({ actorName: actorName.value, page: page.value }),
  placeholderData: keepPreviousData,
  refetchInterval: REFRESH_MS,
})
const result = computed(() => movements.data.value)
const loadError = computed(() => (movements.error.value ? toApiError(movements.error.value).message : null))

// The chips: "Todos" and one per cook of the device (LIFO order)
const cooks = useQuery({ queryKey: ['device', 'operators'], queryFn: () => operatorsService.listOperators() })
const chipOptions = computed<ChipOption[]>(() => [
  { value: ALL, label: 'Todos' },
  ...(cooks.data.value ?? []).map((operator) => ({ value: operator.name, label: operator.name })),
])
// One chip: the group is multiple, the last one checked wins
const chosen = computed<string[]>({
  get: () => [actorName.value ?? ALL],
  set: (checked) => {
    const current = actorName.value ?? ALL
    const next = checked.find((value) => value !== current) ?? current
    setQuery({ quem: next === ALL ? null : next })
  },
})

const notice = ref<string | null>(null)

function reload(): void {
  void queryClient.invalidateQueries({ queryKey: ['device'] })
}

// --- label reading, through the bridge (the device host, Operational 10) --------------------------
const canRead = computed(() => isLabelReadingAvailable())
async function read(request?: LabelReadingRequest): Promise<void> {
  const answer = await requestLabelReading(request)
  if (answer.status === 'closed' && answer.changed) reload()
}

// --- declare, correct and cancel a loss, with the PIN -------------------------------------------
const lossRequest = shallowRef<DeclaredLossRequest | null>(null)
const lossOpen = ref(false)
const lossCancel = ref(false)

function openLoss(request: DeclaredLossRequest, cancel = false): void {
  notice.value = null
  lossRequest.value = request
  lossCancel.value = cancel
  lossOpen.value = true
}

function onLossSaved(loss: SavedLoss, mode: 'declare' | 'edit'): void {
  const text = savedLossText(loss)
  notice.value = mode === 'edit' ? `Perda corrigida: ${text}.` : `Perda declarada: ${text}.`
}

function onLossCancelled(): void {
  notice.value = 'Perda cancelada.'
}

function onRequest(action: MyMovementAction, row: MyMovement): void {
  notice.value = null
  if (action === 'lot') {
    const code = row.kind === 'production' ? row.reference_code : row.lot_code
    void router.push({ name: DEVICE_LOTS_ROUTE_NAME, query: { busca: code } })
  } else if (action === 'return') {
    if (row.lot_code && row.label) void read({ lotCode: row.lot_code, portionLabel: row.label })
  } else {
    openLoss({ mode: 'edit', loss: toKitchenLossDraft(row) }, action === 'cancel')
  }
}
</script>

<template>
  <section aria-labelledby="device-movements-title" class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div class="min-w-0 flex-1 basis-72">
        <h1 id="device-movements-title" class="text-2xl font-bold tracking-tight text-text">Movimentações</h1>
        <p class="mt-1 text-sm text-text-muted">O que a cozinha fez nas últimas 12 horas.</p>
      </div>
      <div data-part="header-actions" class="flex w-full flex-col gap-3 sm:w-auto sm:flex-row">
        <BaseButton variant="secondary" :leading-icon="TriangleAlert" @click="openLoss({ mode: 'declare' })">Declarar perda</BaseButton>
        <BaseButton v-if="canRead" :leading-icon="ScanLine" @click="read()">Ler etiqueta</BaseButton>
      </div>
    </header>

    <BaseChipGroup v-model="chosen" data-part="actor-filter" :options="chipOptions" legend="Quem fez" />

    <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>

    <MyMovementsTable
      :rows="loadError ? [] : (result?.data ?? [])"
      :loading="movements.isPending.value"
      :error="loadError"
      show-actor
      :day-groups="false"
      pin-checks-author
      empty-title="Nada foi registrado nas últimas 12 horas."
      empty-text="As leituras, devoluções, produções e perdas da cozinha aparecem aqui."
      @request="onRequest"
      @retry="movements.refetch()"
    />

    <BasePagination
      v-if="result && !loadError && result.meta.total_pages > 1"
      :page="page"
      :page-size="MY_MOVEMENTS_PAGE_SIZE"
      :total="result.meta.total_items"
      @update:page="(next) => setQuery({ pagina: next })"
    />

    <p data-part="movements-footer" class="text-xs text-text-muted">"Devolver" abre a leitura da etiqueta. Consultar não pede PIN.</p>

    <DeviceDeclaredLossDialog
      v-model:open="lossOpen"
      :request="lossRequest"
      :start-with-cancel="lossCancel"
      @saved="onLossSaved"
      @cancelled="onLossCancelled"
    />
  </section>
</template>
