<script setup lang="ts">
// "Pendências para resolver" (F14n-A2, F15n; Stock-Count 32 §10.3, D3, D4 and D6). Each pending is
// resolved on its card. The decisions stay on the screen until "Validar e baixar"; a recount leaves the
// review. Nothing is written here: "Os lançamentos só são feitos ao validar a contagem."
import { ArrowRight, Check, CircleCheck, RefreshCw, Scale, Undo2 } from '@lucide/vue'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

import { BaseButton, BaseDrawer, BaseField, BaseProgress, BaseTextarea } from '@/shared/components'

import type { LabelResolution, Resolution } from '../composables/useReviewState'
import { MOVEMENTS_ROUTE_NAME, REASON_MAX, REASON_MIN } from '../constants'
import { reviewReasonSchema, type DiscardCause } from '../schemas/review-actions.schema'
import type { Pending, ResultItem, UnreadLabel } from '../types'
import { formatSigned, pendingReason, pendingTitle, quantityText } from '../utils'
import PendingSurplusCard from './PendingSurplusCard.vue'
import PendingUnreadLabelCard from './PendingUnreadLabelCard.vue'
import PendingUsedLabelCard from './PendingUsedLabelCard.vue'

const { pendings, unreadLabels = [], discardedLabels = [], resultOf, resolutionOf, labelResolutionOf, recountMarked = () => false, recountCount = 0 } = defineProps<{
  pendings: Pending[]
  /** Labels not found, still in stock: each one is classified on its card (Q4C). */
  unreadLabels?: UnreadLabel[]
  /** The labels the admin discarded: listed after the others, with their decision (Stock-Count 16, Revisão 12). */
  discardedLabels?: UnreadLabel[]
  /** The row of the result of a pending item: the stock and the physical. */
  resultOf: (itemId: string) => ResultItem | undefined
  resolutionOf: (pending: Pending) => Resolution | null
  labelResolutionOf: (portionId: string) => LabelResolution | null
  /** The item is marked for the recount asked together at the end (pending item 16): its pendings count as resolved. */
  recountMarked?: (itemId: string) => boolean
  /** How many items are marked: the foot asks their recount once, as the foot of the screen does. */
  recountCount?: number
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{
  recount: [pending: Pending]
  recountItem: [itemId: string]
  requestRecount: []
  unmarkRecount: [itemId: string]
  entry: [pending: Pending, reason: string]
  entryAll: [pendings: Pending[], reason: string]
  kept: [pending: Pending]
  pot: [pending: Pending]
  reverse: [pending: Pending]
  justify: [pending: Pending]
  undo: [pending: Pending]
  discard: [label: UnreadLabel, cause: DiscardCause, reason: string]
  unread: [label: UnreadLabel]
  undoLabel: [portionId: string]
}>()

const router = useRouter()
const labelRows = computed(() => [...unreadLabels, ...discardedLabels])
const total = computed(() => pendings.length + labelRows.value.length)
const resolved = computed(
  () =>
    pendings.filter((pending) => resolutionOf(pending) !== null || recountMarked(pending.item.id)).length +
    labelRows.value.filter((label) => labelResolutionOf(label.label.portion_id) !== null || recountMarked(label.item.id)).length,
)
const description = computed(() =>
  total.value > 0 && resolved.value === total.value ? 'Tudo resolvido. Falta só validar a contagem.' : 'Sem resolver todas, a contagem não pode ser validada.',
)

// The options of a card show only after "Resolver"; "Recontagem" stays beside it while it is possible (pending item 5)
const expanded = ref(new Set<string>())
const isExpanded = (key: string) => expanded.value.has(key)
function expand(key: string): void {
  expanded.value = new Set(expanded.value).add(key)
}
function collapse(key: string): void {
  const next = new Set(expanded.value)
  next.delete(key)
  expanded.value = next
}
const labelKeyOf = (label: UnreadLabel) => `unread-${label.label.portion_id}`
const canRecount = (itemId: string) => resultOf(itemId) !== undefined

// One reason for every surplus still open and not marked for the recount; each card keeps its own "Desfazer"
const openSurpluses = computed(() =>
  pendings.filter((pending) => pending.kind === 'surplus_above_tolerance' && resolutionOf(pending) === null && !recountMarked(pending.item.id)),
)
const writingAll = ref(false)
const allReason = ref('')
const allError = ref<string | null>(null)
function closeAll(): void {
  writingAll.value = false
  allReason.value = ''
  allError.value = null
}
function confirmAll(): void {
  const parsed = reviewReasonSchema.safeParse(allReason.value)
  if (!parsed.success) {
    allError.value = parsed.error.issues[0]!.message
    return
  }
  emit('entryAll', openSurpluses.value, parsed.data)
  closeAll()
}

const keyOf = (pending: Pending) => `${pending.kind}-${pending.label?.portion_id ?? pending.item.id}`
const unitOf = (pending: Pending) => resultOf(pending.item.id)?.item.unit ?? null
const movementsHref = (name: string) =>
  router.hasRoute(MOVEMENTS_ROUTE_NAME) ? router.resolve({ name: MOVEMENTS_ROUTE_NAME, query: { busca: name } }).href : null
const surplusOf = (pending: Pending) => {
  const resolution = resolutionOf(pending)
  return resolution?.kind === 'surplus' ? resolution.resolution : null
}
const potAccepted = (pending: Pending) => resolutionOf(pending)?.kind === 'pot'
const labelOf = (pending: Pending) => {
  const resolution = resolutionOf(pending)
  return resolution?.kind === 'label' ? resolution.resolution : null
}
</script>

<template>
  <BaseDrawer v-model:open="open" title="Pendências para resolver" :description="description" side="right" width="lg" variant="panel">
    <div class="flex flex-col gap-4">
      <div class="flex items-center gap-3">
        <span data-part="pendings-resolved" class="text-xs font-semibold whitespace-nowrap text-text">{{ resolved }} de {{ total }} resolvidas</span>
        <BaseProgress :value="resolved" :max="Math.max(total, 1)" tone="success" size="sm" :label="`${resolved} de ${total} pendências resolvidas`" class="flex-1" />
      </div>
      <div v-if="openSurpluses.length > 1" data-part="surplus-all" class="flex flex-col gap-3 rounded-xl border border-border bg-surface-muted/40 p-4">
        <BaseButton v-if="!writingAll" variant="secondary" :leading-icon="Check" @click="writingAll = true">Dar entrada em todas as sobras ({{ openSurpluses.length }})</BaseButton>
        <template v-else>
          <BaseField label="Motivo da entrada das sobras" :hint="`O mesmo motivo vale para as ${openSurpluses.length} sobras. Mínimo de ${REASON_MIN} caracteres.`" :error="allError ?? undefined">
            <BaseTextarea v-model="allReason" :maxlength="REASON_MAX" :invalid="!!allError" @update:model-value="allError = null" />
          </BaseField>
          <div class="grid grid-cols-2 gap-2">
            <BaseButton :leading-icon="Check" @click="confirmAll">Confirmar</BaseButton>
            <BaseButton variant="secondary" @click="closeAll">Cancelar</BaseButton>
          </div>
        </template>
      </div>
      <ul class="flex flex-col gap-3">
        <li
          v-for="pending in pendings"
          :key="keyOf(pending)"
          data-part="pending"
          :data-kind="pending.kind"
          :class="['flex flex-col gap-3 rounded-xl border p-4', resolutionOf(pending) || recountMarked(pending.item.id) ? 'border-success-border bg-success-soft/40' : 'border-border']"
        >
          <div>
            <h3 class="font-semibold text-text">{{ pendingTitle(pending) }}</h3>
            <p data-part="pending-reason" class="text-xs text-text-muted">
              {{ [pending.kind === 'used_label_found' ? null : resultOf(pending.item.id)?.item.category, pendingReason(pending, unitOf(pending))].filter(Boolean).join(' · ') }}
            </p>
          </div>
          <dl v-if="pending.kind !== 'used_label_found' && resultOf(pending.item.id)" class="grid grid-cols-3 gap-3">
            <div>
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ pending.kind === 'recount' ? 'Estoque ao contar' : 'Estoque atual' }}</dt>
              <dd class="font-semibold text-text">{{ quantityText(resultOf(pending.item.id)!.expected, unitOf(pending)) }}</dd>
            </div>
            <div>
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Contado</dt>
              <dd class="font-semibold text-text">{{ quantityText(resultOf(pending.item.id)!.physical, unitOf(pending)) }}</dd>
            </div>
            <div v-if="pending.kind === 'surplus_above_tolerance' && pending.quantity">
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Diferença</dt>
              <dd class="font-semibold text-text">{{ formatSigned(pending.quantity, 'quantity', unitOf(pending) ?? undefined) }}</dd>
            </div>
          </dl>
          <dl v-else-if="pending.label" class="grid grid-cols-2 gap-3">
            <div>
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Lote</dt>
              <dd class="font-mono font-semibold text-text">{{ pending.label.lot_code }}</dd>
            </div>
            <div v-if="pending.quantity">
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Quantidade</dt>
              <dd class="font-semibold text-text">{{ quantityText(pending.quantity, unitOf(pending)) }}</dd>
            </div>
          </dl>
          <a
            v-if="pending.kind !== 'used_label_found' && movementsHref(pending.item.name)"
            data-part="movements-link"
            :href="movementsHref(pending.item.name)!"
            target="_blank"
            rel="noopener"
            class="inline-flex w-fit items-center gap-1 text-xs font-semibold text-info hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
          >
            Ver movimentações deste insumo <ArrowRight class="size-3.5" aria-hidden="true" />
          </a>

          <div v-if="recountMarked(pending.item.id)" data-part="recount-marked" class="flex items-center justify-between gap-3">
            <span class="inline-flex items-center gap-1.5 text-sm font-semibold text-success-text"><RefreshCw class="size-4" aria-hidden="true" />Marcado para recontagem</span>
            <BaseButton variant="ghost" size="sm" :leading-icon="Undo2" @click="emit('unmarkRecount', pending.item.id)">Desfazer</BaseButton>
          </div>
          <template v-else-if="pending.kind === 'pot_irregular'">
            <div v-if="potAccepted(pending)" class="flex items-center justify-between gap-3">
              <span data-part="resolution" class="inline-flex items-center gap-1.5 text-sm font-semibold text-success-text">
                <CircleCheck class="size-4" aria-hidden="true" />Peso aceito
              </span>
              <BaseButton variant="ghost" size="sm" :leading-icon="Undo2" @click="emit('undo', pending)">Desfazer</BaseButton>
            </div>
            <div v-else class="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <BaseButton :leading-icon="Scale" @click="emit('pot', pending)">Aceitar o peso</BaseButton>
              <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="emit('recount', pending)">Recontagem</BaseButton>
            </div>
          </template>
          <template v-else-if="pending.kind === 'recount'">
            <BaseButton :leading-icon="RefreshCw" @click="emit('recount', pending)">Recontagem</BaseButton>
          </template>
          <template v-else>
            <div v-if="resolutionOf(pending) === null && !isExpanded(keyOf(pending))" data-part="pending-actions" class="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <BaseButton data-part="resolve" :leading-icon="Check" @click="expand(keyOf(pending))">Resolver</BaseButton>
              <BaseButton v-if="canRecount(pending.item.id)" data-part="recount" variant="secondary" :leading-icon="RefreshCw" @click="emit('recount', pending)">Recontagem</BaseButton>
            </div>
            <PendingSurplusCard
              v-else-if="pending.kind === 'surplus_above_tolerance'"
              :resolution="surplusOf(pending)"
              @entry="(reason) => emit('entry', pending, reason)"
              @kept="emit('kept', pending)"
              @undo="emit('undo', pending)"
              @cancel="collapse(keyOf(pending))"
            />
            <PendingUsedLabelCard
              v-else-if="pending.kind === 'used_label_found'"
              :resolution="labelOf(pending)"
              :reversible="pending.exit === 'reading'"
              @reverse="emit('reverse', pending)"
              @justify="emit('justify', pending)"
              @undo="emit('undo', pending)"
              @cancel="collapse(keyOf(pending))"
            />
          </template>
        </li>
        <li
          v-for="label in labelRows"
          :key="`unread-${label.label.portion_id}`"
          data-part="unread-label"
          :data-suggested="label.suggested"
          :class="['flex flex-col gap-3 rounded-xl border p-4', labelResolutionOf(label.label.portion_id) || recountMarked(label.item.id) ? 'border-success-border bg-success-soft/40' : 'border-border']"
        >
          <div>
            <h3 class="font-semibold text-text">{{ label.portioning === 'whole' ? `Pote de ${label.item.name}` : `${label.label.label} de ${label.item.name}` }}</h3>
            <p class="text-xs text-text-muted">Não encontrada na contagem{{ label.lot_expired ? ' · vencida' : '' }}</p>
          </div>
          <dl class="grid grid-cols-2 gap-3">
            <div>
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Lote</dt>
              <dd class="font-mono font-semibold text-text">{{ label.label.lot_code }}</dd>
            </div>
            <div>
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Situação</dt>
              <dd class="font-semibold text-text">{{ label.lot_expired ? 'Vencida' : 'No prazo' }}</dd>
            </div>
          </dl>
          <div v-if="recountMarked(label.item.id)" data-part="recount-marked" class="flex items-center justify-between gap-3">
            <span class="inline-flex items-center gap-1.5 text-sm font-semibold text-success-text"><RefreshCw class="size-4" aria-hidden="true" />Marcado para recontagem</span>
            <BaseButton variant="ghost" size="sm" :leading-icon="Undo2" @click="emit('unmarkRecount', label.item.id)">Desfazer</BaseButton>
          </div>
          <div
            v-else-if="labelResolutionOf(label.label.portion_id) === null && !isExpanded(labelKeyOf(label))"
            data-part="pending-actions"
            class="grid grid-cols-1 gap-2 sm:grid-cols-2"
          >
            <BaseButton data-part="resolve" :leading-icon="Check" @click="expand(labelKeyOf(label))">Resolver</BaseButton>
            <BaseButton v-if="canRecount(label.item.id)" data-part="recount" variant="secondary" :leading-icon="RefreshCw" @click="emit('recountItem', label.item.id)">
              Recontagem
            </BaseButton>
          </div>
          <PendingUnreadLabelCard
            v-else
            :resolution="labelResolutionOf(label.label.portion_id)"
            :label="label"
            @discard="(cause, reason) => emit('discard', label, cause, reason)"
            @unread="emit('unread', label)"
            @undo="emit('undoLabel', label.label.portion_id)"
            @cancel="collapse(labelKeyOf(label))"
          />
        </li>
      </ul>
    </div>
    <template #footer>
      <div class="flex w-full flex-wrap items-center justify-between gap-3">
        <p class="text-xs text-text-muted">Os lançamentos só são feitos ao validar a contagem.</p>
        <div class="ml-auto flex shrink-0 gap-2">
          <BaseButton v-if="recountCount > 0" data-part="request-recount" :leading-icon="RefreshCw" @click="emit('requestRecount')">Pedir recontagem ({{ recountCount }})</BaseButton>
          <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
        </div>
      </div>
    </template>
  </BaseDrawer>
</template>
