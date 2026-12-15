<script setup lang="ts">
// "Ler etiqueta" of the app (Inventory 41 §10.3): a reading is a total take, written at once, with no
// quantity, return or leftover. "Fechar" and "Concluir" only close.
import { Check, Keyboard, ScanLine } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseAlert, BaseButton, BaseDialog, BaseQrScanner, BaseSegmentedControl } from '@/shared/components'
import type { LabelReadingRequest } from '@/shared/composables/useLabelReading'
import { parseLotQr } from '@/shared/utils/lot-qr'

import { useLabelReading } from '../composables/useLabelReading'
import LabelCodeLookup from './LabelCodeLookup.vue'
import LabelDiscardPanel from './LabelDiscardPanel.vue'
import LabelReadList from './LabelReadList.vue'

const { request = null } = defineProps<{ request?: LabelReadingRequest | null }>()

const open = defineModel<boolean>('open', { default: false })

/** Whether anything was written while the dialog was open; read by the host when it closes. */
const emit = defineEmits<{ changed: [changed: boolean] }>()

const reading = useLabelReading()
const { panel, feedback, entries, fieldError, lookup, busy, order } = reading

// Only the admin types a label code (decision 165, Inventory 42): the other roles read by the camera
const canType = computed(() => useAuthStore().hasRole('admin'))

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
  if (order.value) return `As leituras entram na ${order.value.code}.`
  return 'As leituras ficam no seu nome.'
})

const activeMode = computed(() => (canType.value ? mode.value : 'qr'))
const scanning = computed(() => open.value && panel.value.kind === 'scan' && activeMode.value === 'qr')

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
  if (action?.kind === 'discard') reading.openDiscard(action.info)
}

const ACTION_LABELS = { discard: 'Descartar lote' } as const

const doneLabel = computed(() => {
  const count = entries.value.length
  return `Concluir · ${count} ${count === 1 ? 'etiqueta lida' : 'etiquetas lidas'}`
})

</script>

<template>
  <BaseDialog v-model:open="open" title="Ler etiqueta" :description="description" :icon="ScanLine" size="lg">
    <div data-part="label-reading" class="flex flex-col gap-5">
      <template v-if="panel.kind === 'scan'">
        <BaseSegmentedControl v-if="canType" v-model="mode" :options="MODES" legend="Como ler a etiqueta" tone="brand" block />
        <div v-if="activeMode === 'qr'" class="flex flex-col gap-2">
          <BaseQrScanner :active="scanning" :paused="busy" :can-type-code="canType" @decode="onDecode" />
          <p class="text-xs text-text-muted">Aponte a câmera para o QR Code da etiqueta. A leitura é contínua.</p>
          <p v-if="!canType" class="text-xs text-text-muted">Não conseguiu ler? Peça ao admin para ler esta etiqueta pelo código.</p>
        </div>
        <LabelCodeLookup
          v-else-if="canType"
          :lot="lookup.lot"
          :error="lookup.error"
          :disabled="busy"
          @find="reading.findLot"
          @read="(lotId, number) => reading.read(lotId, number)"
        />
      </template>

      <LabelDiscardPanel
        v-else-if="panel.kind === 'discard'"
        :info="panel.info"
        :disabled="busy"
        :error="fieldError"
        @discard="reading.discard"
        @back="reading.back"
      />

      <BaseAlert v-if="feedback" data-part="reading-feedback" :tone="feedback.tone" :title="feedback.text ? feedback.title : undefined" live>
        {{ feedback.text ?? feedback.title }}
        <template v-if="feedback.action" #actions>
          <BaseButton variant="secondary" size="sm" :disabled="busy" @click="onFeedbackAction">{{ ACTION_LABELS[feedback.action.kind] }}</BaseButton>
        </template>
      </BaseAlert>

      <LabelReadList :entries="entries" :disabled="busy" />
    </div>

    <template #footer>
      <!-- Both only close: every reading is already written (D2). The phone keeps "Concluir" -->
      <BaseButton variant="secondary" :class="entries.length > 0 && 'max-sm:hidden'" @click="open = false">Fechar</BaseButton>
      <BaseButton v-if="entries.length > 0" :leading-icon="Check" class="max-sm:flex-1" @click="open = false">{{ doneLabel }}</BaseButton>
    </template>
  </BaseDialog>
</template>
