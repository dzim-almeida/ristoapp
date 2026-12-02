<script setup lang="ts">
import { ShieldCheck } from '@lucide/vue'

import { BaseBadge, BaseCard, BaseSectionHeader } from '@/shared/components'

import { ROLE_LABELS } from '../constants'
import type { MyAccount } from '../types'
import { formatJoinedAt } from '../utils'

defineProps<{ account: MyAccount }>()
</script>

<template>
  <BaseCard>
    <div class="flex flex-col gap-5">
      <BaseSectionHeader
        title="Vínculo com o restaurante"
        description="Dados de acesso definidos pela equipe administrativa."
        :icon="ShieldCheck"
      />
      <!-- Read only: the admin changes them in Equipe -->
      <dl class="grid gap-5 sm:grid-cols-2">
        <div class="flex flex-col gap-1">
          <dt class="text-xs font-semibold tracking-wide text-text-body uppercase">Cargo</dt>
          <dd data-part="role" class="text-sm text-text">{{ ROLE_LABELS[account.role] }}</dd>
        </div>
        <div class="flex flex-col gap-1">
          <dt class="text-xs font-semibold tracking-wide text-text-body uppercase">Vínculo</dt>
          <dd data-part="company" class="text-sm text-text">{{ account.company.display_name }}</dd>
        </div>
        <div class="flex flex-col gap-1">
          <dt class="text-xs font-semibold tracking-wide text-text-body uppercase">Data de entrada</dt>
          <dd data-part="joined" class="text-sm text-text">{{ formatJoinedAt(account.joined_at) }}</dd>
        </div>
        <div class="flex flex-col items-start gap-1">
          <dt class="text-xs font-semibold tracking-wide text-text-body uppercase">Status</dt>
          <!-- Whoever reaches this page is active (Auth 20 D2) -->
          <dd><BaseBadge tone="success" dot>Ativo</BaseBadge></dd>
        </div>
      </dl>
    </div>
  </BaseCard>
</template>
