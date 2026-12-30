<script setup lang="ts">
import { computed } from 'vue'

import { BaseConfirmDialog } from '@/shared/components'

const { message } = defineProps<{
  /** "{nome} foi salva com o código {code}." and, for a sub-recipe, the stock sentence. */
  message: string
}>()

const model = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ another: []; view: [] }>()

// The dialog closes itself on "Ver ficha" (and Esc): the form is done, on to the recipe
const open = computed({
  get: () => model.value,
  set: (value) => {
    model.value = value
    if (!value) emit('view')
  },
})

function another(): void {
  model.value = false
  emit('another')
}
</script>

<template>
  <!-- After the registration (decision 6): register another or see it (Tech-spec 38 §5) -->
  <BaseConfirmDialog
    v-model:open="open"
    title="Ficha técnica cadastrada"
    confirm-label="Cadastrar outra"
    cancel-label="Ver ficha"
    tone="neutral"
    @confirm="another"
  >
    <p>{{ message }}</p>
  </BaseConfirmDialog>
</template>
