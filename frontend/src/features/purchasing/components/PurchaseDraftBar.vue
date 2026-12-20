<script setup lang="ts">
import { CircleCheck, Trash2 } from '@lucide/vue'
import { computed } from 'vue'

import { BaseActionBar, BaseButton } from '@/shared/components'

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
  <BaseActionBar label="Ações da compra">
    <template #start>
      <BaseButton
        variant="ghost"
        size="sm"
        :leading-icon="Trash2"
        :disabled="busy"
        :loading="saving === 'discard'"
        @click="emit('discard')"
      >
        {{ saved ? 'Descartar rascunho' : 'Descartar' }}
      </BaseButton>
    </template>
    <template #status>{{ text }}</template>
    <template #end>
      <BaseButton
        variant="secondary"
        size="sm"
        :disabled="busy || (saved && changeCount === 0)"
        :loading="saving === 'save'"
        @click="emit('save')"
      >
        Salvar rascunho
      </BaseButton>
      <BaseButton size="sm" :leading-icon="CircleCheck" :disabled="busy || !hasLines" :loading="saving === 'place'" @click="emit('place')">
        Fazer compra
      </BaseButton>
    </template>
  </BaseActionBar>
</template>
