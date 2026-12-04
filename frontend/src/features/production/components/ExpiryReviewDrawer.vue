<script setup lang="ts">
import { ArrowRight, Check } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseAlert, BaseButton, BaseDrawer } from '@/shared/components'

import { useProductionApi } from '../composables/useProductionApi'
import { LOT_ROUTE_NAME } from '../route'
import type { ExpiryAlert } from '../types'
import { formatDateTime } from '../utils'

const { routeName } = useProductionApi()
const {
  alerts,
  busy = false,
  error = null,
} = defineProps<{
  alerts: ExpiryAlert[]
  busy?: boolean
  /** The refusal of the last "Marcar como visto". */
  error?: string | null
}>()

const open = defineModel<boolean>('open', { default: false })
// The page marks the alert (frontend rule §2)
const emit = defineEmits<{ seen: [useId: string] }>()
</script>

<template>
  <!-- M04: one card per lot whose printed expiry outlives the label of the correction -->
  <BaseDrawer
    v-model:open="open"
    title="Validade a revisar"
    description="A etiqueta lida na correção vence antes do lote. Confira a etiqueta impressa e marque como visto."
    side="right"
    width="lg"
    variant="panel"
  >
    <div class="flex flex-col gap-4">
      <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
      <ul class="flex flex-col gap-3">
        <li v-for="alert in alerts" :key="alert.use_id" data-part="expiry-alert" class="flex flex-col gap-3 rounded-xl border border-border p-4">
          <div>
            <h3 class="font-semibold text-text">{{ alert.lot.item_name }} · <span class="font-mono">{{ alert.lot.code }}</span></h3>
            <p class="text-xs text-text-muted">O lote vence {{ formatDateTime(alert.lot.expires_at) }}.</p>
          </div>
          <p class="text-sm text-text-body">
            A etiqueta {{ alert.label_item_name }} (<span class="font-mono">{{ alert.label_lot_code }}</span>) vence
            {{ formatDateTime(alert.label_expires_at) }}. Lida por {{ alert.actor_name }} em {{ formatDateTime(alert.created_at) }}.
          </p>
          <div class="flex flex-wrap items-center justify-between gap-3">
            <RouterLink
              data-part="alert-lot-link"
              :to="{ name: routeName(LOT_ROUTE_NAME), params: { lotId: alert.lot.id } }"
              class="inline-flex items-center gap-1 text-sm font-semibold text-primary hover:underline focus-visible:rounded-sm focus-visible:ring-4 focus-visible:ring-focus-ring focus-visible:outline-none"
            >
              Ver lote <ArrowRight class="size-4" aria-hidden="true" />
            </RouterLink>
            <BaseButton variant="secondary" size="sm" :leading-icon="Check" :disabled="busy" @click="emit('seen', alert.use_id)">
              Marcar como visto
            </BaseButton>
          </div>
        </li>
      </ul>
    </div>
  </BaseDrawer>
</template>
