<script setup lang="ts">
import { FileText } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton, BaseCard, BaseLink, BaseSectionHeader, BaseSkeleton, BaseTable, type TableColumn } from '@/shared/components'
import { toApiError } from '@/shared/api/errors'

import { useMyAccount } from '../composables/useMyAccount'
import { PRIVACY_URL, TERMS_URL } from '../constants'
import { formatDateTime } from '../utils'

// Termos e Privacidade (Auth 23 §4.4): one acceptance for both documents (decision 34)
const account = useMyAccount()
const loadError = computed(() => (account.error.value ? toApiError(account.error.value).message : null))

const terms = computed(() => account.data.value?.terms ?? null)
const accepted = computed(() => Boolean(terms.value?.version && terms.value.accepted_at))

const COLUMNS: TableColumn[] = [
  { key: 'name', label: 'Documento' },
  { key: 'version', label: 'Versão aceita' },
  { key: 'acceptedAt', label: 'Data e hora do aceite' },
  { key: 'action', label: 'Ações', hideLabel: true, align: 'end' },
]

const documents = computed(() => [
  { name: 'Termos de Uso', url: TERMS_URL },
  { name: 'Política de Privacidade', url: PRIVACY_URL },
])
</script>

<template>
  <div class="flex flex-col gap-6">
    <BaseSkeleton v-if="account.isPending.value" class="h-56 w-full" />
    <BaseAlert v-else-if="loadError" tone="danger" live>
      {{ loadError }}
      <template #actions><BaseButton variant="secondary" size="sm" @click="account.refetch()">Tentar de novo</BaseButton></template>
    </BaseAlert>

    <BaseCard v-else>
      <div class="flex flex-col gap-5">
        <BaseSectionHeader title="Documentos aceitos" description="Versão e data em que você aceitou os documentos." :icon="FileText" />
        <BaseAlert v-if="!accepted" tone="warning" data-part="no-acceptance">Não encontramos o registro do seu aceite.</BaseAlert>

        <BaseTable :columns="COLUMNS" :rows="documents" :row-key="(row) => row.name" caption="Documentos aceitos">
          <template #cell-name="{ row }"><span data-part="document" class="font-semibold text-text">{{ row.name }}</span></template>
          <template #cell-version>{{ accepted ? terms!.version : '—' }}</template>
          <template #cell-acceptedAt>{{ accepted ? formatDateTime(terms!.accepted_at!) : '—' }}</template>
          <template #cell-action="{ row }">
            <BaseLink v-if="row.url" :href="row.url" external :aria-label="`Consultar ${row.name}`">Consultar</BaseLink>
          </template>
        </BaseTable>

        <p class="text-xs text-text-muted">Os dois documentos foram aceitos juntos, na mesma versão.</p>
      </div>
    </BaseCard>
  </div>
</template>
