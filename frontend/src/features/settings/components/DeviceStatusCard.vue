<script setup lang="ts">
import { Info, Link2, Monitor } from '@lucide/vue'
import { RouterLink } from 'vue-router'

import { BaseAlert, BaseBadge, BaseButton, BaseCard, BaseIconTile, BaseSectionHeader, BaseSkeleton } from '@/shared/components'

import type { DeviceStatusView } from '../composables/useDeviceStatus'

defineProps<{ device: DeviceStatusView }>()

const STATUS_LABELS = { active: 'Ativo', pending: 'Aguardando pareamento', revoked: 'Revogado' } as const
</script>

<template>
  <BaseCard>
    <div class="flex flex-col gap-5">
      <BaseSectionHeader title="Dispositivo operacional" description="Aparelho compartilhado da cozinha, cadastrado pelo administrador." :icon="Monitor" />

      <BaseSkeleton v-if="device.state === 'loading'" class="h-16 w-full" />
      <div v-else class="flex flex-col gap-3 rounded-xl border border-border bg-surface-muted px-4 py-3 sm:flex-row sm:items-center" data-part="device">
        <BaseIconTile :icon="Monitor" tone="neutral" look="soft" size="sm" />
        <template v-if="device.state === 'paired'">
          <p class="min-w-0 flex-1 text-sm font-semibold text-text">Pareado como {{ device.name }}</p>
          <BaseBadge :tone="device.status === 'active' ? 'success' : 'neutral'" class="self-start sm:self-auto">{{ STATUS_LABELS[device.status] }}</BaseBadge>
        </template>
        <template v-else>
          <div class="min-w-0 flex-1">
            <p class="text-sm font-semibold text-text">Este aparelho não é um dispositivo operacional</p>
            <p class="text-xs text-text-muted">Para usar como aparelho da cozinha, peça ao administrador um código de pareamento.</p>
          </div>
          <!-- BaseButton is always a <button>: RouterLink custom gives it the navigation -->
          <RouterLink v-slot="{ navigate }" to="/dispositivo/parear" custom>
            <BaseButton variant="secondary" size="sm" :leading-icon="Link2" class="self-start sm:self-auto" @click="navigate">
              Parear este aparelho
            </BaseButton>
          </RouterLink>
        </template>
      </div>

      <BaseAlert tone="neutral" title="Como funciona" :icon="Info">
        No aparelho pareado, os cozinheiros se identificam pelo nome e confirmam com PIN as ações que alteram o estoque. Nenhuma conta fica aberta nele.
      </BaseAlert>
    </div>
  </BaseCard>
</template>
