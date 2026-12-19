<script setup lang="ts">
import { CircleCheck, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseButton } from '@/shared/components'

const { changeCount, saving = null, saved = false, hasLines = false } = defineProps<{
  changeCount: number
  /** The action in progress: the clicked button shows the spinner and the three are disabled. */
  saving?: 'save' | 'place' | 'discard' | null
  /** The draft exists on the server. */
  saved?: boolean
  hasLines?: boolean
}>()

const emit = defineEmits<{ discard: []; save: []; place: [] }>()

const text = computed(() => {
  if (changeCount > 0) return 'Alterações não salvas'
  return saved ? 'Nenhuma alteração para salvar' : 'Ainda não salva'
})
const busy = computed(() => saving !== null)
</script>

<template>
  <!-- At the end of the content; sticks to the bottom of the window while the page is taller (SupplierSaveBar) -->
  <div class="sticky bottom-4 z-10 rounded-2xl border border-border/90 bg-surface p-4 shadow-popover">
    <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <BaseButton
        variant="ghost"
        size="sm"
        class="w-full sm:w-auto"
        :leading-icon="Trash2"
        :disabled="busy"
        :loading="saving === 'discard'"
        @click="emit('discard')"
      >
        {{ saved ? 'Descartar rascunho' : 'Descartar' }}
      </BaseButton>
      <p class="text-sm text-text-body" aria-live="polite">{{ text }}</p>
      <div class="flex flex-col-reverse gap-3 sm:flex-row">
        <BaseButton
          variant="secondary"
          size="sm"
          class="w-full sm:w-auto"
          :disabled="busy || (saved && changeCount === 0)"
          :loading="saving === 'save'"
          @click="emit('save')"
        >
          Salvar rascunho
        </BaseButton>
        <BaseButton
          size="sm"
          class="w-full sm:w-auto"
          :leading-icon="CircleCheck"
          :disabled="busy || !hasLines"
          :loading="saving === 'place'"
          @click="emit('place')"
        >
          Fazer compra
        </BaseButton>
      </div>
    </div>
  </div>
</template>
