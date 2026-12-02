<script setup lang="ts">
import { BaseAlert, BaseButton, BaseSkeleton } from '@/shared/components'
import { toApiError } from '@/shared/api/errors'
import { computed } from 'vue'

import AccountLinkCard from '../components/AccountLinkCard.vue'
import ProfileForm from '../components/ProfileForm.vue'
import { useMyAccount } from '../composables/useMyAccount'
import { useUpdateMyProfile } from '../composables/useUpdateMyProfile'

// Meu Perfil (Auth 23 §4.1); the title comes from the settings layout (NAV-03)
const account = useMyAccount()
const profile = useUpdateMyProfile()
const loadError = computed(() => (account.error.value ? toApiError(account.error.value).message : null))
</script>

<template>
  <div class="flex flex-col gap-6">
    <BaseAlert v-if="profile.notice.value" tone="success" live>{{ profile.notice.value }}</BaseAlert>

    <div v-if="account.isPending.value" class="flex flex-col gap-6" aria-busy="true">
      <BaseSkeleton class="h-72 w-full" />
      <BaseSkeleton class="h-48 w-full" />
    </div>
    <BaseAlert v-else-if="loadError" tone="danger" live>
      {{ loadError }}
      <template #actions><BaseButton variant="secondary" size="sm" @click="account.refetch()">Tentar de novo</BaseButton></template>
    </BaseAlert>
    <template v-else-if="account.data.value">
      <ProfileForm :account="account.data.value" :pending="profile.pending.value" :submit="profile.save" />
      <AccountLinkCard :account="account.data.value" />
    </template>
  </div>
</template>
