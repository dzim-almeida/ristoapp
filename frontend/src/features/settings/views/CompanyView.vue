<script setup lang="ts">
import { computed, ref } from 'vue'

import { BaseAlert, BaseButton, BaseSkeleton } from '@/shared/components'
import { toApiError } from '@/shared/api/errors'

import ChangeHistoryDialog from '../components/ChangeHistoryDialog.vue'
import CompanyForm from '../components/CompanyForm.vue'
import { useCompany } from '../composables/useCompany'

// Dados da Empresa (Settings 05 §4.3), admin only (route roles)
const { company, save, notice, pending } = useCompany()
const historyOpen = ref(false)
const loadError = computed(() => (company.error.value ? toApiError(company.error.value).message : null))
</script>

<template>
  <div class="flex flex-col gap-6">
    <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>
    <BaseSkeleton v-if="company.isPending.value" class="h-96 w-full" />
    <BaseAlert v-else-if="loadError" tone="danger" live>
      {{ loadError }}
      <template #actions><BaseButton variant="secondary" size="sm" @click="company.refetch()">Tentar de novo</BaseButton></template>
    </BaseAlert>
    <template v-else-if="company.data.value">
      <CompanyForm :company="company.data.value" :pending="pending" :submit="save" @history="historyOpen = true" />
      <ChangeHistoryDialog v-model:open="historyOpen" kind="company" :restaurant="company.data.value.display_name" />
    </template>
  </div>
</template>
