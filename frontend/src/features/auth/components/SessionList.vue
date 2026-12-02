<script setup lang="ts">
import { CircleCheck, LogOut, Monitor, Smartphone } from '@lucide/vue'
import { computed } from 'vue'

import { BaseBadge, BaseButton, BaseCard, BaseIconTile, BaseSectionHeader, BaseSkeleton } from '@/shared/components'

import type { MySession } from '../types'
import { formatLastActivity } from '../utils'

const props = defineProps<{
  sessions: MySession[]
  loading: boolean
  busy: boolean
  /** "Now" of the relative dates; tests pass a fixed one. */
  now?: Date
}>()

const emit = defineEmits<{
  end: [session: MySession]
  endOthers: []
}>()

// The current session first, then the most recent ones
const ordered = computed(() =>
  [...props.sessions].sort((a, b) =>
    a.is_current !== b.is_current ? (a.is_current ? -1 : 1) : b.last_activity_at.localeCompare(a.last_activity_at),
  ),
)
const hasOthers = computed(() => props.sessions.some((session) => !session.is_current))

/** A phone or tablet in the device label gets the phone icon. */
function iconOf(session: MySession) {
  return /celular|android|iphone|ipad|tablet|mobile/i.test(session.device_label) ? Smartphone : Monitor
}
</script>

<template>
  <BaseCard>
    <div class="flex flex-col gap-5">
      <BaseSectionHeader
        title="Dispositivos conectados"
        description="Encerre acessos que você não usa ou não reconhece."
        :icon="Monitor"
      />

      <div v-if="loading" class="flex flex-col gap-3" aria-busy="true">
        <BaseSkeleton v-for="index in 2" :key="index" class="h-16 w-full" />
      </div>

      <ul v-else class="flex flex-col gap-3" aria-label="Sessões ativas">
        <li
          v-for="session in ordered"
          :key="session.id"
          data-part="session"
          class="flex flex-col gap-3 rounded-xl border border-border bg-surface-muted px-4 py-3 sm:flex-row sm:items-center"
        >
          <div class="flex min-w-0 flex-1 items-center gap-3">
            <BaseIconTile :icon="iconOf(session)" tone="neutral" look="soft" size="sm" />
            <div class="min-w-0">
              <p class="truncate text-sm font-semibold text-text">{{ session.device_label }}</p>
              <p class="text-xs text-text-muted">Última atividade {{ formatLastActivity(session.last_activity_at, now) }}</p>
            </div>
          </div>
          <BaseBadge v-if="session.is_current" tone="success" class="self-start sm:self-auto">
            <CircleCheck class="size-3.5" aria-hidden="true" />
            Sessão atual
          </BaseBadge>
          <BaseButton
            v-else
            variant="secondary"
            size="sm"
            :leading-icon="LogOut"
            :disabled="busy"
            :aria-label="`Encerrar sessão remota: ${session.device_label}`"
            class="self-start sm:self-auto"
            @click="emit('end', session)"
          >
            Encerrar sessão remota
          </BaseButton>
        </li>
      </ul>

      <div class="flex justify-end">
        <BaseButton variant="secondary" :disabled="!hasOthers || busy || loading" class="w-full sm:w-auto" @click="emit('endOthers')">
          Encerrar todas as demais
        </BaseButton>
      </div>
    </div>
  </BaseCard>
</template>
