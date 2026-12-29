<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { BaseLink, BrandLogo } from '@/shared/components'
import AuthSplitLayout from '@/shared/layout/AuthSplitLayout.vue'

import AuthBrandPanel from '../components/AuthBrandPanel.vue'
import PasswordResetCodeForm from '../components/PasswordResetCodeForm.vue'
import PasswordResetEmailForm from '../components/PasswordResetEmailForm.vue'
import PasswordResetPasswordForm from '../components/PasswordResetPasswordForm.vue'
import { usePasswordReset } from '../composables/usePasswordReset'
import { LOGIN_STATS, SUPPORT_URL } from '../constants'

const router = useRouter()
const reset = usePasswordReset()
const { step, email, codeMinutes } = reset

// One title and text per step; the e-mail is shown in bold, never as HTML
const heading = computed(
  () =>
    ({
      email: 'Recuperar senha',
      code: 'Digite o código',
      password: 'Crie uma nova senha',
    })[step.value],
)
</script>

<template>
  <!-- Same layout and panel as the login: the user feels the same flow (team agreement, decision 25) -->
  <AuthSplitLayout>
    <template #aside>
      <AuthBrandPanel :stats="LOGIN_STATS" />
    </template>

    <div class="flex w-full max-w-md flex-col">
      <BrandLogo size="lg" class="mb-6" />
      <h1 class="text-[28px] leading-tight font-bold text-text">{{ heading }}</h1>
      <p v-if="step === 'email'" class="mt-1 mb-8 text-base text-text-muted">
        Informe o e-mail da sua conta. Se ele for de um administrador, enviaremos um código para você criar uma nova senha.
      </p>
      <p v-else-if="step === 'code'" class="mt-1 mb-8 text-base text-text-muted">
        Se <strong class="font-semibold text-text">{{ email }}</strong> for de um administrador, enviamos um código de 6 números.
        Ele vale por {{ codeMinutes }} minutos.
      </p>
      <p v-else class="mt-1 mb-8 text-base text-text-muted">
        Escolha a nova senha de <strong class="font-semibold text-text">{{ email }}</strong>. Depois, entre com ela.
      </p>

      <PasswordResetEmailForm
        v-if="step === 'email'"
        :initial-email="email"
        :notice="reset.notice.value"
        :is-pending="reset.isPending.value"
        :submit="reset.requestCode"
        @back="router.push({ name: 'login' })"
      />
      <PasswordResetCodeForm
        v-else-if="step === 'code'"
        :resent="reset.resent.value"
        :resend-in="reset.resendIn.value"
        :is-pending="reset.isPending.value"
        :submit="reset.verifyCode"
        :resend="reset.resendCode"
        @use-another-email="reset.useAnotherEmail"
      />
      <PasswordResetPasswordForm
        v-else
        :email="email"
        :expires-soon="reset.expiresSoon.value"
        :is-pending="reset.isPending.value"
        :submit="reset.confirm"
        @back="reset.restart"
      />

      <p v-if="SUPPORT_URL" class="mt-8 text-center text-xs text-text-muted">
        Precisa de suporte operacional prioritário?
        <BaseLink :href="SUPPORT_URL" variant="muted" size="sm">Fale com o suporte</BaseLink>
      </p>
    </div>
  </AuthSplitLayout>
</template>
