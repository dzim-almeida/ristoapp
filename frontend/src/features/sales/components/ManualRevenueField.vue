<script setup lang="ts">
import { computed, useId } from 'vue'

import { BaseDecimalInput, BaseField } from '@/shared/components'

import { manualRevenueSchema } from '../schemas/manual.schema'

/** The total sold in the period of a manual entry, optional (Sales 29 §8.1). */
const model = defineModel<string | null>({ required: true })

const titleId = useId()
const error = computed(() => manualRevenueSchema.safeParse(model.value).error?.issues[0]?.message)
</script>

<template>
  <section :aria-labelledby="titleId" data-part="revenue" class="flex flex-col gap-4 rounded-2xl border border-border bg-surface p-6">
    <div>
      <h2 :id="titleId" class="text-sm font-bold text-text">Valor total vendido (opcional)</h2>
      <p class="text-xs text-text-muted">
        O total do caixa no período informado. Sem ele, o CMV % das contagens desses dias não aparece. O consumo esperado continua
        valendo.
      </p>
    </div>
    <div class="sm:w-64">
      <BaseField label="Total do período" :error="error">
        <BaseDecimalInput v-model="model" :places="2" fixed suffix="R$" :invalid="Boolean(error)" />
      </BaseField>
    </div>
  </section>
</template>
