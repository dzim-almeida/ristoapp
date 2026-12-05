<script setup lang="ts">
// "Pendências para resolver" (F14, F15; Stock-Count 19 §9.6): what stops the validation. The
// resolutions stay on the screen until "Validar e baixar" (D3); a recount leaves the review.
import { ArrowRight, Check, CircleCheck, RefreshCw, Undo2 } from '@lucide/vue'
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { BaseButton, BaseDrawer, BaseProgress } from '@/shared/components'

import { MOVEMENTS_ROUTE_NAME } from '../constants'
import type { Resolution } from '../composables/useReviewState'
import type { Pending, ResultItem } from '../types'
import { formatSigned, pendingReason, pendingTitle, quantityText } from '../utils'

const { pendings, resultOf, resolutionOf } = defineProps<{
  pendings: Pending[]
  /** The row of the result of a pending item: the expected and the physical. */
  resultOf: (itemId: string) => ResultItem | undefined
  resolutionOf: (pending: Pending) => Resolution | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ recount: [pending: Pending]; resolve: [pending: Pending, choice?: 'return' | 'justify']; undo: [pending: Pending] }>()

const router = useRouter()
const resolved = computed(() => pendings.filter((pending) => resolutionOf(pending) !== null).length)
const description = computed(() =>
  pendings.length > 0 && resolved.value === pendings.length
    ? 'Tudo resolvido. Falta só o atestado de compras.'
    : 'Sem resolver todas, a contagem não pode ser validada.',
)

const keyOf = (pending: Pending) => `${pending.kind}-${pending.label?.portion_id ?? pending.item.id}`
const unitOf = (pending: Pending) => resultOf(pending.item.id)?.item.unit ?? null
function resolutionText(resolution: Resolution): string {
  if (resolution.kind === 'surplus') return 'Sobra aceita sem explicação'
  return resolution.action === 'return' ? 'Devolvida pela contagem' : 'Justificada'
}

/** Movements in a new tab: the resolutions of this screen stay (D2). */
const movementsHref = (name: string) =>
  router.hasRoute(MOVEMENTS_ROUTE_NAME) ? router.resolve({ name: MOVEMENTS_ROUTE_NAME, query: { busca: name } }).href : null
</script>

<template>
  <BaseDrawer v-model:open="open" title="Pendências para resolver" :description="description" side="right" width="lg" variant="panel">
    <div class="flex flex-col gap-4">
      <div class="flex items-center gap-3">
        <span data-part="pendings-resolved" class="text-xs font-semibold whitespace-nowrap text-text">{{ resolved }} de {{ pendings.length }} resolvidas</span>
        <BaseProgress :value="resolved" :max="Math.max(pendings.length, 1)" tone="success" size="sm" :label="`${resolved} de ${pendings.length} pendências resolvidas`" class="flex-1" />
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
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">{{ pending.kind === 'recount' ? 'Esperado no marco' : 'Esperado' }}</dt>
              <dd class="font-semibold text-text">{{ quantityText(resultOf(pending.item.id)!.expected, unitOf(pending)) }}</dd>
            </div>
            <div>
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Contado</dt>
              <dd class="font-semibold text-text">{{ quantityText(resultOf(pending.item.id)!.physical, unitOf(pending)) }}</dd>
            </div>
            <div v-if="pending.kind === 'surplus_above_tolerance' && pending.quantity">
              <dt class="text-2xs font-semibold tracking-wide text-text-muted uppercase">Sobra</dt>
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

          <div v-if="resolutionOf(pending)" class="flex items-center justify-between gap-3">
            <span data-part="resolution" class="inline-flex items-center gap-1.5 text-sm font-semibold text-success-text">
              <CircleCheck class="size-4" aria-hidden="true" />{{ resolutionText(resolutionOf(pending)!) }}
            </span>
            <BaseButton variant="ghost" size="sm" @click="emit('undo', pending)">Desfazer</BaseButton>
          </div>
          <BaseButton v-else-if="pending.kind === 'recount'" :leading-icon="RefreshCw" @click="emit('recount', pending)">Pedir recontagem</BaseButton>
          <div v-else-if="pending.kind === 'surplus_above_tolerance'" class="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <BaseButton :leading-icon="Check" @click="emit('resolve', pending)">Resolver</BaseButton>
            <BaseButton variant="secondary" @click="emit('recount', pending)">Pedir recontagem</BaseButton>
          </div>
          <div v-else class="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <BaseButton :leading-icon="Undo2" @click="emit('resolve', pending, 'return')">Devolver</BaseButton>
            <BaseButton variant="secondary" @click="emit('resolve', pending, 'justify')">Justificar</BaseButton>
          </div>
        </li>
      </ul>
    </div>
    <template #footer>
      <div class="flex w-full items-center justify-between gap-3">
        <p class="text-xs text-text-muted">As pendências resolvidas ficam na trilha.</p>
        <BaseButton variant="secondary" @click="open = false">Fechar</BaseButton>
      </div>
    </template>
  </BaseDrawer>
</template>
