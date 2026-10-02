<script setup lang="ts">
import { House, ShieldX } from '@lucide/vue'
import { useRouter } from 'vue-router'

import { BaseButton, BaseCard, BaseIconTile, BrandLogo } from '@/shared/components'
import { HOME_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

const router = useRouter()
</script>

<template>
  <main class="flex min-h-dvh flex-col items-center justify-center gap-6 bg-background px-4">
    <BrandLogo size="lg" />
    <BaseCard class="w-full max-w-md">
      <div class="flex flex-col items-center gap-4 text-center">
        <BaseIconTile :icon="ShieldX" />
        <h1 class="text-2xl leading-tight font-bold text-text">Acesso negado</h1>
        <p class="text-sm text-text-muted">
          Seu perfil não tem permissão para acessar esta página. Se precisar desse acesso, fale com o
          administrador do restaurante.
        </p>
        <BaseButton :leading-icon="House" @click="router.push({ name: HOME_ROUTE_NAME })">
          Voltar ao início
        </BaseButton>
      </div>
    </BaseCard>
  </main>
</template>
