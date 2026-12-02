<script setup lang="ts">
import { computed } from 'vue'

import { BaseAlert, BaseButton, BaseConfirmDialog } from '@/shared/components'
import { toApiError } from '@/shared/api/errors'

import SessionList from '../components/SessionList.vue'
import { useMySessions } from '../composables/useMySessions'

// Sessões Ativas (Auth 23 §4.3); the title comes from the settings layout (NAV-03)
const { sessions, pending, error, notice, busy, ask, cancel, confirm } = useMySessions()

const loadError = computed(() => (sessions.error.value ? toApiError(sessions.error.value).message : null))
const confirmOpen = computed({
  get: () => pending.value !== null,
  set: (value) => {
    if (!value) cancel()
  },
})
</script>

<template>
  <div class="flex flex-col gap-6">
    <BaseAlert v-if="notice" tone="success" live>{{ notice }}</BaseAlert>
    <BaseAlert v-if="error" tone="danger" live>{{ error }}</BaseAlert>
    <BaseAlert v-if="loadError" tone="danger" live>
      {{ loadError }}
      <template #actions><BaseButton variant="secondary" size="sm" @click="sessions.refetch()">Tentar de novo</BaseButton></template>
    </BaseAlert>

    <SessionList
      v-else
      :sessions="sessions.data.value ?? []"
      :loading="sessions.isPending.value"
      :busy="busy"
      @end="ask({ kind: 'one', session: $event })"
      @end-others="ask({ kind: 'others' })"
    />

    <!-- Texts of the dialogs sessao-um and sessao-todas (Figma 1292:15505, 1292:15567) -->
    <BaseConfirmDialog
      v-model:open="confirmOpen"
      :title="pending?.kind === 'others' ? 'Encerrar todas as demais sessões?' : 'Encerrar sessão remota?'"
      :confirm-label="pending?.kind === 'others' ? 'Encerrar demais sessões' : 'Encerrar sessão'"
      tone="danger"
      :loading="busy"
      @confirm="confirm"
    >
      <div class="flex flex-col gap-2" data-part="confirm-body">
        <template v-if="pending?.kind === 'one'">
          <p class="font-semibold text-text">{{ pending.session.device_label }}</p>
          <p>O dispositivo perderá o acesso a esta conta.</p>
          <p>A sessão neste dispositivo será mantida.</p>
          <p>Para voltar a acessar o RistoApp, esse dispositivo precisará entrar novamente.</p>
        </template>
        <template v-else>
          <p>A sessão neste dispositivo será mantida.</p>
          <p>Os outros dispositivos precisarão entrar novamente.</p>
        </template>
      </div>
    </BaseConfirmDialog>
  </div>
</template>
