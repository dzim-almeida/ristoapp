<script setup lang="ts">
import { ArrowLeft, ArrowRight } from '@lucide/vue'
import { computed, ref, shallowRef, watch, type Component } from 'vue'

import type { ApiError } from '@/shared/api/errors'
import { BaseButton, BaseDialog, type IconTileTone } from '@/shared/components'

import { useOperators } from '../composables/useOperators'
import type { OperatorIdentity } from '../types'
import OperatorStep from './OperatorStep.vue'
import StepBars from './StepBars.vue'

const {
  title,
  description,
  icon,
  iconTone = 'brand',
  size = 'md',
  firstStep,
  identifyTitle,
  identifyDescription,
  emptyDescription,
  pinHint,
  preferredName = null,
  busy = false,
  pinError = null,
  continueDisabled = false,
  extraSteps = [],
  stepIndex = 1,
} = defineProps<{
  /** Step 1: the form of the app (Production 18). */
  title: string
  description: string
  icon: Component
  iconTone?: IconTileTone
  size?: 'sm' | 'md' | 'lg'
  /** "Dados", "Tipo", "Revisão". */
  firstStep: string
  /** Step 2: "Quem está concluindo?". */
  identifyTitle: string
  /** "Digite o PIN para gravar a conclusão da OP-2026-001." */
  identifyDescription: string
  /** "Ninguém pode confirmar a conclusão neste aparelho agora." (screen 27). */
  emptyDescription: string
  /** "Ao completar o PIN, a conclusão é gravada." */
  pinHint: string
  /** Who opened the order: marked in the strip (decision 47). The order brings the name only. */
  preferredName?: string | null
  busy?: boolean
  /** A refusal of the PIN: the dialog stays on the identification (§6). */
  pinError?: ApiError | null
  /** Step 1 cannot go on yet (a block reason of the form). */
  continueDisabled?: boolean
  /** Steps of the form after the first, before the PIN ("Etiquetas lidas", Production 21). */
  extraSteps?: string[]
  /** Which of the form's steps is showing, 1-based. */
  stepIndex?: number
}>()

const open = defineModel<boolean>('open', { required: true })
// The dialog only asks: the page calls the API with the data and who confirms
// The payload is the form's (CompletionPayload, CancellationPayload...): each caller narrows it.
// Not a generic: the template cannot infer it from the slot, so it would be unknown anyway
const emit = defineEmits<{ confirm: [payload: unknown, operator: OperatorIdentity] }>()

defineSlots<{
  /** The form; it calls next(payload) once valid. */
  default(props: { next: (payload: unknown) => void }): unknown
  /** The action of step 1 ("Continuar" calls the form's submit). */
  continue?(props: { busy: boolean; next: (payload: unknown) => void }): unknown
  /** A line on the left of the footer of step 1 (the block reason). */
  note?(): unknown
  /** In place of "Voltar" of step 1: a form with steps goes back inside itself. */
  back?(props: { busy: boolean }): unknown
}>()

const step = ref<1 | 2>(1)
// undefined until the form is valid: a payload may be any value
const payload = shallowRef<unknown>(undefined)
const operatorId = ref<string | null>(null)
const identify = ref<InstanceType<typeof OperatorStep>>()

// The cooks are read at each opening and frozen while it stays open (decision 44)
const { operators, error: loadError, reload } = useOperators(open)

watch(open, (isOpen) => {
  if (!isOpen) return
  step.value = 1
  payload.value = undefined
  operatorId.value = null
})

/** Unique name only: two cooks with the name of the opener mark none. */
const preferred = computed(() => {
  const matches = operators.value?.filter((operator) => operator.name === preferredName) ?? []
  return matches.length === 1 ? matches[0]!.id : null
})

function next(value: unknown): void {
  payload.value = value
  step.value = 2
}

function confirm(identity: OperatorIdentity): void {
  if (payload.value === undefined || busy) return
  emit('confirm', payload.value, identity)
}

const deviceBlocked = computed(() => step.value === 2 && Boolean(identify.value?.deviceBlocked))
const empty = computed(() => step.value === 2 && Boolean(identify.value?.empty))

const header = computed(() => {
  if (step.value === 1) return { title, description }
  if (deviceBlocked.value) {
    return { title: 'Confirmações bloqueadas neste aparelho', description: 'Muitas tentativas de PIN foram feitas a partir deste aparelho.' }
  }
  return { title: identifyTitle, description: empty.value ? emptyDescription : identifyDescription }
})

defineExpose({
  /** A refusal of the data (a field, the stock): back to the form, which kept what was typed. */
  back: () => (step.value = 1),
})
</script>

<template>
  <BaseDialog
    v-model:open="open"
    :title="header.title"
    :description="header.description"
    :icon="icon"
    :icon-tone="iconTone"
    :size="size"
    :dismissible="!busy"
  >
    <div class="flex flex-col gap-5">
      <StepBars :steps="[firstStep, ...extraSteps, 'Responsável e PIN']" :current="step === 1 ? stepIndex : extraSteps.length + 2" />
      <!-- v-show: going back keeps the data of step 1 (decision 45) -->
      <div v-show="step === 1">
        <slot :next="next" />
      </div>
      <OperatorStep
        v-if="step === 2"
        ref="identify"
        v-model="operatorId"
        :operators="operators"
        :load-error="loadError"
        mode="protected"
        :preferred="preferred"
        :hint="pinHint"
        :busy="busy"
        :pin-error="pinError"
        @submit="confirm"
        @close="open = false"
        @retry="reload"
      />
    </div>

    <template #footer>
      <template v-if="step === 1">
        <slot name="note" />
        <slot name="back" :busy="busy">
          <BaseButton variant="secondary" :disabled="busy" @click="open = false">Voltar</BaseButton>
        </slot>
        <slot name="continue" :busy="busy" :next="next">
          <BaseButton :trailing-icon="ArrowRight" :disabled="busy || continueDisabled">Continuar</BaseButton>
        </slot>
      </template>
      <template v-else-if="!deviceBlocked">
        <p class="mr-auto text-xs text-text-muted">{{ empty ? 'A consulta continua disponível.' : 'Os dados da etapa 1 são preservados.' }}</p>
        <BaseButton variant="secondary" :leading-icon="ArrowLeft" :disabled="busy" @click="step = 1">Voltar</BaseButton>
      </template>
    </template>
  </BaseDialog>
</template>
