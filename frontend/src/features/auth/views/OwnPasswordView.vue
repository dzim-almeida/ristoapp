<script setup lang="ts">
import { LockKeyhole } from '@lucide/vue'

import { BaseAlert, BaseCard, BaseIconTile } from '@/shared/components'

import OwnPasswordForm from '../components/OwnPasswordForm.vue'
import { useOwnPasswordChange } from '../composables/useOwnPasswordChange'
import { useAuthStore } from '../store'

const auth = useAuthStore()
const { submit, saved, isPending } = useOwnPasswordChange()
</script>

<template>
  <section aria-labelledby="own-password-title" class="mx-auto flex w-full max-w-xl flex-col gap-6">
    <header class="flex items-start gap-4">
      <BaseIconTile :icon="LockKeyhole" tone="brand" />
      <div>
        <h1 id="own-password-title" class="text-2xl font-bold tracking-tight text-text">Alterar senha</h1>
        <p class="mt-1 text-sm text-text-muted">
          Para trocar, confirme a senha atual. Depois de salvar, os outros aparelhos conectados à sua conta precisam entrar de novo.
        </p>
      </div>
    </header>

    <BaseAlert v-if="saved" tone="success" live>
      Senha alterada. As sessões em outros aparelhos foram encerradas.
    </BaseAlert>

    <BaseCard>
      <OwnPasswordForm :email="auth.user?.email ?? ''" :is-pending="isPending" :submit="submit" />
    </BaseCard>
  </section>
</template>
