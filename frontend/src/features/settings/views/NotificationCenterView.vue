<script setup lang="ts">
import { BellOff, Check, CircleCheck, SlidersHorizontal } from '@lucide/vue'
import { computed, watch } from 'vue'
import { RouterLink } from 'vue-router'

import {
  BaseAlert,
  BaseButton,
  BaseCard,
  BaseEmptyState,
  BasePagination,
  BaseSegmentedControl,
  BaseSkeleton,
  type SegmentedOption,
} from '@/shared/components'
import { toApiError } from '@/shared/api/errors'

import NotificationItem from '../components/NotificationItem.vue'
import { useNotificationActions } from '../composables/useNotificationActions'
import { useNotifications } from '../composables/useNotifications'
import { NOTIFICATIONS_PAGE_SIZE } from '../service'
import type { NotificationFilter } from '../types'

// Central de Notificações (Settings 06 §4.2), admin and stockist (route roles); opened by the bell
const { filter, page, list, summary, setFilter, setPage } = useNotifications()
const { markRead, markAll, busy, markingId, error: actionError } = useNotificationActions()

const counts = computed(() => summary.data.value)
const unread = computed(() => counts.value?.unread ?? 0)

/** "Todas · 3": the count only once the summary is known. */
const options = computed<SegmentedOption[]>(() => {
  const label = (text: string, count: number | undefined) => (count === undefined ? text : `${text} · ${count}`)
  return [
    { value: 'all', label: label('Todas', counts.value?.total) },
    { value: 'unread', label: label('Não lidas', counts.value?.unread) },
    { value: 'read', label: label('Lidas', counts.value?.read) },
  ]
})

const filterModel = computed({
  get: () => filter.value,
  set: (value: string) => void setFilter(value as NotificationFilter),
})

const items = computed(() => list.data.value?.items ?? [])
const loadError = computed(() => (list.error.value ? toApiError(list.error.value).message : null))

const EMPTY: Record<NotificationFilter, { title: string; description?: string }> = {
  all: { title: 'Nenhuma notificação por aqui', description: 'Os alertas de estoque e de validade aparecem nesta página.' },
  unread: { title: 'Você está em dia', description: 'Nenhuma notificação não lida.' },
  read: { title: 'Nenhuma notificação lida' },
}

// Marking the last items of the last page read empties it ("Não lidas"): go back to the last page left
watch(
  () => list.data.value,
  (data) => {
    const last = Math.max(data?.totalPages ?? 1, 1)
    if (data && page.value > last) void setPage(last)
  },
)
</script>

<template>
  <div class="flex flex-col gap-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <!-- The text gives way to the buttons; below ~20rem the buttons go under it -->
      <div class="flex max-w-xl min-w-0 flex-1 basis-80 flex-col gap-1">
        <h1 class="text-2xl font-bold tracking-tight text-text">Notificações</h1>
        <p class="text-sm text-text-body">Alertas operacionais do restaurante. Você vê apenas o que o seu cargo pode consultar.</p>
      </div>
      <div class="flex w-full flex-wrap gap-3 sm:w-auto sm:shrink-0">
        <RouterLink v-slot="{ navigate }" :to="{ name: 'preferencias-notificacao' }" custom>
          <BaseButton variant="secondary" :leading-icon="SlidersHorizontal" class="w-full sm:w-auto" @click="navigate">
            Preferências de notificação
          </BaseButton>
        </RouterLink>
        <BaseButton
          variant="secondary"
          :leading-icon="Check"
          :disabled="unread === 0"
          :loading="busy && markingId === null"
          class="w-full sm:w-auto"
          @click="markAll"
        >
          Marcar todas como lidas
        </BaseButton>
      </div>
    </header>

    <BaseAlert v-if="actionError" tone="danger" live>{{ actionError }}</BaseAlert>

    <BaseCard>
      <div class="flex flex-col gap-4">
        <BaseSegmentedControl v-model="filterModel" :options="options" legend="Filtrar notificações" tone="brand" wrap class="self-start" />

        <div v-if="list.isPending.value" class="flex flex-col gap-3" data-part="loading">
          <BaseSkeleton v-for="index in 3" :key="index" class="h-18 w-full" />
        </div>
        <BaseAlert v-else-if="loadError" tone="danger" live>
          {{ loadError }}
          <template #actions><BaseButton variant="secondary" size="sm" @click="list.refetch()">Tentar de novo</BaseButton></template>
        </BaseAlert>
        <BaseEmptyState
          v-else-if="items.length === 0"
          :title="EMPTY[filter].title"
          :description="EMPTY[filter].description"
          :icon="filter === 'unread' ? CircleCheck : BellOff"
        />
        <ul v-else class="flex flex-col gap-3">
          <li v-for="notification in items" :key="notification.id">
            <NotificationItem
              :notification="notification"
              :marking="markingId === notification.id"
              @mark-read="markRead(notification.id)"
            />
          </li>
        </ul>

        <BasePagination
          v-if="(list.data.value?.totalItems ?? 0) > NOTIFICATIONS_PAGE_SIZE"
          :page="page"
          :page-size="NOTIFICATIONS_PAGE_SIZE"
          :total="list.data.value?.totalItems ?? 0"
          label="Páginas de notificações"
          @update:page="setPage"
        />

        <p class="text-xs text-text-muted">Notificações lidas e não lidas ficam disponíveis por 90 dias.</p>
      </div>
    </BaseCard>
  </div>
</template>
