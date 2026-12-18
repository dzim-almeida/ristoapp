<script setup lang="ts">
import { Save } from '@lucide/vue'
import { computed } from 'vue'

import { BaseButton } from '@/shared/components'

const { changeCount, saving = false } = defineProps<{
  changeCount: number
  saving?: boolean
}>()

const emit = defineEmits<{ discard: []; save: [] }>()

const text = computed(() => {
  if (changeCount === 0) return 'Nenhuma alteração para salvar'
  return changeCount === 1 ? '1 alteração pendente' : `${changeCount} alterações pendentes`
})
const disabled = computed(() => changeCount === 0 || saving)
</script>

<template>
  <!-- Fixed at the bottom of the window while the page is taller than the screen (D5) -->
  <div class="sticky bottom-4 z-10 rounded-2xl border border-border/90 bg-surface p-4 shadow-popover">
    <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <p class="text-sm text-text-body" aria-live="polite">{{ text }}</p>
      <div class="flex flex-col-reverse gap-3 sm:flex-row">
        <BaseButton variant="secondary" size="sm" class="w-full sm:w-auto" :disabled="disabled" @click="emit('discard')">
          Descartar alterações
        </BaseButton>
        <BaseButton size="sm" class="w-full sm:w-auto" :leading-icon="Save" :disabled="disabled" :loading="saving" @click="emit('save')">
          Salvar alterações
        </BaseButton>
      </div>
    </div>
  </div>
</template>
