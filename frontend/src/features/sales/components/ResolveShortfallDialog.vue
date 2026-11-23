<script setup lang="ts">
import { Info, Wrench } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog } from '@/shared/components'
import { addDecimal, compareDecimal, formatMoney } from '@/shared/utils/decimal'

import { useResolveShortfall } from '../composables/useResolveShortfall'
import type { Resolution, Shortfall } from '../types'
import { afterBalance, distribute, formatPeriod, formatQuantity, joinNames } from '../utils'

const { shortfall } = defineProps<{
  /** The row to resolve; kept while the dialog closes. */
  shortfall: Shortfall | null
}>()

const open = defineModel<boolean>('open', { required: true })

const emit = defineEmits<{
  resolved: [resolution: Resolution]
  /** The shortfall was already resolved elsewhere: the page says why. */
  gone: [notice: string]
}>()

const { resolving, resolve } = useResolveShortfall()
const error = ref<string | null>(null)

const UNITS = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' } as const
// Only the postings that get something (the share stops at the first one not covered, D1)
const shares = computed(() => (shortfall ? distribute(shortfall).filter((share) => compareDecimal(share.writeOff, '0') > 0) : []))
const partial = computed(() => Boolean(shortfall) && compareDecimal(shortfall!.coverable, shortfall!.pending) < 0)
const left = computed(() => (shortfall ? formatQuantity(addDecimal(shortfall.pending, `-${shortfall.coverable}`, 3), shortfall.unit) : ''))
const costText = computed(() => {
  if (!shortfall) return ''
  const average = shortfall.average_cost ? `${formatMoney(shortfall.average_cost)} / ${UNITS[shortfall.unit]}` : '—'
  return `Custo médio de hoje: ${average}. Custo da baixa: ${formatMoney(shortfall.coverable_value)}. O saldo de ${shortfall.name} passa de ${formatQuantity(shortfall.balance, shortfall.unit)} para ${formatQuantity(afterBalance(shortfall), shortfall.unit)}.`
})
const reversalNote = computed(() => {
  const codes = shares.value.map((share) => share.posting.code)
  if (codes.length <= 1) return `Esta baixa passa a fazer parte do lançamento ${codes[0] ?? ''}: se o lançamento for estornado, ela também é desfeita.`
  return `Estas baixas passam a fazer parte dos lançamentos ${joinNames(codes)}: se algum deles for estornado, a baixa dele também é desfeita.`
})

async function confirm(): Promise<void> {
  if (!shortfall || resolving.value) return
  error.value = null
  const result = await resolve(shortfall.item_id)
  if ('resolution' in result) {
    emit('resolved', result.resolution)
    open.value = false
  } else if (result.feedback.close) {
    emit('gone', result.feedback.message)
    open.value = false
  } else {
    error.value = result.feedback.message
  }
}

watch(open, (isOpen) => {
  if (!isOpen) error.value = null
})
</script>

<template>
  <BaseDialog v-model:open="open" title="Resolver divergência" :icon="Wrench" icon-tone="brand" size="md" :dismissible="!resolving">
    <div v-if="shortfall" class="flex flex-col gap-5">
      <BaseAlert v-if="error" tone="danger" live data-part="resolve-error">{{ error }}</BaseAlert>

      <div data-part="item" class="flex flex-col gap-1 rounded-xl bg-surface-subtle px-4 py-3 text-sm">
        <span class="font-semibold text-text">{{ shortfall.name }}</span>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="text-danger-text">Pendente: {{ formatQuantity(shortfall.pending, shortfall.unit) }}</span>
          <span class="text-text-body">Saldo atual: {{ formatQuantity(shortfall.balance, shortfall.unit) }}</span>
        </div>
      </div>

      <div class="flex flex-col gap-2">
        <h3 class="text-sm text-text">O que será baixado</h3>
        <table class="w-full overflow-hidden rounded-xl border border-border text-sm">
          <thead class="text-2xs tracking-wider text-text-muted uppercase">
            <tr>
              <th scope="col" class="px-3 py-2 text-left font-semibold">Lançamento</th>
              <th scope="col" class="px-3 py-2 text-right font-semibold">Período</th>
              <th scope="col" class="px-3 py-2 text-right font-semibold">Baixa</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="share in shares" :key="share.posting.posting_id" data-part="share" class="border-t border-divider">
              <td class="px-3 py-2.5 font-mono text-xs text-text-body">{{ share.posting.code }}</td>
              <td class="px-3 py-2.5 text-right text-text-body">{{ formatPeriod(share.posting.period_start, share.posting.period_end) }}</td>
              <td class="px-3 py-2.5 text-right font-semibold whitespace-nowrap text-text">{{ formatQuantity(share.writeOff, shortfall.unit) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <p data-part="cost" class="text-sm text-text-body">
        {{ costText }}
        <template v-if="partial">
          Cobre {{ formatQuantity(shortfall.coverable, shortfall.unit) }} dos {{ formatQuantity(shortfall.pending, shortfall.unit) }}. Fica pendente:
          {{ left }}.
        </template>
      </p>

      <BaseAlert tone="neutral" :icon="Info" data-part="reversal-note">{{ reversalNote }}</BaseAlert>
    </div>

    <template #footer>
      <BaseButton variant="secondary" :disabled="resolving" @click="open = false">Cancelar</BaseButton>
      <BaseButton :loading="resolving" @click="confirm">Resolver divergência</BaseButton>
    </template>
  </BaseDialog>
</template>
