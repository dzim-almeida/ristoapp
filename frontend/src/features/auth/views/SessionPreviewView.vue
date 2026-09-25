<script setup lang="ts">
// PROVISÓRIO (Spec 12 §8.5): home screen until the inventory one exists. It lets the
// whole flow be checked now: registration → login → F5 → logout. Remove it when the
// "home" route points to the inventory.
import { LogOut } from '@lucide/vue'
import { ref } from 'vue'

import { BaseButton, BaseCard, BrandLogo } from '@/shared/components'

import { useAuthStore } from '../store'
import type { Role } from '../types'

const ROLE_LABELS: Record<Role, string> = {
  admin: 'Administrador',
  stockist: 'Estoquista',
  cook: 'Cozinheiro',
}

const auth = useAuthStore()
const leaving = ref(false)

// The guard's watch takes the user to the login once the session is cleared
async function logout(): Promise<void> {
  leaving.value = true
  await auth.logout()
}
</script>

<template>
  <main class="flex min-h-dvh flex-col items-center justify-center gap-6 bg-background px-4">
    <BrandLogo size="lg" />
    <BaseCard class="w-full max-w-md">
      <h1 class="text-2xl leading-tight font-bold text-text">Sessão ativa</h1>
      <dl class="mt-5 grid grid-cols-[auto_1fr] gap-x-6 gap-y-3 text-sm">
        <dt class="text-text-muted">Usuário</dt>
        <dd class="font-semibold text-text">{{ auth.user?.name }}</dd>
        <dt class="text-text-muted">Restaurante</dt>
        <dd class="font-semibold text-text">{{ auth.company?.trade_name }}</dd>
        <dt class="text-text-muted">Perfil</dt>
        <dd class="font-semibold text-text">{{ auth.role ? ROLE_LABELS[auth.role] : '' }}</dd>
      </dl>
      <BaseButton class="mt-6" variant="secondary" block :loading="leaving" :leading-icon="LogOut" @click="logout">
        Sair
      </BaseButton>
    </BaseCard>
  </main>
</template>
