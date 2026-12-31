<script setup lang="ts">
import { computed } from 'vue'

import { BaseDecimalInput, BaseField } from '@/shared/components'

import { manualRevenueSchema } from '../schemas/manual.schema'

/** The revenue of the period of a manual entry, optional (Sales 29 §8.1; Sales 37 §8.6). */
const model = defineModel<string | null>({ required: true })

const error = computed(() => manualRevenueSchema.safeParse(model.value).error?.issues[0]?.message)
</script>

<template>
  <section aria-label="Faturamento do período" data-part="revenue" class="flex flex-col gap-3 rounded-2xl border border-border bg-surface p-4 sm:flex-row sm:items-end sm:gap-6 sm:px-6 sm:py-5">
    <div class="sm:w-72 sm:shrink-0">
      <BaseField label="Faturamento do período (opcional)" :error="error">
        <BaseDecimalInput v-model="model" :places="2" fixed suffix="R$" :invalid="Boolean(error)" />
      </BaseField>
    </div>
    <p class="text-xs text-text-muted sm:pb-3.5">O total do caixa nos dias informados. Sem ele, o lançamento fica sem faturamento.</p>
  </section>
</template>
