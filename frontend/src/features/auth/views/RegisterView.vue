<script setup lang="ts">
import { ArrowRight } from '@lucide/vue'

import { BaseLink } from '@/shared/components'
import PublicLayout from '@/shared/layout/PublicLayout.vue'

import RegisterForm from '../components/RegisterForm.vue'
import { useRegister } from '../composables/useRegister'

const { submit, isPending } = useRegister()
</script>

<template>
  <PublicLayout>
    <template #header-actions>
      <p class="flex items-center gap-2 text-caption">
        <!-- Below 640 px only the link remains, so the bar fits -->
        <span class="hidden text-text-muted sm:inline">Já gerencia um restaurante?</span>
        <BaseLink :to="{ name: 'login' }" size="sm" class="inline-flex items-center gap-1">
          Fazer login <ArrowRight class="size-3" aria-hidden="true" />
        </BaseLink>
      </p>
    </template>

    <h1 id="register-title" class="text-[28px] leading-tight font-bold text-text">
      Comece sua jornada digital
    </h1>
    <p class="mt-1 mb-6 text-base text-text-muted">
      Configure sua conta administrativa e ative o ambiente do seu restaurante.
    </p>

    <RegisterForm :submit="submit" :is-pending="isPending" />
  </PublicLayout>
</template>
