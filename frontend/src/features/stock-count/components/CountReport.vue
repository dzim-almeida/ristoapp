<script setup lang="ts">
// The tab "Contagem" of the count report (Stock-Count 67): what this count alone tells the owner. Each block
// reads its own query, so one that fails does not take the others down. No cause, sales or person.
import { computed } from 'vue'

import { useExecution } from '../composables/useExecution'
import { usePreviousCounts } from '../composables/usePreviousCounts'
import { useResultItems } from '../composables/useResult'
import { useResultSummary } from '../composables/useResultSummary'
import type { CountReport } from '../schemas/report.schema'
import PartialCountNotice from './PartialCountNotice.vue'
import ReportAccuracyBlock from './ReportAccuracyBlock.vue'
import ReportBlock from './ReportBlock.vue'
import ReportConsumptionBlock from './ReportConsumptionBlock.vue'
import ReportConsumptionTable from './ReportConsumptionTable.vue'
import ReportDifferencesBlock from './ReportDifferencesBlock.vue'
import ReportGroupsBlock from './ReportGroupsBlock.vue'
import ResultSummaryCards from './ResultSummaryCards.vue'

const { executionId, report } = defineProps<{
  executionId: string
  /** Null when the report failed: only its block says so. */
  report: CountReport | null
}>()
const emit = defineEmits<{ retryReport: [] }>()

const id = computed(() => executionId)
const enabled = computed(() => executionId !== '')
const summary = useResultSummary(id, enabled)
const result = useResultItems(id, 'all', enabled)
const detail = useExecution(computed(() => executionId || null))
const execution = computed(() => detail.data.value ?? null)
const previous = usePreviousCounts(execution)

const items = computed(() => result.data.value ?? [])
const historyFailed = computed(() => detail.isLoadingError.value || previous.isLoadingError.value)

function retryHistory(): void {
  // The previous counts wait for the detail: with it back, they load by themselves
  if (detail.isLoadingError.value) void detail.refetch()
  else void previous.refetch()
}
</script>

<template>
  <div data-part="count-report" class="flex flex-col gap-6">
    <ReportBlock v-if="summary.isLoadingError.value" data-part="report-summary-error" title="Resumo da contagem" error @retry="summary.refetch()" />
    <ResultSummaryCards v-else :summary="summary.data.value ?? null" :loading="summary.isPending.value" />
    <ReportDifferencesBlock :items="items" :loading="result.isPending.value" :error="result.isLoadingError.value" @retry="result.refetch()" />
    <ReportGroupsBlock :items="items" :loading="result.isPending.value" :error="result.isLoadingError.value" @retry="result.refetch()" />
    <ReportConsumptionBlock :items="report?.items ?? []" :error="report === null" @retry="emit('retryReport')" />
    <ReportAccuracyBlock
      :execution="execution"
      :previous="previous.data.value ?? []"
      :loading="previous.isPending.value"
      :error="historyFailed"
      @retry="retryHistory"
    />
    <!-- A count that closes no cycle has no tab "Ciclo": its consumption by item stays here (G02n) -->
    <template v-if="report?.cycle_status === 'not_a_closing'">
      <PartialCountNotice v-if="report.completeness === 'partial'" :items="report.items.length" />
      <ReportConsumptionTable :items="report.items" :cycle="null" />
    </template>
  </div>
</template>
