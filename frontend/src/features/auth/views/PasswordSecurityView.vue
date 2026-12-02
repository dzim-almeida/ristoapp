<script setup lang="ts">
import { computed } from 'vue'

import { BaseAlert } from '@/shared/components'

import ChangeMyPasswordForm from '../components/ChangeMyPasswordForm.vue'
import ForgotPasswordCard from '../components/ForgotPasswordCard.vue'
import { useChangeMyPassword } from '../composables/useChangeMyPassword'
import { useAuthStore } from '../store'

// Senha e Segurança (Auth 23 §4.2); the title comes from the settings layout (NAV-03)
const auth = useAuthStore()
const password = useChangeMyPassword()
const email = computed(() => auth.user?.email ?? '')
</script>

<template>
  <div class="flex flex-col gap-6">
    <BaseAlert v-if="password.notice.value" tone="success" live>{{ password.notice.value }}</BaseAlert>
    <ChangeMyPasswordForm :email="email" :pending="password.pending.value" :submit="password.save" />
    <ForgotPasswordCard :role="auth.role" />
  </div>
</template>
