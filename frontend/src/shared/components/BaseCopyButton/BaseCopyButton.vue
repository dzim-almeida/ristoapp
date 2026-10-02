<script setup lang="ts">
import { Check, CircleAlert, Copy } from '@lucide/vue'
import { computed, onScopeDispose, ref } from 'vue'

export type CopyButtonVariant = 'secondary' | 'on-dark'

const {
  value,
  label = 'Copiar',
  copiedLabel = 'Copiado!',
  variant = 'secondary',
} = defineProps<{
  /** Text to copy. Kept only in this prop: never stored nor logged. */
  value: string
  label?: string
  copiedLabel?: string
  /** on-dark: light border and white text, over a dark panel (UI-04 §10.8). */
  variant?: CopyButtonVariant
}>()

const emit = defineEmits<{
  copied: []
  /** The Clipboard API failed or does not exist: whoever uses it guides a manual copy. */
  error: []
}>()

const COPIED_MS = 2000
const FAILED_MS = 3000
const FAILED_LABEL = 'Não foi possível copiar'

const state = ref<'idle' | 'copied' | 'failed'>('idle')
let timer: ReturnType<typeof setTimeout> | undefined

function settle(next: 'copied' | 'failed', ms: number): void {
  clearTimeout(timer)
  state.value = next
  timer = setTimeout(() => (state.value = 'idle'), ms)
}

async function copy(): Promise<void> {
  try {
    if (!navigator.clipboard?.writeText) throw new Error('Clipboard API unavailable')
    await navigator.clipboard.writeText(value)
    settle('copied', COPIED_MS)
    emit('copied')
  } catch {
    // Never fake a success: the value stays on screen for a manual copy
    settle('failed', FAILED_MS)
    emit('error')
  }
}

onScopeDispose(() => clearTimeout(timer))

const text = computed(() => ({ idle: label, copied: copiedLabel, failed: FAILED_LABEL })[state.value])
const icon = computed(() => ({ idle: Copy, copied: Check, failed: CircleAlert })[state.value])

const variants: Record<CopyButtonVariant, string> = {
  secondary: 'border-border bg-surface text-text hover:bg-surface-muted focus-visible:ring-focus-ring',
  'on-dark': 'border-white/20 bg-white/5 text-white hover:bg-white/10 focus-visible:ring-white/30',
}
</script>

<template>
  <div class="inline-flex">
    <button
      type="button"
      :class="[
        'inline-flex h-9 shrink-0 items-center gap-2 rounded-lg border px-4 text-xs font-semibold transition-colors',
        'focus-visible:ring-4 focus-visible:outline-none motion-reduce:transition-none',
        variants[variant],
      ]"
      @click="copy"
    >
      <component :is="icon" class="size-4 shrink-0" aria-hidden="true" />
      <span>{{ text }}</span>
    </button>
    <!-- Visible confirmation is not enough for screen readers (decision 26 of the team agreement) -->
    <span class="sr-only" aria-live="polite">{{ state === 'copied' ? 'Copiado' : state === 'failed' ? FAILED_LABEL : '' }}</span>
  </div>
</template>
