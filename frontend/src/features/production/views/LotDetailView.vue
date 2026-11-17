<script setup lang="ts">
import { ArrowLeft } from '@lucide/vue'
import { computed, ref, shallowRef, watch } from 'vue'
import { RouterLink, useRoute, useRouter, type RouteLocationRaw } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { ApiError } from '@/shared/api/errors'
import { BaseAlert, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'

import DeclaredOperatorDialog from '../components/DeclaredOperatorDialog.vue'
import LotDetailsCard from '../components/LotDetailsCard.vue'
import LotDiscardDialog from '../components/LotDiscardDialog.vue'
import LotHeader from '../components/LotHeader.vue'
import LotInputsTable from '../components/LotInputsTable.vue'
import LotLabelsTable from '../components/LotLabelsTable.vue'
import LotMovementsTable from '../components/LotMovementsTable.vue'
import LotQrCard from '../components/LotQrCard.vue'
import LotSummaryCards from '../components/LotSummaryCards.vue'
import { useDiscardLot } from '../composables/useDiscardLot'
import { useLot } from '../composables/useLot'
import { useLotLabels } from '../composables/useLotLabels'
import { MOVEMENTS_ROUTE_NAME } from '../constants'
import { LOTS_ROUTE_NAME } from '../route'
import type { LotLabel, OperatorIdentity } from '../types'
import { useProductionApi } from '../composables/useProductionApi'

const { routeName, device } = useProductionApi()
const props = defineProps<{ lotId: string }>()

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
// "Registrar Saída" and the movements page: admin and stockist (decision 37)
// Never on the device: it reads no user session there (operational decision 34)
const canSeeMovements = computed(() => !device && auth.hasRole('admin', 'stockist'))

const { lot, loading, notFound, error, refetch, labels, inputs, inputsLoading, movements, movementsLoading, movementsPage } = useLot(
  computed(() => props.lotId),
)
const printing = useLotLabels()
const discarding = useDiscardLot()

/** The lot only, without a portion (D3). */
const qrValue = computed(() => `${window.location.origin}/l/${props.lotId}`)
const printableCount = computed(() => labels.value?.labels.filter((label) => label.printable).length ?? 0)

// On the device a reprint asks who does it first, no PIN (decision 43): the name, then the print
const reprintOpen = ref(false)
const reprintOf = ref<string[] | undefined>(undefined)

async function print(portionIds?: string[]): Promise<void> {
  if (!labels.value) return
  if (!device) {
    await printing.print(labels.value, portionIds)
    return
  }
  reprintOf.value = portionIds
  reprintOpen.value = true
}
async function reprint(operator: OperatorIdentity): Promise<void> {
  if (!labels.value) return
  const printed = await printing.print(labels.value, reprintOf.value, operator)
  // A refusal (LOT_EXPIRED...) shows on the page, as in the app
  if (printed || printing.error.value) reprintOpen.value = false
}
const printAll = () => print()
const printOne = (label: LotLabel) => print([label.portion_id])

// "?imprimir=todas" (Inventory 20) prints every printable label once the labels arrive; the parameter leaves the URL
watch(
  [labels, () => route.query.imprimir],
  ([current, asked]) => {
    if (!current || asked !== 'todas') return
    const query = { ...route.query }
    delete query.imprimir
    void router.replace({ query })
    void print()
  },
  { immediate: true },
)

const discardOpen = ref(false)
const discardError = ref<string | null>(null)
const discardPinError = shallowRef<ApiError | null>(null)
const notice = ref<string | null>(null)

function openDiscard(): void {
  discardError.value = null
  discardPinError.value = null
  discardOpen.value = true
}

// On the device, with who confirms with the PIN (Production 19)
async function discard(operator?: OperatorIdentity): Promise<void> {
  discardError.value = null
  const result = await discarding.discard(props.lotId, operator)
  if ('error' in result) {
    if (result.pin) discardPinError.value = result.pin
    else discardError.value = result.error
    return
  }
  discardOpen.value = false
  notice.value = `Lote ${result.lot.code} descartado. A perda foi lançada com o motivo "Validade vencida".`
}

/** Movements: Saída with the lot already chosen (Transactions 14 opens the modal filled). */
function registerExit(): void {
  const current = lot.value
  if (!current) return
  void router.push({ name: MOVEMENTS_ROUTE_NAME, query: { novo: 'saida', insumo: current.item.id, lote: current.id } })
}

const movementsLink = computed<RouteLocationRaw | null>(() =>
  canSeeMovements.value && lot.value ? { name: MOVEMENTS_ROUTE_NAME, query: { busca: lot.value.item.name } } : null,
)
</script>

<template>
  <section aria-labelledby="lot-title" class="flex flex-col gap-6">
    <div>
      <RouterLink v-slot="{ navigate }" :to="{ name: routeName(LOTS_ROUTE_NAME) }" custom>
        <BaseButton variant="secondary" size="sm" :leading-icon="ArrowLeft" @click="navigate">Voltar para Lotes e Validade</BaseButton>
      </RouterLink>
    </div>

    <div v-if="loading" data-part="loading" class="flex flex-col gap-4" aria-busy="true">
      <BaseSkeleton class="h-9 w-80" />
      <BaseSkeleton class="h-28 w-full" />
      <BaseSkeleton class="h-64 w-full" />
    </div>

    <BaseEmptyState
      v-else-if="notFound"
      id="lot-title"
      title="Lote não encontrado."
      description="Ele pode ser de outra empresa ou o endereço está errado."
      as="h1"
    >
      <template #actions>
        <RouterLink v-slot="{ navigate }" :to="{ name: routeName(LOTS_ROUTE_NAME) }" custom>
          <BaseButton @click="navigate">Ver lotes</BaseButton>
        </RouterLink>
      </template>
    </BaseEmptyState>

    <BaseAlert v-else-if="error" tone="danger" live>
      <div class="flex flex-wrap items-center justify-between gap-3">
        <span>Não foi possível carregar o lote.</span>
        <BaseButton variant="secondary" size="sm" @click="refetch">Tentar de novo</BaseButton>
      </div>
    </BaseAlert>

    <template v-else-if="lot">
      <LotHeader
        :lot="lot"
        :can-register-exit="canSeeMovements"
        :can-print="printableCount > 0"
        :printing="printing.busy.value"
        @print="printAll"
        @discard="openDiscard"
        @register-exit="registerExit"
      />

      <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>
      <BaseAlert v-if="printing.error.value" data-part="print-error" tone="danger" live>{{ printing.error.value }}</BaseAlert>

      <LotSummaryCards :lot="lot" />

      <div class="grid gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,28rem)]">
        <LotDetailsCard :lot="lot" />
        <LotQrCard :code="lot.code" :qr-value="qrValue" />
      </div>

      <LotInputsTable :inputs="inputs ?? []" :loading="inputsLoading" />
      <LotLabelsTable v-if="labels" :labels="labels" :busy="printing.busy.value" @print-all="printAll" @print="printOne" />
      <LotMovementsTable
        v-model:page="movementsPage"
        :movements="movements"
        :unit="lot.item.unit"
        :loading="movementsLoading"
        :movements-link="movementsLink"
      />

      <LotDiscardDialog v-model:open="discardOpen" :lot="lot" :busy="discarding.pending.value" :error="discardError" :pin-error="discardPinError" @confirm="discard" />
      <DeclaredOperatorDialog
        v-if="device"
        v-model:open="reprintOpen"
        title="Quem está reimprimindo?"
        :description="`Escolha seu nome para imprimir as etiquetas do lote ${lot.code}.`"
        :busy="printing.busy.value"
        @chosen="reprint"
      />
    </template>
  </section>
</template>
