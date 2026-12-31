<script setup lang="ts">
// "Confirmar" or "Corrigir o dia de vendas" (Stock-Count 61 §8.3; sales decision 210): no "are you sure?",
// the day comes filled and in sight (D2).
import { CalendarCheck } from '@lucide/vue'
import { computed, ref, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDialog } from '@/shared/components'

import type { SalesDay } from '../schemas/execution-detail.schema'
import { initialSalesDay } from '../utils'
import SalesDayField from './SalesDayField.vue'

const { salesDay, pending = false, error = null, dayError = null } = defineProps<{
  salesDay: SalesDay
  pending?: boolean
  /** A failure of the action. */
  error?: string | null
  /** The refusal of the day, shown in the field. */
  dayError?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{ confirm: [day: string] }>()

const day = ref<string | null>(null)
watch(open, (isOpen) => isOpen && (day.value = initialSalesDay(salesDay)), { immediate: true })
const title = computed(() => (salesDay.confirmed ? 'Corrigir o dia de vendas' : 'Confirmar o dia de vendas'))
</script>

<template>
  <BaseDialog v-model:open="open" :title="title" description="O CMV em R$ não muda. Muda só o faturamento comparado com ele." :icon="CalendarCheck">
    <div class="flex flex-col gap-4">
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
      <SalesDayField v-model="day" :sales-day="salesDay" :error="dayError" :disabled="pending" />
    </div>
    <template #footer>
      <BaseButton variant="secondary" :disabled="pending" @click="open = false">Cancelar</BaseButton>
      <BaseButton :loading="pending" :disabled="day === null" @click="day !== null && emit('confirm', day)">Salvar</BaseButton>
    </template>
  </BaseDialog>
</template>
