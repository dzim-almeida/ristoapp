<script setup lang="ts">
import { Save } from '@lucide/vue'

import { BaseActionBar, BaseButton } from '@/shared/components'

const { saveLabel, saving = false } = defineProps<{
  /** "Salvar Prato", "Salvar Produção" */
  saveLabel: string
  saving?: boolean
}>()

const emit = defineEmits<{ cancel: [] }>()
</script>

<template>
  <!-- Figma 398:940: "Cancelar" at the left, the save at the right; the bar sticks to the window (UI 18) -->
  <BaseActionBar label="Ações da ficha técnica">
    <template #start>
      <BaseButton variant="secondary" size="sm" :disabled="saving" @click="emit('cancel')">Cancelar</BaseButton>
    </template>
    <template #end>
      <!-- loading blocks a second click while saving -->
      <BaseButton type="submit" size="sm" :leading-icon="Save" :loading="saving">{{ saveLabel }}</BaseButton>
    </template>
  </BaseActionBar>
</template>
