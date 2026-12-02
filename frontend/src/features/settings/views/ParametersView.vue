<script setup lang="ts">
import { CircleAlert, Info } from '@lucide/vue'
import { computed, ref } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseAlert, BaseButton, BaseSkeleton } from '@/shared/components'
import { toApiError } from '@/shared/api/errors'

import ChangeHistoryDialog from '../components/ChangeHistoryDialog.vue'
import ParametersForm from '../components/ParametersForm.vue'
import { useParameters } from '../composables/useParameters'

// Parâmetros Operacionais (Settings 05 §4.4), admin only (route roles)
const auth = useAuthStore()
const { parameters, save, notice, pending } = useParameters()
const historyOpen = ref(false)
const loadError = computed(() => (parameters.error.value ? toApiError(parameters.error.value).message : null))
</script>

<template>
  <div class="flex flex-col gap-6">
    <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>
    <BaseSkeleton v-if="parameters.isPending.value" class="h-96 w-full" />
    <BaseAlert v-else-if="loadError" tone="danger" live>
      {{ loadError }}
      <template #actions><BaseButton variant="secondary" size="sm" @click="parameters.refetch()">Tentar de novo</BaseButton></template>
    </BaseAlert>
    <template v-else-if="parameters.data.value">
      <BaseAlert v-if="!parameters.data.value.confirmed" tone="neutral" title="Confirme os parâmetros do restaurante" :icon="Info" data-part="confirm-notice">
        Estes são os valores que o RistoApp usa hoje. Revise e salve para confirmá-los; até lá, eles continuam valendo.
      </BaseAlert>
      <BaseAlert tone="warning" title="Cada registro usa a meta da sua época" :icon="CircleAlert">
        As metas ficam guardadas com a data de início. Indicadores antigos seguem a meta vigente na época, e o markup novo vale só para fichas novas.
      </BaseAlert>
      <ParametersForm :parameters="parameters.data.value" :pending="pending" :submit="save" @history="historyOpen = true" />
      <ChangeHistoryDialog v-model:open="historyOpen" kind="parameters" :restaurant="auth.company?.trade_name ?? ''" />
    </template>
  </div>
</template>
