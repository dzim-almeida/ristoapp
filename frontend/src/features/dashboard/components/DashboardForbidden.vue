<script setup lang="ts">
// Access denied of the dashboard (Dashboard 07 §7.6, frame S6): shown inside the layout, with the
// button to the home of the role of the session
import { Lock } from '@lucide/vue'
import { useRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseButton, BaseIconTile } from '@/shared/components'
import { homeRouteNameFor } from '@/shared/layout/MainLayout/navigation'

const router = useRouter()
const auth = useAuthStore()

const destination = {
  stockist: 'Ir para Estoque',
  cook: 'Ir para Produções',
} as Record<string, string>

function goHome() {
  router.push({ name: homeRouteNameFor(auth.role) })
}

const label = () => destination[auth.role ?? ''] ?? 'Ir para o início'
</script>

<template>
  <div class="mx-auto flex w-full max-w-xl flex-col items-center gap-4 rounded-2xl border border-border bg-surface p-8 text-center">
    <!-- Tone amber: BaseIconTile has no "danger" tone yet (divergence registered in the spec) -->
    <BaseIconTile :icon="Lock" tone="amber" size="md" />
    <h1 class="text-xl font-bold text-text">Você não tem acesso ao painel</h1>
    <p class="text-sm text-text-muted">
      O painel inicial mostra custos e estoque de toda a empresa e é exclusivo para administradores. Peça acesso a quem administra o
      restaurante ou continue pelo menu.
    </p>
    <BaseButton variant="primary" @click="goHome">{{ label() }}</BaseButton>
  </div>
</template>
