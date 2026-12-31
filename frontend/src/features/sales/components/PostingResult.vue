<script setup lang="ts">
import { CircleCheck, ExternalLink } from '@lucide/vue'
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { BaseAlert, BaseButton, BaseIconTile } from '@/shared/components'
import { formatMoney } from '@/shared/utils/decimal'

import { useConfirmOverlap } from '../composables/useConfirmOverlap'
import { useConfirmValue } from '../composables/useConfirmValue'
import { POSTING_ROUTE_NAME, STOCK_ITEM_ROUTE_NAME } from '../constants'
import type { LaunchResult, Overlap } from '../types'
import { barPeriod, joinNames, overlapDays } from '../utils'
import SkippedRowsDialog from './SkippedRowsDialog.vue'
import WholeText from './WholeText.vue'

// What the page shows after "Lançar vendas" (Sales 38): what was posted, with the saved figures, and
// what is left to solve. The figures come from the `201`; the pending points from the last review
const SHOWN_OVERLAPS = 3

const { result } = defineProps<{ result: LaunchResult }>()
const emit = defineEmits<{ again: [] }>()

const router = useRouter()
const posting = computed(() => result.posting)

const title = computed(() => `Vendas de ${barPeriod({ start: posting.value.period_start, end: posting.value.period_end })} lançadas`)
const summary = computed(() => {
  const { code, coverage, consumption_value: consumption } = posting.value
  const expected = `${formatMoney(consumption)} de consumo esperado. O estoque não mudou.`
  if (coverage.revenue.percent === null) return `Lançamento ${code}, sem faturamento, com ${expected}`
  return `Lançamento ${code}: ${formatMoney(coverage.revenue.total)} de faturamento e ${expected}`
})

// --- what is left to solve ------------------------------------------------------------------------------
const valueSolved = ref(false)
const declared = ref<ReadonlySet<string>>(new Set())

interface Point {
  key: string
  title: string
  text: string
  action?: 'value' | 'overlap' | 'item' | 'lines'
  overlap?: Overlap
  itemId?: string
}

function overlapPoint(overlap: Overlap): Point {
  const days = overlapDays({ start: posting.value.period_start, end: posting.value.period_end }, overlap)
  const verb = days.includes(' ') ? 'também estão' : 'também está'
  return {
    key: `overlap-${overlap.posting_id}`,
    // "de 21/12 a 30/12" opens the sentence
    title: `${days.charAt(0).toUpperCase()}${days.slice(1)} ${verb} no lançamento ${overlap.code}`,
    text: 'Se for a mesma venda, cancele um dos dois.',
    action: 'overlap',
    overlap,
  }
}

const openOverlaps = computed(() => result.overlaps.filter((overlap) => !declared.value.has(overlap.posting_id)))
const moreOverlaps = computed(() => Math.max(openOverlaps.value.length - SHOWN_OVERLAPS, 0) + result.hiddenOverlaps)

const points = computed<Point[]>(() => {
  const list: Point[] = []
  if (result.missingValue > 0 && !valueSolved.value) {
    const one = result.missingValue === 1
    list.push({
      key: 'value',
      title: `O faturamento está sem ${result.missingValue} ${one ? 'produto' : 'produtos'}`,
      text: one ? 'Confirme se ele é vendido sem valor.' : 'Confirme se eles são vendidos sem valor.',
      action: 'value',
    })
  }
  list.push(...openOverlaps.value.slice(0, SHOWN_OVERLAPS).map(overlapPoint))
  if (moreOverlaps.value > 0) list.push({ key: 'more', title: '', text: `e mais ${moreOverlaps.value}. Veja no lançamento.` })
  const costless = result.costless
  if (costless.length > 0) {
    const one = costless.length === 1
    list.push({
      key: 'cost',
      title: one ? '1 insumo está sem custo' : `${costless.length} insumos estão sem custo`,
      text: `${joinNames(costless.map((item) => item.name))}. O consumo ${one ? 'dele' : 'deles'} entrou como zero.`,
      ...(one && router.hasRoute(STOCK_ITEM_ROUTE_NAME) ? { action: 'item' as const, itemId: costless[0]!.id } : {}),
    })
  }
  if (result.skipped.length > 0) {
    list.push({
      key: 'lines',
      title: result.skipped.length === 1 ? '1 linha do relatório não foi lida' : `${result.skipped.length} linhas do relatório não foram lidas`,
      text: 'Corrija o arquivo, cancele este lançamento e envie de novo.',
      action: 'lines',
    })
  }
  return list
})

// --- confirming, here (D1) ------------------------------------------------------------------------------
const value = useConfirmValue()
const pair = useConfirmOverlap()
const busy = computed(() => value.confirming.value || pair.confirming.value)
const errors = ref<Record<string, string>>({})
/** The floating notice; `count` shows it again when the text repeats. */
const solved = ref<{ text: string; count: number } | null>(null)

const heading = useTemplateRef<HTMLElement>('heading')
const list = useTemplateRef<HTMLElement>('list')

async function solve(point: Point): Promise<void> {
  if (busy.value) return
  delete errors.value[point.key]
  const index = points.value.findIndex((candidate) => candidate.key === point.key)
  const failure = point.overlap
    ? await pair.confirm(posting.value.id, point.overlap.posting_id)
    : await value.confirm(posting.value.id)
  if (failure !== null) {
    errors.value[point.key] = failure
    return
  }
  if (point.overlap) declared.value = new Set([...declared.value, point.overlap.posting_id])
  else valueSolved.value = true
  solved.value = {
    text: point.overlap ? 'Confirmado: são vendas diferentes.' : 'Faturamento confirmado.',
    count: (solved.value?.count ?? 0) + 1,
  }
  // The point is gone: the focus goes to the one in its place, or back to the title (§8)
  await nextTick()
  const items = list.value?.querySelectorAll<HTMLElement>(':scope > li') ?? []
  ;(items[Math.min(index, items.length - 1)] ?? heading.value)?.focus()
}

onMounted(() => {
  window.scrollTo(0, 0)
  heading.value?.focus({ preventScroll: true })
})
</script>

<template>
  <div class="flex flex-col gap-6">
    <section class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-4 sm:flex-row sm:items-center sm:justify-between sm:p-6">
      <div class="flex min-w-0 items-start gap-4">
        <BaseIconTile :icon="CircleCheck" tone="success" look="soft" />
        <div class="min-w-0">
          <h2 ref="heading" tabindex="-1" class="font-heading text-lg font-bold text-text outline-none">{{ title }}</h2>
          <p data-part="result-text" class="text-sm text-text-body"><WholeText :text="summary" /></p>
        </div>
      </div>
      <!-- Reversed on a phone: "Ver lançamento" on top -->
      <div class="flex shrink-0 flex-col-reverse gap-3 lg:flex-row">
        <BaseButton variant="secondary" @click="emit('again')">Lançar outro período</BaseButton>
        <RouterLink v-slot="{ navigate }" :to="{ name: POSTING_ROUTE_NAME, params: { postingId: posting.id } }" custom>
          <BaseButton @click="navigate">Ver lançamento</BaseButton>
        </RouterLink>
      </div>
    </section>

    <section v-if="points.length" aria-labelledby="posting-pending-title" data-part="pending" class="rounded-2xl border border-border bg-surface">
      <div class="p-4 sm:px-6 sm:py-5">
        <h2 id="posting-pending-title" class="text-sm font-bold text-text">Para resolver</h2>
        <p class="mt-1 text-xs text-text-muted">As vendas já estão lançadas. Estes pontos deixam o faturamento e o consumo certos.</p>
      </div>
      <ul ref="list" data-part="points">
        <li
          v-for="point in points"
          :key="point.key"
          tabindex="-1"
          class="flex flex-col gap-3 border-t border-divider px-4 py-4 outline-none sm:flex-row sm:items-center sm:justify-between sm:gap-6 sm:px-6"
        >
          <div class="min-w-0">
            <p v-if="point.title" class="text-sm font-semibold text-text">{{ point.title }}</p>
            <p class="mt-0.5 text-sm text-text-body">{{ point.text }}</p>
            <p v-if="errors[point.key]" role="alert" class="mt-1 text-sm font-medium text-danger-text">{{ errors[point.key] }}</p>
          </div>
          <BaseButton
            v-if="point.action === 'value' || point.action === 'overlap'"
            variant="secondary"
            size="sm"
            class="w-full shrink-0 sm:w-auto"
            :disabled="busy"
            @click="solve(point)"
          >
            {{ point.action === 'value' ? 'O faturamento está certo' : 'São vendas diferentes' }}
          </BaseButton>
          <RouterLink
            v-else-if="point.action === 'item'"
            :to="{ name: STOCK_ITEM_ROUTE_NAME, params: { itemId: point.itemId } }"
            target="_blank"
            rel="noopener"
            class="inline-flex shrink-0 items-center gap-1.5 self-start rounded-sm text-sm font-semibold text-primary underline underline-offset-2 hover:text-primary-hover focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none sm:self-auto"
          >
            Abrir insumo<ExternalLink class="size-3 shrink-0" aria-hidden="true" /><span class="sr-only">(abre em nova aba)</span>
          </RouterLink>
          <SkippedRowsDialog v-else-if="point.action === 'lines'" :rows="result.skipped" inline />
        </li>
      </ul>
    </section>

    <BaseAlert v-if="solved" :key="solved.count" floating tone="success" live data-part="solved">{{ solved.text }}</BaseAlert>
  </div>
</template>
