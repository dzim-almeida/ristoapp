<script setup lang="ts">
import { Info, Layers, Package } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseIconTile, BaseSegmentedControl } from '@/shared/components'

import type { RoutineFormGroup, RoutinePreview } from '../types'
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

const SCOPES = [
  { value: 'all', label: 'Todos os insumos' },
  { value: 'groups', label: 'Grupos' },
]
const scope = computed({
  get: () => (allItems.value ? 'all' : 'groups'),
  set: (value: string) => (allItems.value = value === 'all'),
})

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
        <p class="mt-0.5 text-sm text-text-muted">Todos os insumos, ou só os grupos escolhidos.</p>
      </div>
    </div>

    <!-- Compact and in the brand tone, as the L01 -->
    <BaseSegmentedControl v-model="scope" :options="SCOPES" legend="O que contar" tone="brand" class="w-fit" :disabled="disabled" />

    <template v-if="allItems">
      <!-- Over 1,000 the routine still saves: only the start is refused (D3) -->
      <BaseAlert v-if="preview?.too_large" data-part="all-items-total" tone="neutral" :icon="Info">
        Hoje são {{ count(preview.unique_item_count) }} insumos. Acima de 1.000 a contagem não inicia: use grupos, em mais de uma rotina.
      </BaseAlert>
      <!-- The informative box of the schedule preview (ScheduleFields): BaseAlert has no info tone -->
      <p
        v-else
        data-part="all-items-total"
        class="flex items-start gap-2 rounded-xl border border-info-border bg-info-soft px-4 py-3 text-sm text-info"
        aria-live="polite"
      >
        <Package class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        <span v-if="preview">
          {{ count(preview.unique_item_count) }} insumos hoje: os ativos e os inativos que ainda têm saldo. Um insumo novo entra sozinho na
          próxima contagem.
        </span>
        <span v-else-if="scheduleIncomplete">Preencha a frequência para ver quantos insumos entram hoje.</span>
        <span v-else>Calculando…</span>
      </p>
      <p data-part="all-items-caption" class="text-sm text-text-muted">
        É a contagem completa: com ela nas duas pontas da semana, o CMV fecha. A composição é calculada ao iniciar cada contagem.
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
