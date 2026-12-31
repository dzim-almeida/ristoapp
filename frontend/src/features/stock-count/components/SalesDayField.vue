<script setup lang="ts">
// "Último dia de vendas incluído" (Stock-Count 61 §8.1; sales decisions 205 to 208): the few days the API
// accepts, in a list, so no invalid day can be chosen.
import { TriangleAlert } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseField, BaseSelect } from '@/shared/components'

import type { SalesDay } from '../schemas/execution-detail.schema'
import { salesDayOptions } from '../utils'

const { salesDay, laterLabel = null, error = null, disabled = false } = defineProps<{
  salesDay: SalesDay
  /** The last option, which confirms no day ("Confirmar depois"); without it a day is required. */
  laterLabel?: string | null
  error?: string | null
  disabled?: boolean
}>()

const model = defineModel<string | null>({ required: true })

const options = computed(() => [...salesDayOptions(salesDay), ...(laterLabel ? [{ value: null, label: laterLabel }] : [])])
</script>

<template>
  <div data-part="sales-day" class="flex flex-col gap-2">
    <BaseAlert v-if="salesDay.spans_days" data-part="spans-days" tone="warning" :icon="TriangleAlert">
      As medições atravessaram mais de um dia. Confira qual foi o último dia de vendas antes da contagem.
    </BaseAlert>
    <BaseField label="Último dia de vendas incluído" :error="error ?? undefined">
      <BaseSelect v-model="model" :options="options" placeholder="Escolha o dia" :disabled="disabled" />
    </BaseField>
    <p class="text-xs text-text-muted">As vendas até este dia já tinham saído do estoque quando você contou. Contou antes de abrir? É o dia anterior.</p>
  </div>
</template>
