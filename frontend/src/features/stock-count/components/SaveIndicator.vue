<script setup lang="ts">
import { CircleAlert, CircleCheck, LoaderCircle } from '@lucide/vue'
import { computed } from 'vue'

import type { SaveIndicatorState } from '../composables/useSaveTracker'
import { instantTime } from '../utils'

const { state, savedAt = null, errorText = 'Erro ao salvar' } = defineProps<{
  state: SaveIndicatorState
  savedAt?: string | null
  errorText?: string
}>()

const text = computed(() => {
  if (state === 'saving') return 'Salvando…'
  if (state === 'error') return errorText
  if (state === 'saved' && savedAt) return `Salvo às ${instantTime(savedAt)}`
  return ''
})
</script>

<template>
  <!-- Polite: the save of every keystroke must not interrupt a screen reader -->
  <p data-part="save-indicator" role="status" aria-live="polite" class="inline-flex items-center gap-1.5 text-xs font-medium">
    <template v-if="text">
      <LoaderCircle v-if="state === 'saving'" class="size-3.5 animate-spin text-text-muted motion-reduce:animate-none" aria-hidden="true" />
      <CircleAlert v-else-if="state === 'error'" class="size-3.5 text-danger-text" aria-hidden="true" />
      <CircleCheck v-else class="size-3.5 text-success-text" aria-hidden="true" />
      <span :class="state === 'error' ? 'text-danger-text' : state === 'saving' ? 'text-text-muted' : 'text-success-text'">{{ text }}</span>
    </template>
  </p>
</template>
