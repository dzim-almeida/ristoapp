<script setup lang="ts">
import { CalendarOff } from '@lucide/vue'
import { computed, ref, useTemplateRef, watch } from 'vue'

import { BaseAlert, BaseButton, BaseDateRangePicker, BaseDialog, BaseField, BaseSkeleton, type DateRange } from '@/shared/components'

import { useClosedDays } from '../composables/useClosedDays'
import { CLOSED_DAYS_FAILED, CLOSED_DAYS_LIMIT, CLOSED_DAYS_MARK_MAX } from '../constants'
import { addDays, focusWhenFree, formatDay, formatWeekday } from '../utils'

/** The days without sales: the list of the last year, marking and unmarking (Sales 29 §8.4). */
const open = defineModel<boolean>('open', { required: true })

/** A range to mark, when the dialog opens from the missing days or a link (Sales 41 §8.2). */
const { initialRange = null } = defineProps<{ initialRange?: DateRange | null }>()

const emit = defineEmits<{ marked: [range: { start: string; end: string }] }>()

const { today, query, saving, fieldError, saveError, mark, unmark, reset } = useClosedDays(open)

const empty: DateRange = { start: null, end: null }
const range = ref<DateRange>(empty)
/** The range asked for was longer than one marking takes. */
const limited = ref(false)
const newestFirst = computed(() => [...(query.data.value ?? [])].reverse())

function choose(next: DateRange): void {
  range.value = next
  limited.value = false
  reset()
}

const form = useTemplateRef<HTMLFormElement>('form')
async function save(): Promise<void> {
  const { start, end } = range.value
  if (!start || !end) return
  if (!(await mark(start, end))) return
  range.value = empty
  emit('marked', { start, end })
  // The button is off without a range: the focus goes back to the field, for another one
  focusWhenFree(() => form.value?.querySelector<HTMLElement>('button'))
}

watch(
  open,
  (isOpen) => {
    limited.value = false
    if (!isOpen) {
      range.value = empty
      reset()
      return
    }
    const { start, end } = initialRange ?? empty
    if (!start || !end) return
    const last = addDays(start, CLOSED_DAYS_MARK_MAX - 1)
    limited.value = end > last
    range.value = { start, end: limited.value ? last : end }
  },
  { immediate: true },
)
</script>

<template>
  <BaseDialog
    v-model:open="open"
    title="Dias sem vendas"
    description="Marque os dias em que o restaurante não vendeu. Eles contam como lançados, com faturamento zero."
    :icon="CalendarOff"
    icon-tone="neutral"
    size="md"
  >
    <form ref="form" class="flex flex-col gap-3 sm:flex-row sm:items-start" novalidate @submit.prevent="save">
      <div class="min-w-0 flex-1">
        <BaseField label="Dia ou período" :error="fieldError ?? undefined">
          <BaseDateRangePicker
            :model-value="range"
            :max="today"
            placeholder="Escolha o dia ou o período"
            :invalid="Boolean(fieldError)"
            @update:model-value="choose"
          />
        </BaseField>
      </div>
      <!-- Aligned with the field, under its label -->
      <BaseButton type="submit" class="sm:mt-6" :disabled="!range.start || !range.end" :loading="saving">Marcar</BaseButton>
    </form>
    <p v-if="limited" data-part="limit" role="status" class="text-xs text-text-muted">{{ CLOSED_DAYS_LIMIT }}</p>
    <BaseAlert v-if="saveError" tone="danger" live data-part="save-error">{{ saveError }}</BaseAlert>

    <div v-if="query.isPending.value" role="status" aria-label="Carregando os dias sem vendas" class="flex flex-col gap-3">
      <BaseSkeleton width="w-full" height="h-10" />
      <BaseSkeleton width="w-full" height="h-10" />
    </div>
    <BaseAlert v-else-if="query.isError.value" tone="danger" live data-part="load-error">
      <p>{{ CLOSED_DAYS_FAILED }}</p>
      <BaseButton variant="secondary" size="sm" class="mt-2" @click="query.refetch()">Tentar novamente</BaseButton>
    </BaseAlert>
    <p v-else-if="newestFirst.length === 0" data-part="empty" class="text-sm text-text-muted">
      Nenhum dia marcado nos últimos 12 meses.
    </p>
    <ul v-else class="max-h-72 divide-y divide-divider overflow-y-auto">
      <li v-for="marked in newestFirst" :key="marked.day" class="flex items-center justify-between gap-3 py-3">
        <div class="min-w-0">
          <p class="text-sm font-semibold text-text">{{ formatWeekday(marked.day) }} {{ formatDay(marked.day) }}</p>
          <p class="truncate text-xs text-text-muted">Marcado por {{ marked.created_by_name }}</p>
        </div>
        <!-- No confirmation: marking again undoes a slip -->
        <BaseButton
          variant="secondary"
          size="sm"
          :aria-label="`Desmarcar ${formatDay(marked.day)}`"
          :disabled="saving"
          @click="unmark(marked.day)"
        >
          Desmarcar
        </BaseButton>
      </li>
    </ul>
  </BaseDialog>
</template>
