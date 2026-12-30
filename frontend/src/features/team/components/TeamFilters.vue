<script setup lang="ts">
import { Search } from '@lucide/vue'

import { BaseFilterBar, BaseInput, BaseSelect } from '@/shared/components'

import type { MemberRole, MemberStatus } from '../types'
import { ROLE_OPTIONS, STATUS_OPTIONS } from './role-presentation'

const { role, status } = defineProps<{
  role: MemberRole | null
  status: MemberStatus | null
}>()

const searchText = defineModel<string>('searchText', { required: true })

const emit = defineEmits<{
  applySearch: []
  'update:role': [role: MemberRole | null]
  'update:status': [status: MemberStatus | null]
}>()
</script>

<template>
  <BaseFilterBar>
    <!-- Measures of the Figma toolbar (225:179): 20 px padding, 12 px gaps. The chosen
         filters stand out in place of the old "Filtro ativo" badge (user) -->
    <template #search>
      <BaseInput
        v-model="searchText"
        type="search"
        :leading-icon="Search"
        maxlength="100"
        placeholder="Buscar por nome ou e-mail..."
        aria-label="Buscar colaborador"
        clearable
        clear-label="Limpar busca"
        @keydown.enter.prevent="emit('applySearch')"
        @clear="emit('applySearch')"
      />
    </template>
    <BaseSelect
      :model-value="role"
      :options="ROLE_OPTIONS"
      label="Filtrar por cargo"
      :highlighted="role !== null"
      class="md:w-44"
      @update:model-value="emit('update:role', $event as MemberRole | null)"
    />
    <BaseSelect
      :model-value="status"
      :options="STATUS_OPTIONS"
      label="Filtrar por situação"
      :highlighted="status !== null"
      class="md:w-52"
      @update:model-value="emit('update:status', $event as MemberStatus | null)"
    />
  </BaseFilterBar>
</template>
