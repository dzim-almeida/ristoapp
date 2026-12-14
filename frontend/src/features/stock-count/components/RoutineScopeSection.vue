<script setup lang="ts">
import { Layers } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseIconTile } from '@/shared/components'

import type { RoutineFormGroup, RoutinePreview } from '../types'
import CompleteCountNotice from './CompleteCountNotice.vue'
import CountKindCards, { type CountKind } from './CountKindCards.vue'
import RoutineGroupsSection from './RoutineGroupsSection.vue'

const {
  groups,
  preview,
  scheduleIncomplete = false,
  error,
  savedGroupCount = 0,
} = defineProps<{
  groups: RoutineFormGroup[]
  /** The preview of the server (§6.2); null while it is not there yet. */
  preview: RoutinePreview | null
  /** The schedule is incomplete: the server cannot be asked yet (no preview will come). */
  scheduleIncomplete?: boolean
  /** The error of the groups: the schema's or the server's. */
  error?: string
  /** The groups of the saved routine of groups: switching to all items drops them on save (D2). */
  savedGroupCount?: number
  disabled?: boolean
}>()

const allItems = defineModel<boolean>('allItems', { required: true })
const emit = defineEmits<{ remove: [id: string]; add: [] }>()

// "Completa" is `allItems`; "Parcial" is the routine of count groups, as before (Stock-Count 37 D4)
const kind = computed<CountKind>({
  get: () => (allItems.value ? 'complete' : 'partial'),
  set: (value) => (allItems.value = value === 'complete'),
})

/** The preview of the routine never refuses: with no group counting in the CMV it comes with 0 (Stock-Count 35 D4). */
const noCmvGroups = computed(() => preview !== null && !preview.too_large && preview.unique_item_count === 0)

const count = (n: number) => n.toLocaleString('pt-BR')
const groupsLeaving = computed(() =>
  savedGroupCount > 0 ? `${savedGroupCount === 1 ? 'O grupo sai' : `Os ${savedGroupCount} grupos saem`} desta rotina` : null,
)
</script>

<template>
  <section aria-labelledby="routine-scope-title" class="flex flex-col gap-4">
    <div class="flex items-start gap-3">
      <BaseIconTile :icon="Layers" size="sm" />
      <div>
        <h2 id="routine-scope-title" class="text-base font-semibold text-text">O que contar</h2>
        <p class="mt-0.5 text-sm text-text-muted">A contagem completa, ou só os grupos de contagem escolhidos.</p>
      </div>
    </div>

    <CountKindCards v-model="kind" :disabled="disabled" />

    <template v-if="allItems">
      <!-- Over 1,000 the routine still saves: only the start is refused (D3); with no CMV group it saves too, the start is refused -->
      <CompleteCountNotice
        data-part="all-items-total"
        :count="preview?.unique_item_count ?? null"
        :too-large="preview?.too_large ?? false"
        :no-cmv-groups="noCmvGroups"
        :loading="!preview && !scheduleIncomplete"
        :too-large-text="`Hoje são ${count(preview?.unique_item_count ?? 0)} insumos. Acima de 1.000 a contagem não inicia: use grupos, em mais de uma rotina.`"
        waiting-text="Preencha a frequência para ver quantos insumos entram hoje."
      />
      <p data-part="all-items-caption" class="text-sm text-text-muted">
        A composição é calculada ao iniciar cada contagem: um insumo novo de grupo do CMV entra sozinho.
      </p>
      <BaseAlert v-if="groupsLeaving" data-part="groups-leaving" tone="warning">{{ groupsLeaving }}</BaseAlert>
    </template>
    <RoutineGroupsSection
      v-else
      :groups="groups"
      :preview="preview"
      :error="error"
      :disabled="disabled"
      @remove="emit('remove', $event)"
      @add="emit('add')"
    />
  </section>
</template>
