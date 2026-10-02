<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseBadge, BaseInput, BaseSelect } from '@/shared/components'

import type { MemberRole, MemberStatus } from '../types'
import { membersNoun } from '../utils'
import { ROLE_OPTIONS, STATUS_OPTIONS } from './role-presentation'

const { role, status, total, active } = defineProps<{
  role: MemberRole | null
  status: MemberStatus | null
  /** meta.total_items; null while the first page loads. */
  total: number | null
  /** Some filter (search, role or status) is on. */
  active: boolean
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:role': [role: MemberRole | null]
  'update:status': [status: MemberStatus | null]
}>()
</script>

<template>
  <div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
    <!-- Measures of the Figma toolbar (225:179): 20 px padding, 12 px gaps. The search is
         wider than in the Figma, so the "Filtro ativo" badge fits beside the text (user) -->
    <div class="flex flex-col gap-3 md:max-w-[800px] md:flex-1 md:flex-row md:items-center">
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        maxlength="100"
        placeholder="Buscar por nome ou e-mail..."
        aria-label="Buscar colaborador"
        trailing-space="wide"
        class="md:min-w-0 md:flex-1"
        @keydown.enter.prevent="emit('applySearch')"
      >
        <template v-if="active" #trailing>
          <BaseBadge tone="brand" size="sm" class="mr-2.5">Filtro ativo</BaseBadge>
        </template>
      </BaseInput>
      <BaseSelect
        :model-value="role"
        :options="ROLE_OPTIONS"
        label="Filtrar por cargo"
        class="md:w-44"
        @update:model-value="emit('update:role', $event as MemberRole | null)"
      />
      <BaseSelect
        :model-value="status"
        :options="STATUS_OPTIONS"
        label="Filtrar por status"
        class="md:w-52"
        @update:model-value="emit('update:status', $event as MemberStatus | null)"
      />
    </div>
    <!-- Screen readers hear how many results the search found -->
    <p data-part="count" class="text-xs text-text-muted md:text-right" aria-live="polite">
      <template v-if="total !== null">Exibindo <strong class="font-bold text-text">{{ total }}</strong> {{ membersNoun(total) }}</template>
    </p>
  </div>
</template>
