<script setup lang="ts">
// The lines of Minhas movimentações grouped by local day (B11), with the states of B10
// (Inventory 34 §11.2).
import { ArrowLeftRight } from '@lucide/vue'
import { computed } from 'vue'

import { BaseAlert, BaseAvatar, BaseButton, BaseSkeleton } from '@/shared/components'

import type { MyMovement } from '../types'
import { dayHeading, localDayKey, lossQuantityText, myMovementItemText } from '../utils'
import MyMovementActionsMenu, { type MyMovementAction } from './MyMovementActionsMenu.vue'
import MyMovementBadge from './MyMovementBadge.vue'

const {
  rows,
  loading = false,
  error = null,
  now,
  showActor = false,
  dayGroups = true,
  pinChecksAuthor = false,
  emptyTitle = 'Você não registrou nada nos últimos 7 dias.',
  emptyText = 'As suas leituras, devoluções e produções aparecem aqui.',
} = defineProps<{
  rows: MyMovement[]
  loading?: boolean
  /** The load failed. */
  error?: string | null
  now?: Date
  /** The "Quem" column of the device (Operational 10 §11.8): every cook's lines. */
  showActor?: boolean
  /** false: one table, no day headings (the 12 hours of the device, D9). */
  dayGroups?: boolean
  /** The device: the PIN tells the author of a loss, so its menu shows to anyone (§11.8). */
  pinChecksAuthor?: boolean
  emptyTitle?: string
  emptyText?: string
}>()

const emit = defineEmits<{ request: [action: MyMovementAction, row: MyMovement]; retry: [] }>()

/** The days in the order of the API (newest first), each with its lines. */
const groups = computed(() => {
  if (!dayGroups) return rows.length > 0 ? [{ key: 'all', heading: '', rows }] : []
  const days: { key: string; heading: string; rows: MyMovement[] }[] = []
  for (const row of rows) {
    const key = localDayKey(row.occurred_at)
    let day = days.find((candidate) => candidate.key === key)
    if (!day) {
      day = { key, heading: dayHeading(row.occurred_at, now), rows: [] }
      days.push(day)
    }
    day.rows.push(row)
  }
  return days
})

const TIME = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit' })
const time = (iso: string) => TIME.format(new Date(iso))
</script>

<template>
  <div data-part="my-movements" class="flex flex-col gap-6">
    <div v-if="loading" data-part="loading" class="flex flex-col gap-3" aria-busy="true">
      <BaseSkeleton v-for="line in 4" :key="line" shape="block" height="h-12" />
    </div>

    <BaseAlert v-else-if="error" tone="danger" title="Não foi possível carregar as movimentações." live>
      {{ error }}
      <template #actions>
        <BaseButton variant="secondary" size="sm" @click="emit('retry')">Tentar de novo</BaseButton>
      </template>
    </BaseAlert>

    <div
      v-else-if="rows.length === 0"
      data-part="empty"
      class="flex flex-col items-center gap-2 rounded-2xl border border-dashed border-border-strong px-6 py-12 text-center"
    >
      <ArrowLeftRight class="size-6 text-text-muted" aria-hidden="true" />
      <p class="font-semibold text-text">{{ emptyTitle }}</p>
      <p class="text-sm text-text-muted">{{ emptyText }}</p>
    </div>

    <section
      v-for="day in groups"
      v-else
      :key="day.key"
      :data-part="dayGroups ? 'day-group' : 'movements-group'"
      :aria-label="day.heading || 'Movimentações'"
      class="flex flex-col gap-2"
    >
      <h2 v-if="dayGroups" class="text-sm font-semibold text-text">{{ day.heading }}</h2>
      <div class="relative overflow-x-auto rounded-2xl border border-border/90 bg-surface shadow-field">
        <table class="w-full border-collapse text-sm">
          <caption class="sr-only">{{ dayGroups ? `Movimentações de ${day.heading}` : 'Movimentações das últimas 12 horas' }}</caption>
          <thead>
            <tr class="bg-surface-muted text-2xs font-semibold tracking-wider whitespace-nowrap text-text-muted uppercase">
              <th scope="col" class="px-4 py-3 text-left">Hora</th>
              <th scope="col" class="px-4 py-3 text-left">{{ showActor ? 'O que foi feito' : 'O que fiz' }}</th>
              <th scope="col" class="px-4 py-3 text-left">Item</th>
              <th scope="col" class="px-4 py-3 text-right">Quantidade</th>
              <th v-if="showActor" scope="col" class="px-4 py-3 text-left">Quem</th>
              <th scope="col" class="px-4 py-3 text-right"><span class="sr-only">Ações</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in day.rows" :key="row.id" data-part="my-movement-row" class="border-t border-divider">
              <td class="px-4 py-3 whitespace-nowrap text-text-body tabular-nums">{{ time(row.occurred_at) }}</td>
              <td class="px-4 py-3"><MyMovementBadge :kind="row.kind" /></td>
              <td class="px-4 py-3">
                <p class="font-semibold text-text">{{ myMovementItemText(row).title }}</p>
                <p v-if="myMovementItemText(row).detail" data-part="item-detail" class="text-xs text-text-muted">
                  {{ myMovementItemText(row).detail }}
                </p>
              </td>
              <td class="px-4 py-3 text-right whitespace-nowrap text-text tabular-nums">{{ lossQuantityText({ quantity: row.quantity, unit: row.item.unit }) }}</td>
              <td v-if="showActor" data-part="actor" class="px-4 py-3">
                <span class="flex items-center gap-2 whitespace-nowrap text-text-body">
                  <BaseAvatar :name="row.actor_name" size="sm" />
                  {{ row.actor_name }}
                </span>
              </td>
              <td class="px-4 py-3 text-right">
                <MyMovementActionsMenu :row="row" :pin-checks-author="pinChecksAuthor" @request="(action, current) => emit('request', action, current)" />
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>
