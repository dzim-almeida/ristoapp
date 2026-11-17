<script setup lang="ts">
import { KeyRound } from '@lucide/vue'
import { computed, onScopeDispose, ref, watch } from 'vue'

import { BaseButton, BaseDialog } from '@/shared/components'

import type { PairingCode } from '../types'
import { formatCountdown, formatPairingCode } from '../utils'

const { code, deviceName, pending = false } = defineProps<{
  /** Shown once, only while the dialog is open (decision 4). */
  code: PairingCode | null
  deviceName: string
  pending?: boolean
}>()

const emit = defineEmits<{ close: []; regenerate: [] }>()

const now = ref(Date.now())
let timer: ReturnType<typeof setInterval> | undefined

function stop(): void {
  clearInterval(timer)
  timer = undefined
}

// One tick per second while a code is shown; a new code restarts the count
watch(
  () => code,
  (current) => {
    stop()
    now.value = Date.now()
    if (current) timer = setInterval(() => (now.value = Date.now()), 1000)
  },
  { immediate: true },
)
onScopeDispose(stop)

const secondsLeft = computed(() => (code ? (new Date(code.expires_at).getTime() - now.value) / 1000 : 0))
const expired = computed(() => code !== null && secondsLeft.value <= 0)
const formatted = computed(() => (code ? formatPairingCode(code.code) : ''))
// Spaced characters: a screen reader spells the code
const spoken = computed(() => (code ? [...code.code].join(' ') : ''))

watch(expired, (isExpired) => {
  if (isExpired) stop()
})

const open = computed({
  get: () => code !== null,
  set: (value) => {
    if (!value) emit('close')
  },
})
</script>

<template>
  <BaseDialog v-model:open="open" title="Código de pareamento" :icon="KeyRound" icon-tone="brand" size="md">
    <p class="text-sm text-text-body">
      No aparelho, abra <span class="font-semibold text-text">/dispositivo</span> e digite o código para parear
      <span class="font-semibold text-text">{{ deviceName }}</span>. Ele vale por 10 minutos e para um único uso.
    </p>
    <div
      class="flex flex-col items-center gap-2 rounded-xl border p-6"
      :class="expired ? 'border-border bg-surface-muted' : 'border-white/10 bg-secret'"
    >
      <p
        class="font-mono text-4xl font-bold tracking-widest select-all"
        :class="expired ? 'text-text-muted line-through' : 'text-secret-text'"
        :aria-label="spoken"
      >
        {{ formatted }}
      </p>
      <p class="text-sm font-medium" :class="expired ? 'text-danger-text' : 'text-white/70'" aria-live="polite">
        <template v-if="expired">Código expirado</template>
        <template v-else>Expira em <span class="tabular-nums">{{ formatCountdown(secondsLeft) }}</span></template>
      </p>
    </div>
    <template #footer>
      <BaseButton v-if="expired" variant="secondary" size="sm" :loading="pending" @click="emit('regenerate')">
        Gerar outro código
      </BaseButton>
      <BaseButton size="sm" @click="emit('close')">Concluir</BaseButton>
    </template>
  </BaseDialog>
</template>
