<script setup lang="ts">
import { BaseLink, BrandLogo } from '@/shared/components'
import AuthSplitLayout from '@/shared/layout/AuthSplitLayout.vue'

import AuthBrandPanel from '../components/AuthBrandPanel.vue'
import ChangePasswordForm from '../components/ChangePasswordForm.vue'
import { useChangePassword } from '../composables/useChangePassword'
import { LOGIN_STATS, SUPPORT_URL } from '../constants'

const { email, expiresSoon, submit, cancel, isPending } = useChangePassword()
</script>

<template>
  <!-- Same layout and panel as the login: the user feels the same flow (team agreement, decision 25) -->
  <AuthSplitLayout>
    <template #aside>
      <AuthBrandPanel :stats="LOGIN_STATS" />
    </template>

    <div class="flex w-full max-w-md flex-col">
      <BrandLogo size="lg" class="mb-6" />
      <h1 class="text-[28px] leading-tight font-bold text-text">Crie sua senha</h1>
      <p class="mt-1 mb-8 text-base text-text-muted">
        Por segurança, troque a senha provisória que você recebeu antes de entrar.
      </p>

      <ChangePasswordForm
        :email="email"
        :expires-soon="expiresSoon"
        :submit="submit"
        :cancel="cancel"
        :is-pending="isPending"
      />

      <p v-if="SUPPORT_URL" class="mt-8 text-center text-xs text-text-muted">
        Precisa de suporte operacional prioritário?
        <BaseLink :href="SUPPORT_URL" variant="muted" size="sm">Fale com o suporte</BaseLink>
      </p>
    </div>
  </AuthSplitLayout>
</template>
