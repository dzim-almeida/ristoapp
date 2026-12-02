<script setup lang="ts">
import { Bell, Check } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseIconTile } from '@/shared/components'

import { NOTIFICATION_KINDS } from '../constants'
import type { AppNotification } from '../types'
import { formatNotificationCreated, formatNotificationDue } from '../utils'

const props = defineProps<{
  notification: AppNotification
  /** Its "Marcar como lida" is on the way. */
  marking?: boolean
  now?: Date
}>()

const emit = defineEmits<{ markRead: [] }>()

const kind = computed(() => NOTIFICATION_KINDS[props.notification.kind])
const unread = computed(() => props.notification.read_at === null)

/** Lots: when the lot expires; stock: when the alert was created (Settings 06 §4.2). */
const when = computed(() => {
  const { due_at: dueAt, created_at: createdAt } = props.notification
  return dueAt ? formatNotificationDue(dueAt, props.now) : formatNotificationCreated(createdAt, props.now)
})
</script>

<template>
  <article
    data-part="notification"
    :class="[
      'flex flex-col gap-3 rounded-xl border border-border p-4 sm:flex-row sm:items-center',
      unread ? 'bg-surface' : 'bg-surface-muted',
    ]"
  >
    <div class="flex min-w-0 flex-1 items-center gap-3">
      <BaseIconTile :icon="kind.icon" :tone="kind.tileTone" look="soft" />
      <div class="flex min-w-0 flex-col gap-0.5">
        <h2 class="text-sm font-semibold text-text">{{ notification.title }}</h2>
        <p class="text-xs text-text-muted">{{ notification.detail }} · {{ when }}</p>
      </div>
    </div>
    <div class="flex flex-wrap items-center gap-2 sm:shrink-0 sm:justify-end">
      <!-- Icon and text: the state never depends on the color alone (RN-CFG-14–20) -->
      <BaseBadge :tone="kind.badgeTone" shape="pill" :icon="kind.icon">{{ kind.badge }}</BaseBadge>
      <BaseBadge shape="pill" :icon="unread ? Bell : Check">{{ unread ? 'Não lida' : 'Lida' }}</BaseBadge>
      <BaseButton v-if="unread" variant="ghost" size="sm" :loading="marking" @click="emit('markRead')">
        Marcar como lida
      </BaseButton>
    </div>
  </article>
</template>
