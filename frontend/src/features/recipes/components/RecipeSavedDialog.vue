<script setup lang="ts">
import { computed } from 'vue'

import { BaseConfirmDialog } from '@/shared/components'

const { message } = defineProps<{
  /** "{nome} foi salva com o código {code}." and, for a sub-recipe, the stock sentence. */
  message: string
}>()

const model = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ another: []; back: [] }>()

// The dialog closes itself on "Voltar para Fichas Técnicas" (and Esc): that is going back
const open = computed({
  get: () => model.value,
  set: (value) => {
    model.value = value
    if (!value) emit('back')
  },
})

function another(): void {
  model.value = false
  emit('another')
}
</script>

<template>
  <!-- After the registration (decision 6): register another or go back to the dashboard -->
  <BaseConfirmDialog
    v-model:open="open"
    title="Ficha técnica cadastrada"
    confirm-label="Cadastrar outra"
    cancel-label="Voltar para Fichas Técnicas"
    tone="neutral"
    @confirm="another"
  >
    <p>{{ message }}</p>
  </BaseConfirmDialog>
</template>
