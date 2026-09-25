<script setup lang="ts">
import { BaseLink, BrandLogo } from '@/shared/components'
import AuthSplitLayout from '@/shared/layout/AuthSplitLayout.vue'

import AuthBrandPanel from '../components/AuthBrandPanel.vue'
import LoginForm from '../components/LoginForm.vue'
import { useLogin } from '../composables/useLogin'
import { LOGIN_STATS, SUPPORT_URL } from '../constants'

const { submit, isPending } = useLogin()
</script>

<template>
  <AuthSplitLayout>
    <template #aside>
      <AuthBrandPanel :stats="LOGIN_STATS" />
    </template>

    <div class="flex w-full max-w-md flex-col">
      <!-- Shown on both widths, as in the Figma (on desktop also in the panel) -->
      <BrandLogo size="lg" class="mb-6" />
      <h1 class="text-[28px] leading-tight font-bold text-text">Bem-vindo de volta!</h1>
      <p class="mt-1 mb-8 text-base text-text-muted">Acesse sua conta para gerenciar seu restaurante.</p>

      <LoginForm :submit="submit" :is-pending="isPending" />

      <p v-if="SUPPORT_URL" class="mt-8 text-center text-xs text-text-muted">
        Precisa de suporte operacional prioritário?
        <BaseLink :href="SUPPORT_URL" variant="muted" size="sm">Fale com o suporte</BaseLink>
      </p>
    </div>
  </AuthSplitLayout>
</template>
