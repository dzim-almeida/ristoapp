<script setup lang="ts">
import { computed } from 'vue'

import { BaseAlert, BaseButton } from '@/shared/components'
import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import type { ValueQuestion } from '../types'

// "Per unit or the total?" (Sales 32 §8.1; decision 231). Two buttons and no suggested answer: a
// guess is what the question replaces (D2)
const {
  question,
  answering = null,
  error = null,
} = defineProps<{
  question: ValueQuestion
  /** The answer being read with the file: its button waits and the other one is off. */
  answering?: 'unit' | 'total' | null
  error?: string | null
}>()

defineEmits<{ answer: [meaning: 'unit' | 'total'] }>()

const sold = computed(() => {
  const quantity = formatDecimal(question.quantity, { maxPlaces: 3 })
  return `${quantity} ${quantity === '1' ? 'vendido' : 'vendidos'}`
})
const value = computed(() => formatDecimal(question.value, { minPlaces: 2, maxPlaces: 2 }))
const answers = computed(() => [
  { meaning: 'unit' as const, text: 'Se for o preço de cada unidade,', revenue: question.revenue_as_unit, label: 'É por unidade' },
  { meaning: 'total' as const, text: 'Se for o total vendido,', revenue: question.revenue_as_total, label: 'É o total' },
])
</script>

<template>
  <BaseAlert tone="warning" live :title="`A coluna “${question.column}” é o preço de cada unidade ou o total vendido?`">
    <p>Exemplo do arquivo: <strong>{{ question.name }}</strong>, {{ sold }}, com {{ value }} na coluna.</p>
    <ul class="mt-3 flex flex-col gap-3">
      <li v-for="answer in answers" :key="answer.meaning" class="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <span>{{ answer.text }} o faturamento do arquivo é <strong class="whitespace-nowrap">{{ formatMoney(answer.revenue) }}</strong>.</span>
        <BaseButton
          variant="secondary"
          size="sm"
          class="w-full shrink-0 sm:w-auto"
          :loading="answering === answer.meaning"
          :disabled="answering !== null && answering !== answer.meaning"
          @click="$emit('answer', answer.meaning)"
        >
          {{ answer.label }}
        </BaseButton>
      </li>
    </ul>
    <p class="mt-3 text-xs">Compare com o total do caixa. A resposta fica salva para os próximos arquivos.</p>
    <p v-if="error" data-part="answer-error" class="mt-2 font-semibold text-danger">{{ error }}</p>
  </BaseAlert>
</template>
