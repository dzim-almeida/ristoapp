<script setup lang="ts">
import { Check, ScanLine } from '@lucide/vue'
import { computed, ref, useTemplateRef, watch } from 'vue'

import { BaseButton, BaseDialog, BaseSegmentedControl } from '@/shared/components'

import { provideDeclaredOperator } from '../composables/useDeclaredOperator'
import { useOperators } from '../composables/useOperators'
import { useProductionApi } from '../composables/useProductionApi'
import type { SeparatePreset } from '../types'
import OperatorStep from './OperatorStep.vue'
import SeparateByCode from './SeparateByCode.vue'
import SeparateByQr from './SeparateByQr.vue'
import { useUnlottedItems } from '../composables/useSeparate'
import SeparateUnlotted from './SeparateUnlotted.vue'
import StepBars from './StepBars.vue'

const { preset = null } = defineProps<{
  /** Opens on the code tab with the suggested lot (Production 10). */
  preset?: SeparatePreset | null
}>()

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ separated: [message: string] }>()

type Tab = 'qr' | 'code' | 'unlotted'
const TABS: { value: Tab; label: string }[] = [
  { value: 'qr', label: 'Ler QR Code' },
  { value: 'code', label: 'Digitar código' },
  { value: 'unlotted', label: 'Sem lote' },
]

// On the device the cook chooses the name at the opening; every read of the dialog carries it and
// nothing stays after it closes (decision 50, preview 25). The device reads no "Sem lote" (D2)
const { device } = useProductionApi()
const operatorId = provideDeclaredOperator()
const operators = useOperators(computed(() => open.value && device))
const identifying = computed(() => device && operatorId.value === null)

const tab = ref<Tab>('qr')
// "Sem lote" only while some item still has it stored (production review R19)
const unlotted = useUnlottedItems(computed(() => open.value && !device))
const hasUnlotted = computed(() => unlotted.items.value.length > 0)
const tabs = computed(() => TABS.filter((option) => option.value !== 'unlotted' || hasUnlotted.value))
const qrCount = ref(0)
const lotFromQr = ref<string | null>(null)
const action = ref({ label: 'Separar', disabled: true, loading: false })
const codeTab = useTemplateRef<InstanceType<typeof SeparateByCode>>('codeTab')
const unlottedTab = useTemplateRef<InstanceType<typeof SeparateUnlotted>>('unlottedTab')

// Each opening starts from scratch; a preset goes straight to the code of the suggested lot
watch(
  open,
  (isOpen) => {
    if (!isOpen) return
    qrCount.value = 0
    lotFromQr.value = null
    operatorId.value = null
    tab.value = preset?.suggestedLotCode || (preset && device) ? 'code' : preset ? 'unlotted' : 'qr'
  },
  { immediate: true },
)

// The last "Sem lote" was separated, or a preset pointed to it and there is none: to the code
watch([() => unlotted.loaded.value, hasUnlotted], ([loaded, some]) => {
  if (loaded && !some && tab.value === 'unlotted') tab.value = 'code'
})

function openLot(lotId: string): void {
  lotFromQr.value = lotId
  tab.value = 'code'
}

function done(message: string): void {
  emit('separated', message)
  open.value = false
}

function finishQr(): void {
  if (qrCount.value > 0) emit('separated', qrCount.value === 1 ? '1 porção separada.' : `${qrCount.value} porções separadas.`)
  open.value = false
}

function submit(): void {
  if (tab.value === 'code') void codeTab.value?.submit()
  else if (tab.value === 'unlotted') void unlottedTab.value?.submit()
}

const qrDoneLabel = computed(() =>
  qrCount.value === 0 ? 'Concluir' : `Concluir · ${qrCount.value} ${qrCount.value === 1 ? 'porção separada' : 'porções separadas'}`,
)
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="identifying ? 'Quem está separando?' : 'Separar insumo'"
    :description="identifying ? 'Escolha seu nome. As leituras de QR deste diálogo ficam nele.' : 'Leia o QR Code da etiqueta ou digite o código do lote.'"
    :icon="ScanLine"
    size="md"
  >
    <StepBars v-if="device" class="mb-5" :steps="['Quem separa', 'Leitura do QR']" :current="identifying ? 1 : 2" />
    <OperatorStep
      v-if="identifying"
      v-model="operatorId"
      :operators="operators.operators.value"
      :load-error="operators.error.value"
      mode="declared"
      hint="Tocar no nome abre a leitura do QR. Nenhum PIN é pedido."
      @retry="operators.reload"
    />
    <div v-else class="flex flex-col gap-5">
      <!-- wrap: the methods break into lines on phones instead of ending in "Ler Q..." / "Digit..." (audit ISSUE-010) -->
      <BaseSegmentedControl v-model="tab" :options="tabs" legend="Como separar" block wrap />

      <!-- Kept mounted while the dialog is open: the reads of the QR tab survive a look at the code -->
      <SeparateByQr v-show="tab === 'qr'" :active="open && tab === 'qr'" @open-lot="openLot" @count="qrCount = $event" />
      <SeparateByCode
        v-if="tab === 'code'"
        ref="codeTab"
        :lot-id="lotFromQr"
        :code="preset?.suggestedLotCode ?? null"
        @done="done"
        @action="action = $event"
      />
      <SeparateUnlotted
        v-if="tab === 'unlotted'"
        ref="unlottedTab"
        :active="open"
        :item-id="preset?.itemId ?? null"
        @done="done"
        @action="action = $event"
      />
    </div>

    <template #footer>
      <template v-if="identifying">
        <p class="mr-auto text-xs text-text-muted">O nome vale até fechar este diálogo.</p>
        <BaseButton variant="secondary" size="sm" @click="open = false">Cancelar</BaseButton>
      </template>
      <template v-else-if="tab === 'qr'">
        <BaseButton variant="secondary" size="sm" @click="open = false">Fechar</BaseButton>
        <BaseButton size="sm" :leading-icon="Check" @click="finishQr">{{ qrDoneLabel }}</BaseButton>
      </template>
      <template v-else>
        <BaseButton variant="secondary" size="sm" :disabled="action.loading" @click="open = false">Cancelar</BaseButton>
        <BaseButton size="sm" :leading-icon="ScanLine" :disabled="action.disabled" :loading="action.loading" @click="submit">{{ action.label }}</BaseButton>
      </template>
    </template>
  </BaseDialog>
</template>
