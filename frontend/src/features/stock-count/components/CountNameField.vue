<script setup lang="ts">
import { BaseField, BaseInput } from '@/shared/components'

import { COUNT_NAME_MAX } from '../constants'

// The name of a new count (Stock-Count 55 §8.2): empty at every opening, no suggestion (decision 188).
defineProps<{ error?: string }>()

const name = defineModel<string>({ required: true })
</script>

<template>
  <div class="flex flex-col gap-1.5">
    <BaseField label="Nome da contagem" :error="error" required data-field="name">
      <BaseInput v-model="name" :maxlength="COUNT_NAME_MAX" placeholder="Ex.: Câmara fria — sexta" :invalid="Boolean(error)" />
    </BaseField>
    <p class="text-xs text-text-muted">Aparece na lista e em todas as telas da contagem. Até {{ COUNT_NAME_MAX }} caracteres.</p>
  </div>
</template>
