<script setup lang="ts">
// "Pendências para resolver" (F14n-A2, F15n; Stock-Count 32 §10.3, D3, D4 and D6). Each pending is
// resolved on its card. The decisions stay on the screen until "Validar e baixar"; a recount leaves the
// review. Nothing is written here: "Os lançamentos só são feitos ao validar a contagem."
import { ArrowRight, CircleCheck, RefreshCw, Scale, Undo2 } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { BaseButton, BaseDrawer, BaseProgress } from '@/shared/components'

import type { LabelResolution, Resolution } from '../composables/useReviewState'
import { MOVEMENTS_ROUTE_NAME } from '../constants'
import type { DiscardCause } from '../schemas/review-actions.schema'
import type { Pending, ResultItem, UnreadLabel } from '../types'
import { formatSigned, pendingReason, pendingTitle, quantityText } from '../utils'
import PendingSurplusCard from './PendingSurplusCard.vue'
import PendingUnreadLabelCard from './PendingUnreadLabelCard.vue'
import PendingUsedLabelCard from './PendingUsedLabelCard.vue'

const { pendings, unreadLabels = [], discardedLabels = [], resultOf, resolutionOf, labelResolutionOf } = defineProps<{
  pendings: Pending[]
  /** Labels not found, still in stock: each one is classified on its card (Q4C). */
  unreadLabels?: UnreadLabel[]
  /** The labels the admin discarded: listed after the others, with their decision (Stock-Count 16, Revisão 12). */
  discardedLabels?: UnreadLabel[]
  /** The row of the result of a pending item: the stock and the physical. */
  resultOf: (itemId: string) => ResultItem | undefined
  resolutionOf: (pending: Pending) => Resolution | null
  labelResolutionOf: (portionId: string) => LabelResolution | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{
  recount: [pending: Pending]
  entry: [pending: Pending, reason: string]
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
    pendings.filter((pending) => resolutionOf(pending) !== null).length +
    labelRows.value.filter((label) => labelResolutionOf(label.label.portion_id) !== null).length,
)
const description = computed(() =>
  total.value > 0 && resolved.value === total.value ? 'Tudo resolvido. Falta só validar a contagem.' : 'Sem resolver todas, a contagem não pode ser validada.',
)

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
      <ul class="flex flex-col gap-3">
        <li
          v-for="pending in pendings"
          :key="keyOf(pending)"
          data-part="pending"
          :data-kind="pending.kind"
          :class="['flex flex-col gap-3 rounded-xl border p-4', resolutionOf(pending) ? 'border-success-border bg-success-soft/40' : 'border-border']"
        >
          <div>
            <h3 class="font-semibold text-text">{{ pendingTitle(pending) }}</h3>
            <p data-part="pending-reason" class="text-xs text-text-muted">
              {{ [pending.kind === 'used_label_found' ? null : resultOf(pending.item.id)?.item.category, pendingReason(pending, unitOf(pending))].filter(Boolean).join(' · ') }}
            </p>
          </div>
          <dl v-if="pending.kind !== 'used_label_found' && resultOf(pending.item.id)" class="grid grid-cols-3 gap-3">
            <div>
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ pending.kind === 'recount' ? 'Estoque atual no marco' : 'Estoque atual' }}</dt>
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

          <template v-if="pending.kind === 'pot_irregular'">
            <div v-if="potAccepted(pending)" class="flex items-center justify-between gap-3">
              <span data-part="resolution" class="inline-flex items-center gap-1.5 text-sm font-semibold text-success-text">
                <CircleCheck class="size-4" aria-hidden="true" />Peso aceito
              </span>
              <BaseButton variant="ghost" size="sm" :leading-icon="Undo2" @click="emit('undo', pending)">Desfazer</BaseButton>
            </div>
            <div v-else class="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <BaseButton :leading-icon="Scale" @click="emit('pot', pending)">Aceitar o peso</BaseButton>
              <BaseButton variant="secondary" :leading-icon="RefreshCw" @click="emit('recount', pending)">Pedir recontagem</BaseButton>
            </div>
          </template>
          <template v-else-if="pending.kind === 'recount'">
            <BaseButton :leading-icon="RefreshCw" @click="emit('recount', pending)">Pedir recontagem</BaseButton>
          </template>
          <PendingSurplusCard
            v-else-if="pending.kind === 'surplus_above_tolerance'"
            :resolution="surplusOf(pending)"
            @entry="(reason) => emit('entry', pending, reason)"
            @kept="emit('kept', pending)"
            @undo="emit('undo', pending)"
          />
          <PendingUsedLabelCard
            v-else-if="pending.kind === 'used_label_found'"
            :resolution="labelOf(pending)"
            :reversible="pending.exit === 'reading'"
            @reverse="emit('reverse', pending)"
            @justify="emit('justify', pending)"
            @undo="emit('undo', pending)"
          />
        </li>
        <li
          v-for="label in labelRows"
          :key="`unread-${label.label.portion_id}`"
          data-part="unread-label"
          :data-suggested="label.suggested"
          :class="['flex flex-col gap-3 rounded-xl border p-4', labelResolutionOf(label.label.portion_id) ? 'border-success-border bg-success-soft/40' : 'border-border']"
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
          <PendingUnreadLabelCard
            :resolution="labelResolutionOf(label.label.portion_id)"
            :label="label"
            @discard="(cause, reason) => emit('discard', label, cause, reason)"
            @unread="emit('unread', label)"
            @undo="emit('undoLabel', label.label.portion_id)"
          />
        </li>
      </ul>
    </div>
    <template #footer>
      <div class="flex w-full items-center justify-between gap-3">
        <p class="text-xs text-text-muted">Os lançamentos só são feitos ao validar a contagem.</p>
        <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
      </div>
    </template>
  </BaseDrawer>
</template>
