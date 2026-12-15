<script setup lang="ts">
import { Lock, UserX } from '@lucide/vue'
import { computed, nextTick, ref, watch } from 'vue'

import type { ApiError } from '@/shared/api/errors'
import type { Operator, OperatorIdentity } from '@/shared/api/operators'
import { usePinErrors } from '@/shared/composables/usePinErrors'

import BaseAlert from '../BaseAlert/BaseAlert.vue'
import BaseButton from '../BaseButton/BaseButton.vue'
import BaseEmptyState from '../BaseEmptyState/BaseEmptyState.vue'
import BaseSkeleton from '../BaseSkeleton/BaseSkeleton.vue'
import OperatorGrid from '../OperatorGrid/OperatorGrid.vue'
import OperatorStrip from '../OperatorStrip/OperatorStrip.vue'
import type { OperatorOption } from '../OperatorStrip/types'
import PinInput from '../PinInput/PinInput.vue'
import PinPad from '../PinPad/PinPad.vue'

const {
  operators,
  loadError = null,
  mode,
  preferred = null,
  hint,
  busy = false,
  pinError = null,
  closeLabel = 'Voltar à produção',
  blockedNote = 'A consulta de produções continua disponível.',
} = defineProps<{
  /** The cooks frozen at the opening of the dialog (LIFO); null while they load. */
  operators: Operator[] | null
  loadError?: string | null
  /** declared: the name only; protected: the name and the PIN (decision 43). */
  mode: 'declared' | 'protected'
  /** Marked from the start and always in the strip: who opened the order (decision 47). */
  preferred?: string | null
  /** The line under the strip ("Ao completar o PIN, a conclusão é gravada."). */
  hint: string
  busy?: boolean
  /** The refusal of the last attempt (INVALID_PIN, OPERATOR_BLOCKED, DEVICE_BLOCKED...). */
  pinError?: ApiError | null
  /** The way out of the blocked device (screen 14): each screen names where it goes back to. */
  closeLabel?: string
  /** The line under the blocked device alert. */
  blockedNote?: string
}>()

/** The chosen cook: kept by the dialog while it is open (decision 50). */
const operatorId = defineModel<string | null>({ default: null })
const emit = defineEmits<{ submit: [identity: OperatorIdentity]; close: []; retry: [] }>()

const pin = ref('')
const showGrid = ref(false)
const errors = usePinErrors()
const pinInput = ref<InstanceType<typeof PinInput>>()

// The opener comes marked when nobody was chosen yet
watch(
  () => [operators, preferred] as const,
  ([list]) => {
    if (operatorId.value === null && preferred && list?.some((operator) => operator.id === preferred)) operatorId.value = preferred
  },
  { immediate: true },
)

watch(
  () => pinError,
  (error) => {
    if (!error) return
    errors.apply(error, operatorId.value)
    // A wrong PIN clears the digits; the cook tries again (screen 12)
    pin.value = ''
    if (error.code === 'INVALID_PIN') void nextTick(() => pinInput.value?.focus())
  },
)

const nameOf = (id: string | null) => operators?.find((operator) => operator.id === id)?.name ?? ''

const options = computed<OperatorOption[]>(() =>
  (operators ?? []).map((operator) => {
    const blocked = errors.isBlocked(operator.id)
    return { ...operator, disabled: blocked, hint: blocked ? `bloqueado, ${errors.countdownOf(operator.id)}` : undefined }
  }),
)

/** The first three of the LIFO order, with the opener and the chosen one always in, in their order. */
const strip = computed<OperatorOption[]>(() => {
  const all = options.value
  const first = all.slice(0, 3).map((option) => option.id)
  const pinned = [...new Set([preferred, operatorId.value])].filter(
    (id): id is string => id !== null && !first.includes(id) && all.some((option) => option.id === id),
  )
  const kept = new Set([...first.slice(0, 3 - pinned.length), ...pinned])
  return all.filter((option) => kept.has(option.id))
})

const selectedBlocked = computed(() => errors.isBlocked(operatorId.value))
const padDisabled = computed(() => busy || operatorId.value === null || selectedBlocked.value)

function choose(id: string | null): void {
  if (id === operatorId.value) return
  operatorId.value = id
  pin.value = ''
  errors.clearAttempt()
}

watch(operatorId, (id, previous) => {
  if (id === previous || id === null) return
  showGrid.value = false
  // Declared: tapping the name goes on (screen 25). Protected: the PIN of the chosen cook
  if (mode === 'declared') emit('submit', { operator_id: id })
  else void nextTick(() => pinInput.value?.focus())
})

function send(value: string): void {
  if (padDisabled.value || operatorId.value === null || value.length !== 4) return
  emit('submit', { operator_id: operatorId.value, pin: value })
}

const pinLine = computed(() => {
  if (errors.invalidMessage.value) return errors.invalidMessage.value
  if (operatorId.value && errors.lastBlocked.value && errors.lastBlocked.value !== operatorId.value) {
    return `Digite o PIN de ${nameOf(operatorId.value)}.`
  }
  return hint
})

defineExpose({
  /** The dialog shows the screen of the blocked device (screen 14) or of no cook (screen 27). */
  deviceBlocked: errors.deviceBlocked,
  empty: computed(() => operators !== null && operators.length === 0),
})
</script>

<template>
  <div data-part="operator-step" class="flex flex-col gap-4">
    <!-- Screen 14: no names and no pad while the device is blocked -->
    <template v-if="errors.deviceBlocked.value">
      <BaseAlert data-part="device-blocked" tone="danger" :icon="Lock" live>
        As confirmações ficam indisponíveis por {{ errors.deviceCountdown.value }}. O administrador foi avisado.
      </BaseAlert>
      <p class="text-sm text-text-muted">{{ blockedNote }}</p>
      <BaseButton variant="secondary" class="self-start" @click="emit('close')">{{ closeLabel }}</BaseButton>
    </template>

    <BaseAlert v-else-if="loadError" tone="danger" live>
      <p>{{ loadError }}</p>
      <BaseButton variant="secondary" size="sm" class="mt-2" @click="emit('retry')">Tentar novamente</BaseButton>
    </BaseAlert>

    <div v-else-if="operators === null" class="grid grid-cols-2 gap-3 sm:grid-cols-4" aria-busy="true" aria-label="Carregando cozinheiros">
      <BaseSkeleton v-for="index in 4" :key="index" class="h-14 rounded-xl" />
    </div>

    <!-- Screen 27 -->
    <BaseEmptyState
      v-else-if="operators.length === 0"
      data-part="no-operators"
      :icon="UserX"
      title="Nenhum cozinheiro com PIN"
      description="Cada cozinheiro define o PIN em Minha conta › Meu PIN, no próprio celular ou computador."
      as="h3"
    />

    <OperatorGrid v-else-if="showGrid" :model-value="operatorId" :options="options" @update:model-value="choose" @back="showGrid = false" />

    <template v-else>
      <BaseAlert v-if="errors.lastBlocked.value" data-part="operator-blocked" tone="warning" live>
        {{ nameOf(errors.lastBlocked.value) }} está bloqueado. Tente de novo em {{ errors.countdownOf(errors.lastBlocked.value) }}, ou
        escolha outro responsável.
      </BaseAlert>
      <BaseAlert v-else-if="errors.message.value" tone="danger" live>{{ errors.message.value }}</BaseAlert>

      <OperatorStrip :model-value="operatorId" :options="strip" @update:model-value="choose" @more="showGrid = true" />

      <template v-if="mode === 'protected'">
        <div class="flex flex-col items-center gap-3">
          <PinInput
            ref="pinInput"
            v-model="pin"
            :label="operatorId ? `PIN de ${nameOf(operatorId)}` : 'PIN'"
            :error="errors.invalidMessage.value !== null"
            :disabled="padDisabled"
            on-screen-pad
            @complete="send"
          />
          <p data-part="pin-line" class="text-center text-sm" :class="errors.invalidMessage.value ? 'text-danger-text' : 'text-text-muted'" aria-live="polite">
            {{ pinLine }}
          </p>
        </div>
        <PinPad
          :disabled="padDisabled"
          class="mx-auto w-full max-w-xs"
          @digit="pin = (pin + $event).slice(0, 4)"
          @backspace="pin = pin.slice(0, -1)"
          @clear="pin = ''"
        />
      </template>
      <p v-else class="text-sm text-text-muted">{{ hint }}</p>
    </template>
  </div>
</template>
