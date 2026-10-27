<script setup lang="ts">
import { Save } from '@lucide/vue'

import { BaseButton } from '@/shared/components'

const { saveLabel, saving = false } = defineProps<{
  /** "Salvar Prato", "Salvar Sub-receita" */
  saveLabel: string
  saving?: boolean
}>()

const emit = defineEmits<{ cancel: [] }>()
</script>

<template>
  <!-- Figma 398:940: "Cancelar" at the left, the save at the right -->
  <footer class="flex flex-col-reverse gap-3 border-t border-divider pt-6 sm:flex-row sm:justify-between">
    <BaseButton variant="secondary" :disabled="saving" @click="emit('cancel')">Cancelar</BaseButton>
    <!-- loading blocks a second click while saving -->
    <BaseButton type="submit" :leading-icon="Save" :loading="saving">{{ saveLabel }}</BaseButton>
  </footer>
</template>
