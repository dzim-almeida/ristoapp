<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { useCurrentUser } from '@/shared/layout/MainLayout/useCurrentUser'

import AccountSummaryCard from '../components/AccountSummaryCard.vue'
import SettingsGroupGrid from '../components/SettingsGroupGrid.vue'
import { useSettingsStatuses } from '../composables/useSettingsStatuses'
import { HOME_CARDS, SETTINGS_GROUPS, type SettingsGroup } from '../constants'

// Home page of Configurações (Settings 04): the account summary and the cards of each group
// the role can open, each with its status line
const router = useRouter()
const user = useCurrentUser()
const role = computed(() => user.accessRole.value as Role | null)
const { account, statuses } = useSettingsStatuses(role)

/** A card shows when its page exists and its roles (NAV-03 D3) include the role. */
function canOpen(routeName: string): boolean {
  if (!router.hasRoute(routeName)) return false
  const roles = router.resolve({ name: routeName }).matched.flatMap((record) => (record.meta.roles as string[] | undefined) ?? [])
  return roles.length === 0 || (role.value !== null && roles.includes(role.value))
}

const groups = computed(() =>
  (Object.keys(SETTINGS_GROUPS) as SettingsGroup[])
    .sort((a, b) => SETTINGS_GROUPS[a].order - SETTINGS_GROUPS[b].order)
    .map((key) => ({ key, label: SETTINGS_GROUPS[key].label, cards: HOME_CARDS[key].filter((card) => canOpen(card.route)) }))
    .filter((group) => group.cards.length > 0),
)

// The summary reads /auth/me; when it fails, the session gives the name (and the e-mail is
// hidden, §4). The role label always comes from the session, as the user menu shows it
const summary = computed(() => {
  const me = account.data.value
  if (me) return { name: me.name, restaurant: me.company.display_name, email: me.email }
  return { name: user.displayName.value, restaurant: user.companyName.value ?? '', email: null }
})
</script>

<template>
  <div class="flex flex-col gap-7">
    <header class="flex flex-col gap-1">
      <h1 class="text-2xl font-bold tracking-tight text-text">Configurações</h1>
      <p class="text-sm text-text-body">Gerencie sua conta, suas preferências, esta estação de trabalho e o restaurante.</p>
    </header>

    <AccountSummaryCard
      :loading="account.isPending.value"
      :name="summary.name"
      :role="user.role.value"
      :restaurant="summary.restaurant"
      :email="summary.email"
      profile-route="meu-perfil"
    />

    <SettingsGroupGrid
      v-for="group in groups"
      :key="group.key"
      :title="group.label"
      :cards="group.cards"
      :statuses="statuses"
      :admin-only="group.key === 'restaurant'"
    />
  </div>
</template>
