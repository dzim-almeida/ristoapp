<script setup lang="ts">
import { Layers, Printer, Snowflake, TriangleAlert } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'

import {
  BaseAlert,
  BaseBadge,
  BaseButton,
  BaseCard,
  BaseDialog,
  BaseField,
  BaseLink,
  BaseSectionHeader,
  BaseTextarea,
} from '@/shared/components'
import { addDecimal, compareDecimal } from '@/shared/utils/decimal'

import { useDiscardItemLot, useItemLots } from '../composables/useItemLots'
import { LOT_ROUTE_NAME, LOTS_ROUTE_NAME } from '../constants'
import {
  LOT_DISCARD_JUSTIFICATION_MAX,
  LOT_DISCARD_JUSTIFICATION_MIN,
  lotDiscardJustificationSchema,
} from '../schemas/lot-discard-form.schema'
import type { Item, ItemLot } from '../types'
import { formatDateTime, formatQuantity } from '../utils'
import LotSituationBadge from './LotSituationBadge.vue'

const { item } = defineProps<{ item: Item }>()

const lotsQuery = useItemLots(computed(() => item.id), computed(() => true))
const discarding = useDiscardItemLot()

const showDepleted = ref(false)
const lots = computed(() => lotsQuery.data.value ?? [])
const depleted = computed(() => lots.value.filter((lot) => lot.status === 'depleted'))
// Depleted lots stay behind "Mostrar esgotados" (D2)
const shown = computed(() => (showDepleted.value ? lots.value : lots.value.filter((lot) => lot.status !== 'depleted')))
const unlotted = computed(() => item.unlotted_quantity ?? '0')
const hasUnlotted = computed(() => compareDecimal(unlotted.value, '0') > 0)
const inLots = computed(() => lots.value.reduce((sum, lot) => addDecimal(sum, lot.balance, 3), '0'))

const show = (value: string) => formatQuantity(value, item.unit)
const hasBalance = (lot: ItemLot) => compareDecimal(lot.balance, '0') > 0

// --- discard of an expired lot (decision 69), with the justification (decision 163) ---------------
const target = ref<ItemLot | null>(null)
const justification = ref('')
const discardError = ref<string | null>(null)
const notice = ref<string | null>(null)
const justificationValid = computed(() => lotDiscardJustificationSchema.safeParse(justification.value).success)
const confirmOpen = computed({
  get: () => target.value !== null,
  set: (value) => {
    if (!value && !discarding.pending.value) target.value = null
  },
})

// The justification is for one discard: closing the dialog clears it
watch(target, (lot) => {
  if (!lot) justification.value = ''
})

function requestDiscard(lot: ItemLot): void {
  discardError.value = null
  justification.value = ''
  target.value = lot
}

function editJustification(value: string | undefined): void {
  justification.value = value ?? ''
  discarding.justificationError.value = null
}

async function confirmDiscard(): Promise<void> {
  const lot = target.value
  const parsed = lotDiscardJustificationSchema.safeParse(justification.value)
  if (!lot || !parsed.success) return
  const error = await discarding.discard(lot.id, parsed.data)
  // A 422 on the justification is already under its field
  if (error) {
    if (!discarding.justificationError.value) discardError.value = error
    return
  }
  notice.value = `Lote ${lot.code} descartado. A perda foi lançada com o motivo "Validade vencida".`
  target.value = null
}
</script>

<template>
  <!-- Preview "Detalhe do Insumo - Lotes": only on a semi-prepared item -->
  <BaseCard as="section" data-part="item-lots" aria-labelledby="item-lots-title">
    <div class="flex flex-col gap-4">
      <BaseSectionHeader id="item-lots-title" title="Lotes" description="Saldo de cada produção. A leitura da etiqueta tira do lote a porção lida." :icon="Layers">
        <template #aside>
          <BaseLink data-part="lots-link" :to="{ name: LOTS_ROUTE_NAME, query: { busca: item.name } }" size="sm">Ver em Lotes e Validade</BaseLink>
        </template>
      </BaseSectionHeader>

      <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>

      <div class="overflow-x-auto rounded-xl border border-border">
        <table class="w-full border-collapse text-sm">
          <caption class="sr-only">Lotes do insumo</caption>
          <thead>
            <tr class="bg-surface-muted text-2xs font-semibold tracking-wider whitespace-nowrap text-text-muted uppercase">
              <th scope="col" class="px-4 py-3 text-left">Lote / Fabricação</th>
              <th scope="col" class="px-4 py-3 text-left">Validade / Conservação</th>
              <th scope="col" class="px-4 py-3 text-right">Saldo</th>
              <th scope="col" class="px-4 py-3 text-left">Situação</th>
              <th scope="col" class="px-4 py-3 text-right"><span class="sr-only">Ações</span></th>
            </tr>
          </thead>
          <tbody>
            <!-- Balance from before the lots, first (decision 49) -->
            <tr v-if="hasUnlotted" data-part="unlotted-row" class="border-t border-divider">
              <td class="px-4 py-3">
                <p class="font-semibold text-text">Sem lote</p>
                <p class="text-xs text-text-muted">saldo sem etiqueta do sistema</p>
              </td>
              <td class="px-4 py-3 text-text-muted">Validade desconhecida</td>
              <td class="px-4 py-3 text-right whitespace-nowrap text-text tabular-nums">{{ show(unlotted) }}</td>
              <td class="px-4 py-3"><BaseBadge shape="pill">Regularizar</BaseBadge></td>
              <td class="px-4 py-3" />
            </tr>
            <tr
              v-for="lot in shown"
              :key="lot.id"
              data-part="lot-row"
              :class="['border-t border-divider', lot.status === 'expired' && 'bg-danger-soft/40', lot.status === 'depleted' && 'text-text-muted']"
            >
              <td class="px-4 py-3">
                <RouterLink
                  :to="{ name: LOT_ROUTE_NAME, params: { lotId: lot.id } }"
                  class="font-mono text-xs font-bold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
                >
                  {{ lot.code }}
                </RouterLink>
                <p class="text-xs text-text-muted">{{ formatDateTime(lot.produced_at) }}</p>
              </td>
              <td class="px-4 py-3">
                <p :class="['whitespace-nowrap', lot.status === 'expired' ? 'font-semibold text-danger' : 'text-text']">{{ formatDateTime(lot.expires_at) }}</p>
                <p class="flex items-center gap-1 text-xs text-text-muted">
                  <Snowflake class="size-3" aria-hidden="true" />{{ lot.conservation_mode.name }} · {{ lot.conservation_mode.temperature_range }}
                </p>
              </td>
              <td class="px-4 py-3 text-right whitespace-nowrap text-text tabular-nums">{{ show(lot.balance) }}</td>
              <td class="px-4 py-3"><LotSituationBadge :status="lot.status" /></td>
              <td class="px-4 py-3 text-right">
                <!-- The labels are printed in the lot page (D1) -->
                <RouterLink
                  v-if="hasBalance(lot) && lot.status !== 'expired' && lot.status !== 'depleted'"
                  v-slot="{ navigate }"
                  :to="{ name: LOT_ROUTE_NAME, params: { lotId: lot.id }, query: { imprimir: 'todas' } }"
                  custom
                >
                  <BaseButton variant="secondary" size="sm" :leading-icon="Printer" @click="navigate">Imprimir</BaseButton>
                </RouterLink>
                <BaseButton
                  v-else-if="lot.status === 'expired' && hasBalance(lot)"
                  variant="secondary"
                  size="sm"
                  class="whitespace-nowrap border-danger-border! text-danger-text! hover:bg-danger-soft!"
                  @click="requestDiscard(lot)"
                >
                  Descartar lote
                </BaseButton>
              </td>
            </tr>
            <tr v-if="!hasUnlotted && shown.length === 0" class="border-t border-divider">
              <td colspan="5" class="px-4 py-6 text-center text-sm text-text-muted">
                {{ lotsQuery.isPending.value ? 'Carregando os lotes…' : 'Nenhum lote com saldo.' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-3 text-xs">
        <p data-part="lots-total" class="text-text-body">
          Saldo do insumo <strong class="text-text">{{ show(item.stock) }}</strong> = {{ show(unlotted) }} sem lote + {{ show(inLots) }} em lotes
        </p>
        <BaseButton v-if="depleted.length > 0" variant="ghost" size="sm" :aria-pressed="showDepleted" @click="showDepleted = !showDepleted">
          {{ showDepleted ? 'Ocultar esgotados' : `Mostrar esgotados (${depleted.length})` }}
        </BaseButton>
      </div>
    </div>

    <BaseDialog
      v-model:open="confirmOpen"
      :title="target ? `Descartar o lote ${target.code}?` : ''"
      :icon="TriangleAlert"
      icon-tone="amber"
      size="md"
      :dismissible="!discarding.pending.value"
    >
      <div v-if="target" class="flex flex-col gap-5">
        <p class="text-sm text-text-body">Lançar perda de {{ show(target.balance) }} com o motivo "Validade vencida"?</p>
        <BaseAlert v-if="discardError" tone="danger" live>{{ discardError }}</BaseAlert>
        <BaseField
          label="Justificativa"
          :hint="`Explique por que o lote está sendo descartado. De ${LOT_DISCARD_JUSTIFICATION_MIN} a ${LOT_DISCARD_JUSTIFICATION_MAX} caracteres.`"
          :error="discarding.justificationError.value ?? undefined"
          required
        >
          <BaseTextarea
            :model-value="justification"
            name="justification"
            :rows="3"
            counter
            :maxlength="LOT_DISCARD_JUSTIFICATION_MAX"
            @update:model-value="editJustification"
          />
        </BaseField>
      </div>
      <template #footer>
        <BaseButton variant="secondary" :disabled="discarding.pending.value" @click="confirmOpen = false">Cancelar</BaseButton>
        <BaseButton :loading="discarding.pending.value" :disabled="!justificationValid || discarding.pending.value" @click="confirmDiscard">
          Descartar lote
        </BaseButton>
      </template>
    </BaseDialog>
  </BaseCard>
</template>
