<script setup lang="ts">
// "Ler etiqueta" of the app (D08, D09; Inventory 32 §11.7): each reading writes at once (D2), so
// "Fechar" and "Concluir" only close.
import { Check, Keyboard, ScanLine } from '@lucide/vue'
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { BaseAlert, BaseButton, BaseDialog, BaseQrScanner, BaseSegmentedControl } from '@/shared/components'
import type { LabelReadingRequest } from '@/shared/composables/useLabelReading'
import { parseLotQr } from '@/shared/utils/lot-qr'

import { useLabelReading } from '../composables/useLabelReading'
import { LOT_ROUTE_NAME } from '../constants'
import LabelCodeLookup from './LabelCodeLookup.vue'
import LabelDiscardPanel from './LabelDiscardPanel.vue'
import LabelLeftoverPanel from './LabelLeftoverPanel.vue'
import LabelReadList from './LabelReadList.vue'
import LabelReturnPanel from './LabelReturnPanel.vue'
import LabelWholeLotPanel from './LabelWholeLotPanel.vue'

const { request = null } = defineProps<{ request?: LabelReadingRequest | null }>()

const open = defineModel<boolean>('open', { default: false })

/** Whether anything was written while the dialog was open; read by the host when it closes. */
const emit = defineEmits<{ changed: [changed: boolean] }>()

const router = useRouter()
const reading = useLabelReading()
const { panel, feedback, entries, fieldError, lookup, busy, correction, order } = reading

const mode = ref<'qr' | 'code'>('qr')
const MODES = [
  { value: 'qr', label: 'Ler QR Code', icon: ScanLine },
  { value: 'code', label: 'Digitar código', icon: Keyboard },
]

// A new request: the session starts over; a label in the request is read at once, without the camera
watch(
  open,
  (isOpen) => {
    if (!isOpen) {
      emit('changed', reading.changed.value)
      return
    }
    reading.reset(request)
    mode.value = 'qr'
    if (!request) return
    if ('lotId' in request) void reading.read(request.lotId, request.portionNumber)
    else if ('lotCode' in request) void reading.readByLabel(request.lotCode, request.portionLabel)
  },
  { immediate: true },
)

const description = computed(() => {
  if (correction.value) return `Leia a etiqueta usada de verdade na ${correction.value.orderCode}.`
  if (order.value) return `As leituras entram na ${order.value.code}.`
  return 'As leituras ficam no seu nome.'
})

const scanning = computed(() => open.value && panel.value.kind === 'scan' && mode.value === 'qr')

function onDecode(text: string): void {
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
  else if (action.kind === 'undo') void reading.undo(action.entry)
  else {
    open.value = false
    void router.push({ name: LOT_ROUTE_NAME, params: { lotId: action.lotId } })
  }
}

const ACTION_LABELS = { discard: 'Descartar lote', undo: 'Desfazer', lot: 'Ver lote' } as const

const doneLabel = computed(() => {
  const count = entries.value.length
  return `Concluir · ${count} ${count === 1 ? 'etiqueta lida' : 'etiquetas lidas'}`
})

const wholeTab = computed({
  get: () => (panel.value.kind === 'whole' ? panel.value.tab : 'take'),
  set: (tab) => {
    if (panel.value.kind === 'whole') panel.value = { ...panel.value, tab }
    fieldError.value = null
  },
})
</script>

<template>
  <BaseDialog v-model:open="open" title="Ler etiqueta" :description="description" :icon="ScanLine" size="lg">
    <div data-part="label-reading" class="flex flex-col gap-5">
      <template v-if="panel.kind === 'scan'">
        <BaseSegmentedControl v-model="mode" :options="MODES" legend="Como ler a etiqueta" tone="brand" block />
        <div v-if="mode === 'qr'" class="flex flex-col gap-2">
          <BaseQrScanner :active="scanning" :paused="busy" @decode="onDecode" />
          <p class="text-xs text-text-muted">Aponte a câmera para o QR Code da etiqueta. A leitura é contínua.</p>
        </div>
        <LabelCodeLookup
          v-else
          :lot="lookup.lot"
          :error="lookup.error"
          :disabled="busy"
          @find="reading.findLot"
          @read="(lotId, number) => reading.read(lotId, number)"
        />
      </template>

      <LabelWholeLotPanel
        v-else-if="panel.kind === 'whole'"
        v-model:tab="wholeTab"
        :info="panel.info"
        :error="fieldError"
        :disabled="busy"
        @take="reading.take"
        @give-back="(use, quantity) => reading.giveBack(use, quantity)"
        @back="reading.back"
      />
      <LabelReturnPanel
        v-else-if="panel.kind === 'return'"
        :info="panel.info"
        :use="panel.use"
        :disabled="busy"
        @give-back="(use) => reading.giveBack(use)"
        @back="reading.back"
      />
      <LabelReturnPanel
        v-else-if="panel.kind === 'returned'"
        :use="panel.use"
        :corrected-lot="panel.correctedLot"
        @back="reading.back"
        @correct="reading.startCorrection"
      />
      <LabelLeftoverPanel
        v-else-if="panel.kind === 'leftover'"
        :entry="panel.entry"
        :error="fieldError"
        :disabled="busy"
        @save="(quantity) => panel.kind === 'leftover' && reading.leftover(panel.entry, quantity)"
        @back="reading.back"
      />
      <LabelDiscardPanel v-else-if="panel.kind === 'discard'" :info="panel.info" :disabled="busy" @discard="reading.discard" @back="reading.back" />

      <BaseAlert v-if="feedback" data-part="reading-feedback" :tone="feedback.tone" :title="feedback.text ? feedback.title : undefined" live>
        {{ feedback.text ?? feedback.title }}
        <template v-if="feedback.action" #actions>
          <BaseButton variant="secondary" size="sm" :disabled="busy" @click="onFeedbackAction">{{ ACTION_LABELS[feedback.action.kind] }}</BaseButton>
        </template>
      </BaseAlert>

      <LabelReadList :entries="entries" :disabled="busy" @leftover="reading.openLeftover" @undo="reading.undo" />
    </div>

    <template #footer>
      <!-- Both only close: every reading is already written (D2). The phone keeps "Concluir" -->
      <BaseButton variant="secondary" :class="entries.length > 0 && 'max-sm:hidden'" @click="open = false">Fechar</BaseButton>
      <BaseButton v-if="entries.length > 0" :leading-icon="Check" class="max-sm:flex-1" @click="open = false">{{ doneLabel }}</BaseButton>
    </template>
  </BaseDialog>
</template>
