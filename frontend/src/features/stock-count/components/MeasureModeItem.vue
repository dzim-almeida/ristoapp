<script setup lang="ts">
// One item of the measure mode (Stock-Count 70 §6.1): its name, the value, the units, the pad and the way on.
import { ArrowLeft, ArrowRight, Check, CircleAlert, ListPlus, Minus, Plus, ScanLine, Tag } from '@lucide/vue'
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'

import { BaseButton, BaseDialog } from '@/shared/components'
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { MeasureSession } from '../composables/useMeasureSession'
import type { ExecutionItem } from '../types'
import { formatTyped, partText, takesDecimals, toDisplayTotal, toQuantity } from '../utils'
import ItemLabelsBlock from './ItemLabelsBlock.vue'
import MeasureKeypad from './MeasureKeypad.vue'
import MeasurePartsDialog from './MeasurePartsDialog.vue'
import MeasureUnitPicker from './MeasureUnitPicker.vue'

const props = defineProps<{
  executionId: string
  item: ExecutionItem
  session: MeasureSession
}>()

const emit = defineEmits<{ readLabels: [] }>()

const info = computed(() => props.item.item)
const semi = computed(() => props.session.semi.value)
const part = computed(() => props.session.part.value)
const parts = computed(() => props.session.parts.value)
const problem = computed(() => props.session.problem.value)
const locked = computed(() => props.session.locked.value)
const autosave = computed(() => props.session.slot.value?.autosave ?? null)
const excluded = computed(() => props.item.status === 'excluded')

const unit = computed(() => UNIT_LABELS[info.value.unit])
const withUnit = (value: string) => `${formatDecimal(value)} ${unit.value}`
/** The open count only: the API never sends it in the blind one nor to the cook (decisions 8 and 190). */
const expected = computed(() => ('expected' in props.item && !semi.value ? props.item.expected : null))

const rows = computed(() => parts.value.map((entry) => ({ quantity: toQuantity(entry.text), unit: entry.unit, packageId: entry.packageId })))
const partTexts = computed(() => rows.value.map((row) => (row.quantity === null ? '' : partText(row, props.item))))
const filledRows = computed(() => rows.value.filter((row) => row.quantity !== null))
const total = computed(() => (filledRows.value.length > 0 ? toDisplayTotal(filledRows.value, info.value) : null))
/** The sum, when it says more than the value on screen. */
const sumText = computed(() => {
  const converts = part.value.packageId !== null || part.value.unit !== info.value.unit
  return total.value !== null && (parts.value.length > 1 || converts) ? withUnit(total.value) : null
})
const unitName = computed(() => {
  if (!part.value.packageId) return part.value.unit ? UNIT_LABELS[part.value.unit] : ''
  return partText({ quantity: '1', unit: null, packageId: part.value.packageId }, props.item).replace(/^1 × /, '')
})
const valueText = computed(() => formatTyped(part.value.text))
const valueSize = computed(() => (valueText.value.length > 9 ? 'text-3xl' : valueText.value.length > 6 ? 'text-4xl' : 'text-5xl'))

const labelsText = computed(() => {
  const read = props.item.labels_read
  if (read > 0) return `${read} ${read === 1 ? 'etiqueta lida' : 'etiquetas lidas'}`
  return props.item.status === 'counted' ? 'Sem etiquetas' : 'Nenhuma etiqueta lida'
})

const errorText = computed(() => {
  if (props.session.invalid.value) return props.session.invalid.value
  if (problem.value !== 'error' && problem.value !== 'notice') return null
  return autosave.value?.message.value ?? Object.values(autosave.value?.rowErrors.value ?? {})[0] ?? 'Não foi possível salvar esta medição.'
})

const partsOpen = ref(false)
const labelsOpen = ref(false)

// Another item on screen: the focus, and the screen reader with it, goes to its name
const heading = useTemplateRef<HTMLElement>('heading')
watch(
  () => props.item.id,
  async () => {
    partsOpen.value = false
    labelsOpen.value = false
    await nextTick()
    heading.value?.focus({ preventScroll: true })
  },
  { immediate: true },
)

const round =
  'flex size-13 shrink-0 touch-manipulation items-center justify-center rounded-full border border-border bg-surface text-text select-none focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none active:bg-surface-strong disabled:opacity-40'
const link =
  'inline-flex min-h-11 min-w-0 touch-manipulation items-center gap-1.5 rounded-xl border bg-surface px-2.5 text-left text-sm font-semibold whitespace-nowrap focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:opacity-50'
const neutral = 'border-border text-text-body'
</script>

<template>
  <!-- mousedown.prevent: a tap on a button leaves the focus on the name, so Enter of a Bluetooth keyboard is always "Próximo item" -->
  <div data-part="mode-item" class="flex min-h-0 flex-1 flex-col landscape:flex-row" @mousedown.prevent>
    <div data-part="mode-body" class="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto px-4 pt-2.5 pb-2 landscape:basis-1/2 landscape:justify-start">
      <div class="shrink-0">
        <h2 ref="heading" tabindex="-1" class="line-clamp-2 text-xl leading-tight font-bold text-text outline-none">
          <span class="sr-only">Insumo {{ session.index.value + 1 }} de {{ session.queue.value.length }}: </span>{{ info.name }}
        </h2>
        <p class="mt-0.5 truncate text-xs text-text-muted">{{ [info.sku, info.category, semi && 'produzido'].filter(Boolean).join(' · ') }}</p>
        <p v-if="expected !== null && !excluded" data-part="expected" class="mt-0.5 text-xs font-semibold text-info">Estoque atual: {{ withUnit(expected) }}</p>
        <p v-if="semi && !excluded" data-part="labels" class="mt-0.5 text-xs font-semibold text-text-body">{{ labelsText }}</p>
      </div>

      <div
        v-if="excluded || problem === 'moved' || problem === 'conflict'"
        :data-part="excluded ? 'excluded' : problem"
        role="alert"
        class="my-auto flex flex-col gap-3 rounded-xl border border-amber-border bg-amber-soft p-4 text-sm text-amber"
      >
        <template v-if="excluded"><p class="font-semibold">Este insumo saiu da contagem. Siga para o próximo.</p></template>
        <template v-else-if="problem === 'moved'">
          <p>
            <span class="font-semibold">O estoque deste insumo mudou durante a medição.</span>
            {{ semi ? 'As medições dele serão apagadas e ele volta a pendente.' : 'Conte de novo e informe a quantidade de agora.' }}
          </p>
          <BaseButton variant="secondary" @click="session.restart()">Medir de novo</BaseButton>
        </template>
        <template v-else>
          <p class="font-semibold">Este insumo foi alterado por outra pessoa.</p>
          <BaseButton variant="secondary" @click="session.acknowledge()">Ver o valor atual</BaseButton>
        </template>
      </div>

      <template v-else>
        <div class="my-auto flex shrink-0 flex-col gap-2">
          <p v-if="semi" class="text-center text-xs font-medium text-text-muted">Quantidade sem etiqueta</p>
          <p v-else-if="parts.length > 1" data-part="part-position" class="text-center text-xs font-medium text-text-muted">Quantidade {{ session.activeIndex.value + 1 }} de {{ parts.length }}</p>
          <div class="flex items-center gap-2">
            <button type="button" :class="round" :aria-label="`Diminuir ${unitName}`" :disabled="part.text === ''" @click="session.step(-1)">
              <Minus class="size-6" aria-hidden="true" />
            </button>
            <!-- Not a field: there is nothing for the keyboard of the phone to open on -->
            <p data-part="value" class="min-w-0 flex-1 text-center" aria-live="polite" aria-atomic="true">
              <span v-if="valueText" :class="['block leading-none font-bold text-text tabular-nums', valueSize]">{{ valueText }}</span>
              <span v-else class="block text-5xl leading-none font-bold text-text-muted/50"><span aria-hidden="true">–</span><span class="sr-only">Sem valor</span></span>
              <span class="mt-1 block truncate text-sm text-text-body">{{ unitName }}</span>
            </p>
            <button type="button" :class="round" :aria-label="`Aumentar ${unitName}`" @click="session.step(1)">
              <Plus class="size-6" aria-hidden="true" />
            </button>
          </div>
        </div>

        <p v-if="errorText" data-part="mode-error" role="alert" class="flex shrink-0 items-center gap-1.5 text-sm text-danger-text">
          <CircleAlert class="size-4 shrink-0" aria-hidden="true" /><span class="min-w-0 flex-1">{{ errorText }}</span>
          <button
            v-if="problem === 'error' && !session.invalid.value"
            type="button"
            class="min-h-11 shrink-0 rounded-lg px-2 font-semibold underline focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            @click="session.retry(item.id)"
          >
            Tentar de novo
          </button>
        </p>

        <MeasureUnitPicker class="shrink-0" :item="info" :choice="part" :package-name="unitName" @choose="session.choose($event)" />

        <div v-if="semi" class="flex shrink-0 gap-2">
          <button v-if="item.labels_read > 0" type="button" aria-haspopup="dialog" :class="[link, neutral, 'flex-1 justify-center']" @click="labelsOpen = true">
            <Tag class="size-4 shrink-0" aria-hidden="true" />Ver etiquetas
          </button>
          <button v-if="session.canSayNoLabels.value" type="button" :class="[link, neutral, 'flex-1 justify-center']" @click="session.noLabels()">
            <Check class="size-4 shrink-0" aria-hidden="true" />Não há etiquetas
          </button>
          <button type="button" :class="[link, 'flex-1 justify-center border-primary text-primary']" @click="emit('readLabels')">
            <ScanLine class="size-4 shrink-0" aria-hidden="true" />Ler etiquetas
          </button>
        </div>
        <div v-else class="flex min-h-11 shrink-0 items-center gap-2">
          <button v-if="parts.length > 1" type="button" data-part="parts" aria-haspopup="dialog" :class="[link, neutral, 'flex-1']" @click="partsOpen = true">
            <span class="min-w-0 flex-1 truncate">{{ partTexts.filter(Boolean).join(' + ') }}</span>
            <span v-if="sumText" class="shrink-0 font-bold text-text">= {{ sumText }}</span>
          </button>
          <span v-else-if="sumText" data-part="sum" class="min-w-0 flex-1 truncate text-sm text-text-body">Total: <span class="font-bold text-text">{{ sumText }}</span></span>
          <span v-else class="flex-1" />
          <button type="button" :class="[link, neutral, 'shrink-0']" :disabled="!session.canAddPart.value" @click="session.addPart()">
            <ListPlus class="size-4 shrink-0" aria-hidden="true" />Somar outra
          </button>
        </div>
      </template>
    </div>

    <div
      data-part="mode-pad"
      class="flex shrink-0 flex-col gap-2 border-t border-divider px-4 pt-2 pb-[max(0.75rem,env(safe-area-inset-bottom))] landscape:basis-1/2 landscape:justify-end landscape:border-t-0 landscape:border-l"
    >
      <MeasureKeypad :decimals="takesDecimals(part)" :disabled="locked" @press="session.press($event)" />
      <div data-part="mode-actions" class="flex gap-2">
        <button
          type="button"
          class="flex h-12 w-12 shrink-0 touch-manipulation items-center justify-center rounded-xl border border-border bg-surface text-text focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none disabled:opacity-40"
          aria-label="Insumo anterior"
          :disabled="!session.hasPrevious.value"
          @click="session.previous()"
        >
          <ArrowLeft class="size-5" aria-hidden="true" />
        </button>
        <BaseButton variant="secondary" size="lg" class="touch-manipulation px-4!" @click="session.skip()">Pular</BaseButton>
        <BaseButton size="lg" class="min-w-0 flex-1 touch-manipulation px-2! whitespace-nowrap" :trailing-icon="ArrowRight" :disabled="!session.canAdvance.value" @click="session.next()">Próximo item</BaseButton>
      </div>
    </div>

    <MeasurePartsDialog
      v-if="!semi"
      v-model:open="partsOpen"
      :item-name="info.name"
      :parts="partTexts"
      :total="total === null ? null : withUnit(total)"
      @edit="session.editPart($event)"
      @remove="session.removePart($event)"
    />
    <BaseDialog v-else v-model:open="labelsOpen" title="Etiquetas lidas" :description="info.name">
      <ItemLabelsBlock :execution-id="executionId" :item="item" editable touch />
      <template #footer><BaseButton @click="labelsOpen = false">Pronto</BaseButton></template>
    </BaseDialog>
  </div>
</template>
