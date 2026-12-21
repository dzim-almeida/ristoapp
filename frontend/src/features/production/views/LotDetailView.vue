<script setup lang="ts">
import { ArrowLeft, ScanLine } from '@lucide/vue'
import { computed, ref, shallowRef, watch } from 'vue'
import { RouterLink, useRoute, useRouter, type RouteLocationRaw } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { ApiError } from '@/shared/api/errors'
import { BaseAlert, BaseBadge, BaseButton, BaseEmptyState, BaseSkeleton } from '@/shared/components'
import { isLabelReadingAvailable, requestLabelReading } from '@/shared/composables/useLabelReading'

import DeclaredOperatorDialog from '../components/DeclaredOperatorDialog.vue'
import LotDetailsCard from '../components/LotDetailsCard.vue'
import LotDiscardDialog from '../components/LotDiscardDialog.vue'
import LotHeader from '../components/LotHeader.vue'
import LotInputsTable from '../components/LotInputsTable.vue'
import LotLabelsTable from '../components/LotLabelsTable.vue'
import LotMovementsTable from '../components/LotMovementsTable.vue'
import LotQrCard from '../components/LotQrCard.vue'
import LotSummaryCards from '../components/LotSummaryCards.vue'
import ReverseReadingDialog from '../components/ReverseReadingDialog.vue'
import { PORTION_STATUS_PRESENTATION } from '../components/lot-presentation'
import { useDiscardLot } from '../composables/useDiscardLot'
import { useLot } from '../composables/useLot'
import { useLotLabelUses, useReverseReading } from '../composables/useLotLabelUses'
import { useLotLabels } from '../composables/useLotLabels'
import { MOVEMENTS_ROUTE_NAME } from '../constants'
import { LOTS_ROUTE_NAME } from '../route'
import type { LabelUse, LotLabel, OperatorIdentity, ReverseReadingPayload } from '../types'
import { formatDateTime, formatQuantity } from '../utils'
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
  canSeeMovements,
)
const printing = useLotLabels()
const discarding = useDiscardLot()

// --- readings (Production 21): the last one of each label, read and give back -------------------
const lotLabelUses = useLotLabelUses(
  computed(() => props.lotId),
  computed(() => !device),
)
// The app with the reading host (D2); "Estornar leitura" is the admin's (Production 23, decision 152)
const canRead = computed(() => !device && isLabelReadingAvailable())
const canReverse = computed(() => !device && auth.hasRole('admin'))
// "Descartar vencido" is a write: the app's cook only consults (decision 159)
const canDiscard = computed(() => device || auth.hasRole('admin', 'stockist'))

function reload(): void {
  void refetch()
  void lotLabelUses.refetch()
}

async function read(label?: LotLabel): Promise<void> {
  const portionNumber = label?.portion_number ?? highlight.value
  if (portionNumber === null) return
  const answer = await requestLabelReading({ lotId: props.lotId, portionNumber })
  if (answer.status === 'closed' && answer.changed) reload()
}

/** The header's "Ler etiqueta" (D05): the dialog opens on the scan, any label of any lot. */
async function scan(): Promise<void> {
  const answer = await requestLabelReading()
  if (answer.status === 'closed' && answer.changed) reload()
}

const reversing = useReverseReading()
const reversedUse = ref<LabelUse | null>(null)
const reverseOpen = ref(false)
const reversePasswordError = ref<string | null>(null)
const reverseError = ref<string | null>(null)

/** "Estornar leitura" (admin, decision 152): the password and the reason, in the dialog. */
function openReverse(use: LabelUse): void {
  notice.value = null
  reversedUse.value = use
  reversePasswordError.value = null
  reverseError.value = null
  reverseOpen.value = true
}

async function reverse(payload: ReverseReadingPayload): Promise<void> {
  const use = reversedUse.value
  if (!use) return
  reversePasswordError.value = null
  reverseError.value = null
  const result = await reversing.reverse(use.id, payload)
  if ('use' in result) {
    reverseOpen.value = false
    notice.value = 'Leitura estornada. A etiqueta voltou ao estoque.'
    reload()
    return
  }
  if (result.error.code === 'INVALID_PASSWORD') reversePasswordError.value = result.error.message
  else reverseError.value = result.error.message
}

// --- the QR page (D07): "?p=" highlights a portion; opening it never writes ---------------------
const highlight = computed<number | null>(() => {
  const value = Number(route.query.p)
  return Number.isInteger(value) && value > 0 ? value : null
})
const highlighted = computed(() => labels.value?.labels.find((label) => label.portion_number === highlight.value) ?? null)
/** "Porção 3 de 10"; the remainder, a leftover or the whole lot keep their own label. */
const qrTitle = computed(() => {
  const label = highlighted.value?.label ?? ''
  const total = lot.value?.portion_count
  return label.startsWith('Porção ') && total ? `${label} de ${total}` : label
})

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

// On the device, with who confirms with the PIN (Production 19); the justification goes with it (163)
async function discard(justification: string, operator?: OperatorIdentity): Promise<void> {
  discardError.value = null
  const result = await discarding.discard(props.lotId, justification, operator)
  if ('error' in result) {
    if (result.pin) discardPinError.value = result.pin
    else discardError.value = result.error
    return
  }
  discardOpen.value = false
  notice.value = `Lote ${result.lot.code} descartado. A perda foi lançada com o motivo "Validade vencida".`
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
        :can-read="canRead"
        :can-print="printableCount > 0"
        :printing="printing.busy.value"
        :can-discard="canDiscard"
        @print="printAll"
        @discard="openDiscard"
        @read="scan()"
      />

      <!-- D07: the portion of the QR on top; reading it is a choice of the person -->
      <section
        v-if="highlighted && labels"
        data-part="qr-portion"
        aria-labelledby="qr-portion-title"
        class="flex flex-col gap-3 rounded-2xl border-2 border-primary/40 bg-primary-soft/40 p-5"
      >
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 id="qr-portion-title" class="text-lg font-bold text-text">
            {{ qrTitle }}
          </h2>
          <BaseBadge :tone="PORTION_STATUS_PRESENTATION[highlighted.status].tone" shape="pill">
            {{ PORTION_STATUS_PRESENTATION[highlighted.status].label }}
          </BaseBadge>
        </div>
        <p class="text-sm text-text-body">{{ formatQuantity(highlighted.quantity, labels.unit) }} · vence {{ formatDateTime(lot.expires_at) }}</p>
        <BaseButton v-if="canRead" :leading-icon="ScanLine" class="w-full" @click="read()">Ler etiqueta</BaseButton>
        <p data-part="qr-no-write" class="text-xs text-text-muted">Abrir este link não tira nada do estoque.</p>
      </section>

      <BaseAlert v-if="notice" floating tone="success" live>{{ notice }}</BaseAlert>
      <BaseAlert v-if="reverseError && !reverseOpen" data-part="reverse-error" tone="danger" live>{{ reverseError }}</BaseAlert>
      <BaseAlert v-if="printing.error.value" data-part="print-error" tone="danger" live>{{ printing.error.value }}</BaseAlert>

      <LotSummaryCards :lot="lot" />

      <div class="grid gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,28rem)]">
        <LotDetailsCard :lot="lot" />
        <LotQrCard :code="lot.code" :qr-value="qrValue" />
      </div>

      <LotInputsTable :items="inputs ?? []" :loading="inputsLoading" />
      <LotLabelsTable
        v-if="labels"
        :labels="labels"
        :busy="printing.busy.value || reversing.pending.value"
        :last-uses="lotLabelUses.lastUses.value"
        :can-read="canRead"
        :can-reverse="canReverse"
        :highlight="highlight"
        @print-all="printAll"
        @print="printOne"
        @read="read"
        @reverse="openReverse"
      />
      <LotMovementsTable
        v-if="canSeeMovements"
        v-model:page="movementsPage"
        :movements="movements"
        :unit="lot.item.unit"
        :loading="movementsLoading"
        :movements-link="movementsLink"
      />

      <LotDiscardDialog v-model:open="discardOpen" :lot="lot" :busy="discarding.pending.value" :error="discardError" :pin-error="discardPinError" @confirm="discard" />
      <ReverseReadingDialog
        v-model:open="reverseOpen"
        :use="reversedUse"
        :busy="reversing.pending.value"
        :password-error="reversePasswordError"
        :error="reverseError"
        @confirm="reverse"
      />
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
