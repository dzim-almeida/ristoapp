<script setup lang="ts">
import { Info, SlidersHorizontal } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseButton, BaseCard, BaseSectionHeader, BaseSkeleton } from '@/shared/components'
import { toApiError } from '@/shared/api/errors'

import NotificationPreferenceRow from '../components/NotificationPreferenceRow.vue'
import { NOTIFICATION_KINDS } from '../constants'
import { useNotificationPreferences } from '../composables/useNotificationPreferences'

// Configurações › Notificações (Settings 06 §4.1), admin and stockist (route roles)
const { preferences, rows, toggle, error } = useNotificationPreferences()
const loadError = computed(() => (preferences.error.value ? toApiError(preferences.error.value).message : null))
</script>

<template>
  <BaseCard>
    <div class="flex flex-col gap-5">
      <BaseSectionHeader
        title="Preferências individuais"
        description="Escolha os alertas permitidos para seu cargo. As preferências são pessoais."
        :icon="SlidersHorizontal"
      />

      <!-- The save error is announced; the switch is already back where it was -->
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>

      <div v-if="preferences.isPending.value" class="flex flex-col gap-3" data-part="loading">
        <BaseSkeleton v-for="index in 4" :key="index" class="h-16 w-full" />
      </div>
      <BaseAlert v-else-if="loadError" tone="danger" live>
        {{ loadError }}
        <template #actions><BaseButton variant="secondary" size="sm" @click="preferences.refetch()">Tentar de novo</BaseButton></template>
      </BaseAlert>
      <ul v-else class="flex flex-col gap-3">
        <li v-for="row in rows" :key="row.kind">
          <NotificationPreferenceRow
            :title="NOTIFICATION_KINDS[row.kind].title"
            :description="NOTIFICATION_KINDS[row.kind].description"
            :enabled="row.enabled"
            :mandatory="row.mandatory"
            :saving="row.saving"
            @toggle="(enabled) => toggle(row.kind, enabled)"
          />
        </li>
      </ul>

      <BaseAlert title="Onde os alertas aparecem" :icon="Info">
        Na Central de Notificações (sino no topo da tela). Push, e-mail e WhatsApp estão fora do MVP.
      </BaseAlert>
    </div>
  </BaseCard>
</template>
