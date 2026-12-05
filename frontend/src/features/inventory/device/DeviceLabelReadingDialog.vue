<script lang="ts">
import { ref as moduleRef } from 'vue'

/** The last way of reading on this device (F7): kept while the app is open. */
const lastReadingMode = moduleRef<'qr' | 'code'>('qr')
</script>

<script setup lang="ts">
// "Ler etiqueta" of the shared device (A02 to A14, B01, B02; Operational 10 §11.2): step 1 builds
// the list without writing; step 2 asks who confirms with the PIN and writes the whole list.
import { ArrowLeft, ArrowRight, Keyboard, ScanLine, Timer } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import {
  BaseAlert,
  BaseBadge,
  BaseButton,
  BaseDialog,
  BaseQrScanner,
  BaseSegmentedControl,
  OperatorStep,
} from '@/shared/components'
import type { LabelReadingRequest } from '@/shared/composables/useLabelReading'
import { useIdleCountdown } from '@/shared/composables/useIdleCountdown'
import { useOperators } from '@/shared/composables/useOperators'
import { parseLotQr } from '@/shared/utils/lot-qr'

import LabelCodeLookup from '../components/LabelCodeLookup.vue'
import LabelDiscardPanel from '../components/LabelDiscardPanel.vue'
import LabelLeftoverPanel from '../components/LabelLeftoverPanel.vue'
import LabelReturnPanel from '../components/LabelReturnPanel.vue'
import LabelWholeLotPanel from '../components/LabelWholeLotPanel.vue'
import DeviceLabelResult from './DeviceLabelResult.vue'
import DeviceReadList from './DeviceReadList.vue'
import { useDeviceLabelReading } from './useDeviceLabelReading'

const { request = null, idleSeconds = 60 } = defineProps<{
  request?: LabelReadingRequest | null
  /** Seconds without use before the dialog closes and drops the list (§12.6); tests may shorten it. */
  idleSeconds?: number
}>()

const open = defineModel<boolean>('open', { default: false })

/** Whether anything was written while the dialog was open; read by the host when it closes. */
const emit = defineEmits<{ changed: [changed: boolean] }>()

const reading = useDeviceLabelReading()
const { stage, panel, feedback, entries, fieldError, lookup, busy, saving, correction, order, outcome, pinError, saveError } = reading

const { operators, error: operatorsError, reload: reloadOperators } = useOperators(open)
const operatorId = ref<string | null>(null)

// F7 (2026-12-04): the mode outlives the dialog, so it opens again in the one the cook chose
const mode = lastReadingMode
// The portions of the lot on screen already in the list (F7): the grid marks them "lida agora"
const includedPortions = computed(() => {
  const lotId = lookup.value.lot?.id
  if (!lotId) return []
  return entries.value.flatMap((entry) => (entry.kind !== 'refused' && entry.info.lot.id === lotId ? [entry.info.portion_number] : []))
})
const MODES = [
  { value: 'qr', label: 'Ler QR Code', icon: ScanLine },
  { value: 'code', label: 'Digitar código', icon: Keyboard },
]

watch(
  open,
  (isOpen) => {
    if (!isOpen) {
      emit('changed', reading.changed.value)
      return
    }
    reading.reset(request)
    operatorId.value = null
    if (!request) return
    if ('lotId' in request) void reading.read(request.lotId, request.portionNumber)
    else if ('lotCode' in request) void reading.readByLabel(request.lotCode, request.portionLabel)
  },
  { immediate: true },
)

// 60 s without use close the dialog and drop the list; the write pauses the count (§12.6)
const idle = useIdleCountdown(idleSeconds, () => (open.value = false), { active: open, paused: saving })
const touch = () => idle.restart()

/** Who opened the order comes marked first, when the name is unique (operational decision 47). */
const preferred = computed(() => {
  const name = order.value?.responsibleName
  const matches = name ? (operators.value ?? []).filter((operator) => operator.name === name) : []
  return matches.length === 1 ? matches[0]!.id : null
})

const operatorName = computed(() => operators.value?.find((operator) => operator.id === outcome.value?.operatorId)?.name ?? '')

const header = computed(() => {
  if (stage.value === 'identify') {
    return { title: 'Quem está confirmando?', description: reading.summary.value }
  }
  if (stage.value === 'discard' && panel.value.kind === 'discard') {
    return { title: 'Quem está descartando?', description: `Lote ${panel.value.info.lot.code} · ${panel.value.info.item.name}` }
  }
  if (stage.value === 'result') {
    return { title: 'Etiquetas gravadas', description: order.value ? `As leituras entraram na ${order.value.code}.` : 'Nada mais precisa do PIN.' }
  }
  if (correction.value) return { title: 'Ler etiqueta', description: `Leia a etiqueta usada de verdade na ${correction.value.orderCode}.` }
  if (order.value) return { title: 'Ler etiqueta', description: `As leituras entram na ${order.value.code}.` }
  return { title: 'Ler etiqueta', description: 'Leia tudo o que vai usar ou devolver. O nome e o PIN vêm no fim.' }
})

const stepIndex = computed(() => (stage.value === 'reading' ? 1 : 2))
const scanning = computed(() => open.value && stage.value === 'reading' && panel.value.kind === 'scan' && mode.value === 'qr')

function onDecode(text: string): void {
  touch()
  const qr = parseLotQr(text)
  if (!qr || qr.portionNumber === null) {
    reading.unknownQr()
    return
  }
  void reading.read(qr.lotId, qr.portionNumber)
}

function onFeedbackAction(): void {
  const action = feedback.value?.action
  if (!action) return
  if (action.kind === 'discard') reading.openDiscard(action.info)
  else reading.remove(action.key)
}

const ACTION_LABELS = { discard: 'Descartar lote', remove: 'Remover' } as const

const continueLabel = computed(() => {
  const count = reading.count.value
  if (count === 0) return 'Continuar'
  return `Continuar · ${count} ${count === 1 ? 'etiqueta' : 'etiquetas'}`
})

const wholeTab = computed({
  get: () => (panel.value.kind === 'whole' ? panel.value.tab : 'take'),
  set: (tab) => {
    if (panel.value.kind === 'whole') panel.value = { ...panel.value, tab }
    fieldError.value = null
  },
})

function backFromDiscard(): void {
  stage.value = 'reading'
}
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="header.title"
    :description="header.description"
    :icon="ScanLine"
    size="lg"
    :dismissible="!saving"
    close-label="Fechar a leitura"
  >
    <div data-part="device-label-reading" class="flex flex-col gap-5" @pointerdown="touch" @keydown="touch">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <ol v-if="stage !== 'result'" data-part="device-steps" class="flex flex-1 items-center gap-2 text-xs" aria-label="Etapas">
          <li
            v-for="(step, index) in ['Leitura', 'Responsável e PIN']"
            :key="step"
            :aria-current="stepIndex === index + 1 ? 'step' : undefined"
            :class="['flex items-center gap-2 whitespace-nowrap', stepIndex === index + 1 ? 'font-semibold text-primary' : 'text-text-muted max-sm:hidden']"
          >
            <span :class="['h-1 w-8 rounded-full', stepIndex >= index + 1 ? 'bg-primary' : 'bg-border']" aria-hidden="true" />
            {{ step }}
          </li>
          <li data-part="step-count" class="whitespace-nowrap text-text-muted">Etapa {{ stepIndex }} de 2</li>
        </ol>
        <BaseBadge data-part="idle-seal" tone="neutral" size="md" :icon="Timer">Fecha sozinho em {{ idle.left.value }} s</BaseBadge>
      </div>

      <!-- Step 1: the list -->
      <template v-if="stage === 'reading'">
        <template v-if="panel.kind === 'scan'">
          <BaseSegmentedControl v-model="mode" :options="MODES" legend="Como ler a etiqueta" tone="brand" block />
          <div v-if="mode === 'qr'" class="flex flex-col gap-2">
            <BaseQrScanner :active="scanning" :paused="busy || reading.full.value" @decode="onDecode" />
            <p class="text-xs text-text-muted">Aponte a câmera para o QR Code da etiqueta. A leitura é contínua.</p>
          </div>
          <LabelCodeLookup
            v-else
            device
            :lot="lookup.lot"
            :included="includedPortions"
            :error="lookup.error"
            :disabled="busy"
            @find="reading.findLot"
            @read="(lotId, number) => reading.read(lotId, number)"
          />
        </template>

        <LabelWholeLotPanel
          v-else-if="panel.kind === 'whole'"
          v-model:tab="wholeTab"
          device
          :info="panel.info"
          :error="fieldError"
          :disabled="busy"
          @take="reading.take"
          @give-back="(use, quantity) => reading.giveBack(use, quantity)"
          @back="reading.back"
        />
        <LabelReturnPanel
          v-else-if="panel.kind === 'return'"
          device
          :info="panel.info"
          :use="panel.use"
          :disabled="busy"
          @give-back="(use) => reading.giveBack(use)"
          @leftover="reading.openOldLeftover"
          @back="reading.back"
        />
        <LabelLeftoverPanel
          v-else-if="panel.kind === 'leftover'"
          device
          :entry="panel.target.source"
          :error="fieldError"
          :disabled="busy"
          @save="reading.leftover"
          @back="reading.back"
        />
        <LabelDiscardPanel v-else-if="panel.kind === 'discard'" device :info="panel.info" :disabled="busy" @discard="reading.askDiscard" @back="reading.back" />

        <BaseAlert v-if="feedback" data-part="reading-feedback" :tone="feedback.tone" :title="feedback.text ? feedback.title : undefined" live>
          {{ feedback.text ?? feedback.title }}
          <template v-if="feedback.action" #actions>
            <BaseButton variant="secondary" size="sm" :disabled="busy" @click="onFeedbackAction">{{ ACTION_LABELS[feedback.action.kind] }}</BaseButton>
          </template>
        </BaseAlert>

        <DeviceReadList :entries="entries" :mode="mode" :disabled="busy" @leftover="reading.openLeftover" @remove="reading.remove" />
      </template>

      <!-- Step 2: who confirms (A10, A11), or who discards (A14) -->
      <template v-else-if="stage === 'identify' || stage === 'discard'">
        <BaseAlert v-if="saveError" data-part="save-error" tone="danger" :title="saveError.title ?? undefined" live>{{ saveError.text }}</BaseAlert>
        <OperatorStep
          :key="reading.stepKey.value"
          v-model="operatorId"
          :operators="operators"
          :load-error="operatorsError"
          mode="protected"
          :preferred="preferred"
          :hint="stage === 'identify' ? 'Ao completar o PIN, as leituras são gravadas.' : 'Ao completar o PIN, o lote é descartado.'"
          :busy="saving"
          :pin-error="pinError"
          close-label="Fechar a leitura"
          blocked-note="A leitura volta a funcionar quando o bloqueio acabar."
          @submit="(identity) => (stage === 'identify' ? reading.save(identity) : reading.discard(identity))"
          @close="open = false"
          @retry="reloadOperators"
        />
      </template>

      <DeviceLabelResult
        v-else-if="outcome"
        :outcome="outcome"
        :operator-name="operatorName"
        @close="open = false"
        @correct="reading.startCorrection"
      />
    </div>

    <template v-if="stage !== 'result'" #footer>
      <template v-if="stage === 'reading'">
        <BaseButton variant="secondary" :disabled="busy" @click="open = false">Cancelar</BaseButton>
        <p class="text-xs text-text-muted max-sm:hidden sm:mr-auto sm:order-first">Um som para leitura e outro para recusa.</p>
        <BaseButton
          data-part="continue"
          :trailing-icon="ArrowRight"
          :disabled="busy || !reading.canContinue.value || panel.kind !== 'scan'"
          @click="reading.toIdentify"
        >
          {{ continueLabel }}
        </BaseButton>
      </template>
      <template v-else>
        <p class="mr-auto text-xs text-text-muted">
          {{ stage === 'identify' ? 'As leituras da etapa 1 são preservadas.' : 'O descarte não entra na lista.' }}
        </p>
        <BaseButton
          data-part="back"
          variant="secondary"
          :leading-icon="ArrowLeft"
          :disabled="saving"
          @click="stage === 'identify' ? reading.backToReading() : backFromDiscard()"
        >
          Voltar
        </BaseButton>
      </template>
    </template>
  </BaseDialog>
</template>
